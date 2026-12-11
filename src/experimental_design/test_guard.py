"""Procedural, hash-bound access to development partitions and one final Test attempt."""

import csv
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path

import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import CANDIDATES, METADATA, ORDER_ID, PURCHASE, TARGET
from .selection_contract import IDENTITY_HASHES, validate_scope
from .temporal_split import parse_timestamps

LOCAL_PREFIX = "data/splits/"
SET_A = tuple(CANDIDATES[:2])
SET_B = tuple(CANDIDATES)


@dataclass(frozen=True)
class Partition:
    purpose: str
    rows: pd.DataFrame
    feature_set: str | None = None


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _verified_csv(directory, manifest, name):
    path = directory / name
    expected = manifest["artifacts"].get(LOCAL_PREFIX + name)
    if not expected or file_digest(path) != expected:
        raise ValueError(f"Membership hash mismatch: {name}")
    return pd.read_csv(path, dtype={ORDER_ID: "string"})


def _read_selected(features, selected, manifest, *, test):
    target_start = pd.Timestamp(manifest["test_start"])
    times = parse_timestamps(selected[PURCHASE])
    ids = set(selected[ORDER_ID])
    if not ids or len(ids) != len(selected):
        raise ValueError("Selection requires nonempty unique IDs")
    if not (times.ge(target_start) if test else times.lt(target_start)).all():
        raise PermissionError("Membership outside authorized temporal interval")
    with features.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != (*METADATA, *CANDIDATES):
            raise ValueError("Unexpected Feature Dataset schema")
        rows = [row for row in reader if row[ORDER_ID] in ids]
    frame = pd.DataFrame(rows)
    if len(frame) != len(ids) or set(frame[ORDER_ID]) != ids:
        raise ValueError("Membership not found in the approved Feature Dataset")
    when = parse_timestamps(frame[PURCHASE])
    if not (when.ge(target_start) if test else when.lt(target_start)).all():
        raise PermissionError("Source order outside authorized temporal interval")
    declared = dict(zip(selected[ORDER_ID], times, strict=True))
    if not when.eq(frame[ORDER_ID].map(declared)).all():
        raise PermissionError("Source timestamp does not match authorized membership")
    if file_digest(features) != manifest["feature_dataset_sha256"]:
        raise ValueError("Feature Dataset changed during access")
    frame[list(CANDIDATES)] = frame[list(CANDIDATES)].replace("", float("nan")).apply(pd.to_numeric, errors="raise")
    if not frame[TARGET].isin(["0", "1"]).all():
        raise ValueError("Target must be binary")
    frame[TARGET] = frame[TARGET].astype("int8")
    return frame


def development_partition(directory, features, purpose, fold=None):
    """Only fold scoring may access CV validation; holdout purposes are separately explicit."""
    if purpose not in {"train", "holdout_selection", "cv_train", "cv_score"}:
        raise PermissionError("Development loader denies Test or unknown purpose")
    manifest = _json(directory / "split_manifest.json")
    if file_digest(features) != manifest["feature_dataset_sha256"]:
        raise ValueError("Feature Dataset hash mismatch")
    if purpose in {"cv_train", "cv_score"}:
        if not isinstance(fold, int) or fold < 1:
            raise ValueError("CV requires a positive fold number")
        member = _verified_csv(directory, manifest, "cv_membership.csv")
        role = "train" if purpose == "cv_train" else "validation"
        selected = member.loc[member.fold.eq(fold) & member.role.eq(role) & member.eligible.eq(True)]
    else:
        if fold is not None:
            raise ValueError("Holdout and full Train do not accept a fold")
        member = _verified_csv(directory, manifest, "development_effective_membership.csv")
        name = "train" if purpose == "train" else "validation"
        selected = member.loc[member.partition.eq(name) & member.eligible.eq(True)]
    holdout_start = pd.Timestamp(manifest["validation_start"])
    times = parse_timestamps(selected[PURCHASE])
    valid_times = times.ge(holdout_start) if purpose == "holdout_selection" else times.lt(holdout_start)
    if not valid_times.all():
        raise PermissionError("Development membership crosses the authorized holdout boundary")
    return Partition(purpose, _read_selected(features, selected, manifest, test=False))


