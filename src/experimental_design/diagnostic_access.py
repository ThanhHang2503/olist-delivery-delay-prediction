"""Single-use DEC-066 access, independent of the official Final Test Guard."""

import csv
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import CANDIDATES, CONFIRMED, ITEM_COUNT, METADATA, ORDER_ID, WEIGHT, VOLUME
from src.training.default_models import read_json
from src.training.train_baseline import _membership_sha256
from src.training.tuning_plan import canonical, publish_immutable
from .final_test_evaluation import FEATURES, LOCKED_HASH, LOG, MANIFEST, OUTPUT, POLICY, TEST_COUNT, utc
from .run_post_test_analysis import ERRORS, protected
from .selection_review import csv_frame

ACCESS = ERRORS / "diagnostic_access"
AUTHORIZATION = ACCESS / "authorization.json"
ATTEMPT = ACCESS / "access_log.json"
RECEIPT = ACCESS / "snapshot_manifest.json"
SNAPSHOT = ACCESS / "private/test_features.csv"
EXTENDED = tuple(field for field in CANDIDATES if field not in CONFIRMED)
COLUMNS = (ORDER_ID, *EXTENDED)
SPLIT = Path("data/splits/split_manifest.json")
SUMMARY = Path("results/experimental_design/tables/split_summary.csv")
COHORT = OUTPUT / "predictions/test_cohort.csv"
RESULT = OUTPUT / "result_manifest.json"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _evidence(root):
    hashes = protected(root)
    result, policy, split = (read_json(root / name) for name in (RESULT, POLICY, SPLIT))
    selection = read_json(root / MANIFEST)
    source_hash = split["feature_dataset_sha256"]
    membership_hash = result["test_membership_sha256"]
    log_lines = (root / LOG).read_text(encoding="utf-8").splitlines()
    _require(
        hashes[MANIFEST.as_posix()] == LOCKED_HASH == result["selection_manifest_sha256"]
        and policy["split_manifest_sha256"] == file_digest(root / SPLIT)
        and source_hash == selection["feature_dataset_sha256"]
        and membership_hash == policy["test_membership_sha256"] == selection["test_membership_sha256"]
        and result["access_log_sha256"] == hashes[LOG.as_posix()]
        and len(log_lines) == 1 and "final_test_access_claimed" in log_lines[0],
        "EXP-10 selection, source, policy, or official log fingerprint differs",
    )
    ids = csv_frame(root / COHORT)[ORDER_ID].tolist()
    ordered = _membership_sha256(ids)
    _require(len(ids) == len(set(ids)) == result["samples"] == TEST_COUNT and all(ids)
             and ordered == result["ordered_prediction_ids_sha256"], "EXP-10 cohort membership differs")
    _require(file_digest(root / SUMMARY) == split["artifacts"][SUMMARY.as_posix()], "Split summary hash differs")
    counts = csv_frame(root / SUMMARY).set_index("partition")["nominal_orders"]
    _require(int(counts["test"]) == TEST_COUNT, "Nominal Test count differs")
    identity = {"feature_dataset_sha256": source_hash, "test_membership_sha256": membership_hash,
                "ordered_ids_sha256": ordered, "selection_manifest_sha256": LOCKED_HASH,
                "result_manifest_sha256": hashes[RESULT.as_posix()], "test_policy_sha256": hashes[POLICY.as_posix()]}
    return result, identity, ids, int(counts.loc[["train", "validation"]].sum())


def _authorization(identity):
    return {"decision": "DEC-066", "status": "APPROVED", "approved_on": "2026-12-10",
            "approved_by": "Sinh viên",
            "approval_reference": "TASK 12 — RESOLVE BLOCKED & FINALIZE, mục 1",
            "timing": "approved_after_test_results", "scope": ["EA-02", "EA-03", "EA-04"],
            "prefer": "valid EXP-10 feature snapshot", "fallback": FEATURES.as_posix(),
            "authorized_extractions": 1, "rows": TEST_COUNT, "columns": list(COLUMNS), **identity}


def _validated_projection(frame, ids):
    _require(tuple(frame.columns) == COLUMNS, "Projection exceeds or omits approved fields")
    _require(len(frame) == len(set(ids)) == len(ids) and not frame[ORDER_ID].duplicated().any()
             and set(frame[ORDER_ID]) == set(ids), "Projected ID membership differs")
    ordered = frame.set_index(ORDER_ID).loc[ids].reset_index()
    values = ordered[list(EXTENDED)].replace("", np.nan).apply(pd.to_numeric, errors="raise").astype(float)
    _require(not np.isinf(values).any().any() and not values.lt(0).any().any()
             and values[ITEM_COUNT].dropna().ge(1).all() and not values[[WEIGHT, VOLUME]].eq(0).any().any(),
             "Projection contains invalid feature values")
    return ordered