def _development_prefix(path, count, cutoff, columns):
    """Parse exactly the chronological development prefix of an approved CSV."""
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(columns).issubset(reader.fieldnames or ()):
            raise ValueError("Approved development source is missing required columns")
        frame = pd.DataFrame([{column: row[column] for column in columns} for row in islice(reader, count)])
    if (len(frame) != count or frame[ORDER_ID].duplicated().any()
            or not parse_timestamps(frame[PURCHASE]).lt(cutoff).all()):
        raise PermissionError("Source prefix is not the expected development-only interval")
    return frame


def sealed_development_analysis(root):
    """Provide only Effective Train/Validation features and approved chronology metadata after Test."""
    directory = root / "data/splits"
    split_path = directory / "split_manifest.json"
    manifest, policy = _json(split_path), _json(directory / "test_access_policy.json")
    if (policy.get("status") != "EVALUATED_LOCKED" or manifest.get("status") != "APPROVED"
            or policy.get("split_manifest_sha256") != file_digest(split_path)):
        raise PermissionError("Post-Test development analysis requires an approved, sealed split")
    summary_name = "results/experimental_design/tables/split_summary.csv"
    if file_digest(root / summary_name) != manifest["artifacts"][summary_name]:
        raise ValueError("Split summary hash differs")
    summary = pd.read_csv(root / summary_name).set_index("partition")["nominal_orders"]
    count = int(summary.loc[["train", "validation"]].sum())
    cutoff = pd.Timestamp(manifest["test_start"])
    features = root / "data/processed/feature_dataset.csv"
    if file_digest(features) != manifest["feature_dataset_sha256"]:
        raise ValueError("Feature Dataset hash differs")
    source = _development_prefix(features, count, cutoff, (ORDER_ID, PURCHASE, TARGET, *CANDIDATES))
    source[list(CANDIDATES)] = source[list(CANDIDATES)].replace("", float("nan")).apply(pd.to_numeric, errors="raise")
    if not source[TARGET].isin(["0", "1"]).all():
        raise ValueError("Development labels must be binary")
    source[TARGET] = source[TARGET].astype("int8")

    clean_path = "data/processed/clean_orders.csv"
    clean_inventory = pd.read_csv(root / "results/data_preparation/tables/clean_dataset_manifest.csv")
    approved = clean_inventory.loc[clean_inventory["file"].eq(clean_path)]
    if (len(approved) != 1 or approved["status"].iat[0] != "APPROVED"
            or approved["sha256"].iat[0] != file_digest(root / clean_path)):
        raise ValueError("Approved clean chronology source differs")
    chronology = "intermediate_chronology_flag"
    metadata = _development_prefix(root / clean_path, count, cutoff, (ORDER_ID, PURCHASE, METADATA[2], chronology))
    if not source[[ORDER_ID, PURCHASE]].equals(metadata[[ORDER_ID, PURCHASE]]):
        raise ValueError("Approved development sources disagree on membership or ordering")
    if not metadata[chronology].isin(["True", "False"]).all():
        raise ValueError("Invalid intermediate chronology flag")
    source[METADATA[2]] = metadata[METADATA[2]]
    source[chronology] = metadata[chronology].eq("True")
    membership = _verified_csv(directory, manifest, "development_effective_membership.csv")
    selected = membership.loc[membership["eligible"].eq(True), [ORDER_ID, PURCHASE, "partition"]]
    if (selected[ORDER_ID].duplicated().any() or not set(selected[ORDER_ID]).issubset(source[ORDER_ID])
            or set(selected["partition"]) != {"train", "validation"}):
        raise ValueError("Invalid Effective Train/Validation membership")
    joined = source.merge(selected, on=[ORDER_ID, PURCHASE], validate="one_to_one")
    if len(joined) != len(selected):
        raise ValueError("Development membership timestamps differ")
    return {key: joined.loc[joined["partition"].eq(key)].reset_index(drop=True) for key in ("train", "validation")}, manifest


def _artifact_path(root, record, label):
    path = (root / record["file"]).resolve()
    if not path.is_relative_to(root) or not path.is_file() or file_digest(path) != record["sha256"]:
        raise PermissionError(f"Released {label} artifact hash mismatch")
    return path


def _verify_artifacts(root, name, record):
    artifacts = record["artifacts"]
    if set(artifacts) != {"model", "preprocessing", "threshold"}:
        raise PermissionError(f"Expected model, preprocessing and threshold for {name}")
    _artifact_path(root, artifacts["model"], f"{name} model")
    baseline = record["algorithm"] == "baseline"
    preprocessing = artifacts["preprocessing"]
    if baseline:
        if preprocessing != {"status": "not_applicable"}:
            raise PermissionError("Shared baseline has no learned preprocessing")
    else:
        _artifact_path(root, preprocessing, f"{name} preprocessing")
    threshold = _json(_artifact_path(root, artifacts["threshold"], f"{name} threshold"))
    allowed_source = "locked_baseline_default" if baseline else "effective_validation"
    value = threshold.get("threshold")
    if (type(value) not in (int, float) or not 0 <= value <= 1
            or (baseline and value != .5) or threshold.get("model_sha256") != artifacts["model"]["sha256"]
            or "preprocessing_sha256" not in threshold
            or threshold["preprocessing_sha256"] != (None if baseline else preprocessing["sha256"])
            or threshold.get("selection_partition") != allowed_source):
        raise PermissionError(f"Threshold is not bound to the selected model and preprocessing for {name}")


def _verify_release(policy, manifest, config_file, selection_root):
    approval, task10 = policy.get("approval"), policy.get("task10_approval")
    if (policy.get("status") != "OPEN_FOR_FINAL" or not isinstance(approval, str) or not approval.strip()
            or not isinstance(task10, str) or not task10.strip()
            or policy.get("scope") != "one_final_evaluation_after_approved_release"):
        raise PermissionError("Test is LOCKED; final evaluation needs TASK 10 lock and a TASK 11 approved release")
    for key in ("nominal_membership_sha256", "test_membership_sha256", "test_start"):
        if policy.get(key) != manifest[key]:
            raise PermissionError("Test policy does not match the split manifest")
    path = selection_root / "model_selection_manifest.json"
    if file_digest(path) != policy.get("selection_manifest_sha256"):
        raise PermissionError("Selection manifest hash differs from Test release")
    selection = _json(path)
    if selection.get("status") != "LOCKED":
        raise PermissionError("Selection manifest does not match the locked approvals")
    authorization = policy.get("authorization_record")
    if authorization is not None:
        # The approved selection stays byte-identical. New approvals are bound to
        # its hash in a separate, hash-checked record.
        record = _json(_artifact_path(selection_root, authorization, "Test authorization"))
        expected = {"decision": "DEC-059", "task10_status": "CLOSED_LOCAL", "scope": policy["scope"],
                    "approval": approval, "task10_approval": task10,
                    "selection_manifest_sha256": policy["selection_manifest_sha256"],
                    "split_manifest_sha256": policy["split_manifest_sha256"],
                    "test_membership_sha256": policy["test_membership_sha256"],
                    "configuration_ids": policy["configuration_ids"], "authorized_sessions": 1}
        if any(record.get(k) != v for k, v in expected.items()):
            raise PermissionError("Separate approval does not match the frozen selection and release")
        if selection.get("approval") is not None or selection.get("task10_approval") is not None:
            raise PermissionError("Separate authorization requires an immutable pre-release selection")
    elif selection.get("approval") != approval or selection.get("task10_approval") != task10:
        raise PermissionError("Selection manifest does not match the locked approvals")
    hashes = {**manifest, "split_manifest_sha256": policy["split_manifest_sha256"]}
    for key in IDENTITY_HASHES:
        if selection.get(key) != hashes[key]:
            raise PermissionError(f"Selection release does not match {key}")
    if file_digest(config_file) != selection["config_sha256"]:
        raise PermissionError("Released experiment configuration hash mismatch")
    config = _json(config_file)
    if (config.get("status") != "APPROVED" or config["evaluation"].get("refit_after_selection") is not False
            or config["evaluation"].get("calibration_after_selection") is not False
            or policy.get("configuration_ids") != config["test_lock"]["configuration_ids"]
            or tuple(config["feature_sets"]["A"]) != SET_A or tuple(config["feature_sets"]["B"]) != SET_B):
        raise PermissionError("Final release requires the approved locked model policy and feature lists")
    records = validate_scope(selection, policy, config)
    for name, record in records.items():
        _verify_artifacts(selection_root, name, record)
    return selection