def _archived_snapshot(root, result, identity, ids):
    records = [ref for ref in result["artifacts"] if ref.get("role") == "test_feature_snapshot"]
    if not records:
        return None
    _require(len(records) == 1, "EXP-10 snapshot provenance is ambiguous")
    record = records[0]
    path = (root / record["file"]).resolve()
    _require(path.is_relative_to(root / OUTPUT) and record.get("columns") == list(COLUMNS)
             and all(record.get(key) == identity[key] for key in ("feature_dataset_sha256", "test_membership_sha256"))
             and file_digest(path) == record["sha256"], "EXP-10 snapshot provenance differs")
    return _validated_projection(csv_frame(path), ids)


def _authorized_tail(path, prefix_rows, ids, source_hash):
    """Hash the source stream while decoding only the six approved values in its Test tail."""
    digest = hashlib.sha256()
    authorized = set(ids)
    rows = []
    with path.open("rb") as stream:
        header = stream.readline()
        digest.update(header)
        fields = next(csv.reader([header.decode("utf-8")]))
        _require(tuple(fields) == (*METADATA, *CANDIDATES), "Source header differs from the Feature Contract")
        positions = [fields.index(column) for column in COLUMNS]
        for _ in range(prefix_rows):
            line = stream.readline()
            _require(bool(line), "Source ends before the Test interval")
            digest.update(line)
        for line in stream:
            digest.update(line)
            cells = line.rstrip(b"\r\n").split(b",")
            _require(len(cells) == len(fields) and b'"' not in line, "Source does not match locked CSV layout")
            identifier = cells[positions[0]].decode("ascii")
            _require(identifier in authorized, "Unexpected or repeated order in the Test tail")
            authorized.remove(identifier)
            rows.append([cells[index].decode("ascii") for index in positions])
    _require(digest.hexdigest() == source_hash, "Locked Feature Dataset SHA-256 differs")
    _require(not authorized, "Approved Test IDs are missing")
    return _validated_projection(pd.DataFrame(rows, columns=COLUMNS), ids)


def extract_once(root):
    root = root.resolve()
    if any((root / file).exists() for file in (ATTEMPT, RECEIPT, SNAPSHOT)):
        raise PermissionError("DEC-066 access has already been claimed")
    result, identity, ids, prefix_rows = _evidence(root)
    authorization = _authorization(identity)
    _require(read_json(root / AUTHORIZATION) == authorization, "DEC-066 authorization scope differs")
    frame = _archived_snapshot(root, result, identity, ids)
    option = "A" if frame is not None else "B"
    claim = {"decision": "DEC-066", "event": "diagnostic_access_claimed", "option": option,
             "started_utc": utc(), "authorization_sha256": file_digest(root / AUTHORIZATION),
             "rows": TEST_COUNT, "columns": list(COLUMNS),
             "source": FEATURES.as_posix() if option == "B" else "archived EXP-10 snapshot"}
    with (root / ATTEMPT).open("xb") as stream:
        stream.write(canonical(claim))
    receipt = {**identity, "decision": "DEC-066", "option": option, "access": "CLOSED", "status": "FAILED",
               "authorization_sha256": claim["authorization_sha256"], "access_log_sha256": file_digest(root / ATTEMPT)}
    try:
        if option == "B":
            frame = _authorized_tail(root / FEATURES, prefix_rows, ids, identity["feature_dataset_sha256"])
        target = root / SNAPSHOT
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="") as stream:
            frame.to_csv(stream, index=False, lineterminator="\n")
        receipt.update(status="VERIFIED", columns=list(COLUMNS), rows=len(frame),
                       snapshot=SNAPSHOT.as_posix(), snapshot_sha256=file_digest(target),
                       missing={field: int((frame[field].eq("") | frame[field].isna()).sum()) for field in EXTENDED})
    finally:
        publish_immutable(root / RECEIPT, {**receipt, "closed_utc": utc()})


def load_verified_snapshot(root):
    _, identity, ids, _ = _evidence(root)
    receipt, log = (read_json(root / name) for name in (RECEIPT, ATTEMPT))
    _require(receipt["status"] == "VERIFIED" and receipt["access"] == "CLOSED"
             and receipt["snapshot"] == SNAPSHOT.as_posix() and receipt["columns"] == list(COLUMNS)
             and receipt["rows"] == TEST_COUNT and all(receipt.get(key) == value for key, value in identity.items())
             and log["event"] == "diagnostic_access_claimed" and log["option"] == receipt["option"]
             and read_json(root / AUTHORIZATION) == _authorization(identity)
             and log["authorization_sha256"] == receipt["authorization_sha256"] == file_digest(root / AUTHORIZATION)
             and file_digest(root / ATTEMPT) == receipt["access_log_sha256"]
             and file_digest(root / SNAPSHOT) == receipt["snapshot_sha256"], "Closed DEC-066 evidence differs")
    frame = _validated_projection(csv_frame(root / SNAPSHOT), ids)
    frame[list(EXTENDED)] = frame[list(EXTENDED)].replace("", np.nan).apply(pd.to_numeric, errors="raise")
    return frame