@dataclass(frozen=True)
class FinalTestSession:
    """A single authorized cohort, shared across all locked configurations."""
    _rows: pd.DataFrame
    _configurations: dict
    _selection_root: Path
    _selection_sha256: str
    _config_path: Path
    _config_sha256: str
    main_model_id: str
    control_model_id: str

    @property
    def configuration_ids(self):
        return tuple(self._configurations)

    def partition_for(self, configuration_id):
        if configuration_id not in self._configurations:
            raise PermissionError("Configuration was not released for Final Test")
        if file_digest(self._selection_root / "model_selection_manifest.json") != self._selection_sha256:
            raise PermissionError("Selection manifest changed after the Test session was claimed")
        if file_digest(self._config_path) != self._config_sha256:
            raise PermissionError("Experiment configuration changed after the Test session was claimed")
        record = self._configurations[configuration_id]
        _verify_artifacts(self._selection_root, configuration_id, record)
        # The shared prior model receives identifiers/labels but no predictive feature columns.
        return Partition("final_evaluation", self._rows[[*METADATA, *record["features"]]].copy(),
                         record["feature_set"])


def final_test_partition(directory, features, config, selection_root, *, purpose):
    """One claimed final access; an aborted attempt requires a separately reviewed recovery."""
    if purpose != "final_evaluation":
        raise PermissionError("Test cannot be accessed for tuning, selection, or inspection")
    policy = _json(directory / "test_access_policy.json")
    if policy.get("status") != "OPEN_FOR_FINAL":
        raise PermissionError("Test is LOCKED")
    manifest_path = directory / "split_manifest.json"
    if file_digest(manifest_path) != policy.get("split_manifest_sha256"):
        raise PermissionError("Split and purge manifest hash differs from release")
    manifest = _json(manifest_path)
    if file_digest(features) != manifest["feature_dataset_sha256"]:
        raise PermissionError("Feature Dataset hash mismatch")
    selection_root = selection_root.resolve()
    selection = _verify_release(policy, manifest, config, selection_root)
    member = _verified_csv(directory, manifest, "nominal_membership.csv")
    selected = member.loc[member.partition.eq("test")]
    payload = selected.to_csv(index=False, lineterminator="\n").encode("utf-8")
    if hashlib.sha256(payload).hexdigest() != manifest["test_membership_sha256"]:
        raise PermissionError("Locked Test membership hash mismatch")
    log = directory / "test_access_log.jsonl"
    if log.resolve() != log.absolute():
        raise PermissionError("Test access log must stay inside the split directory")
    try:
        # Exclusive creation claims the one-time allocation before any Test values are read.
        with log.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps({"event": "final_test_access_claimed", "utc": datetime.now(timezone.utc).isoformat(),
                                     "approval": policy["approval"], "purpose": purpose,
                                     "selection_manifest_sha256": policy["selection_manifest_sha256"],
                                     "split_sha256": manifest["nominal_membership_sha256"],
                                     "configuration_ids": list(selection["configurations"]),
                                     "main_model_id": selection["main_model_id"],
                                     "control_model_id": selection["control_model_id"]}) + "\n")
    except FileExistsError as exc:
        raise PermissionError("Final Test access was already claimed") from exc
    frame = _read_selected(features, selected, manifest, test=True)
    return FinalTestSession(frame, selection["configurations"], selection_root, policy["selection_manifest_sha256"],
                            config.resolve(), selection["config_sha256"],
                            selection["main_model_id"], selection["control_model_id"])

