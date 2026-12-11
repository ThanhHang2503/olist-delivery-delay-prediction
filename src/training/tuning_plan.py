"""Build the immutable TASK 09 schedule and validate the approved development inputs."""

import hashlib
import json
import os
from pathlib import Path

import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.preprocessing import trial_schedule
from src.experimental_design.test_guard import development_partition
from src.feature_engineering.features import CANDIDATES, ORDER_ID, TARGET
from .default_models import CONFIGURATIONS, baseline_reference, read_json
from .train_baseline import _membership_sha256, load_development, MEMBERSHIP_SHA256

OUTPUT = Path("results/tuning")
MODELS = Path("models/after_tuning")
FOLD_COUNTS = ((24136, 9664), (32569, 9665), (42246, 9664), (51051, 9665))
TERMINAL = {"COMPLETED", "FAILED", "TIMEOUT"}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def atomic_json(path, value):
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as handle:
        handle.write(canonical(value))
        handle.flush()
        os.fsync(handle.fileno())
    temporary.replace(path)


def publish_immutable(path, value):
    if path.exists():
        if path.read_bytes() != canonical(value):
            raise ValueError(f"Resume provenance mismatch: {path.name}")
    else:
        atomic_json(path, value)
    return file_digest(path)


def schedule(config):
    params = {algorithm: trial_schedule(config, algorithm) for algorithm, _ in CONFIGURATIONS.values()}
    trials = []
    for model_id, (algorithm, feature_set) in CONFIGURATIONS.items():
        combinations = params[algorithm]
        if len({canonical(p) for p in combinations}) != len(combinations):
            raise ValueError("Duplicate parameter combinations in approved schedule")
        for weight in config["class_weight"]["modes"]:
            for order, values in enumerate(combinations, start=1):
                trials.append({"trial_id": f"{model_id}-{weight}-{order:02d}", "model_id": model_id,
                               "algorithm": algorithm, "feature_set": feature_set, "weight_mode": weight,
                               "trial_order": order, "parameters": values, "seed": config["seed"]})
    if len(trials) != 192 or len({r["trial_id"] for r in trials}) != 192 or config["cv"]["folds"] != 4:
        raise ValueError("The trial schedule disagrees with DEC-053")
    return trials


def pilot_order(trials):
    # Fixed before outcomes: one B trial per algorithm plus two RF-B configurations
    # covering both weight modes and the largest scheduled tree count.
    selections = [r for r in trials if r["feature_set"] == "B" and r["weight_mode"] == "none"
                  and r["trial_order"] == 1]
    for mode in ("none", "balanced"):
        forest = [r for r in trials if r["model_id"] == "RF-B" and r["weight_mode"] == mode]
        selections.append(max(forest, key=lambda r: (r["parameters"]["n_estimators"],
                                                    -r["trial_order"])))
    return list(dict.fromkeys(r["trial_id"] for r in selections))


def approved_inputs(root):
    development, identity = load_development(root)
    baseline_reference(root, identity)
    previous = root / "results/default_models"
    approval = read_json(previous / "approval.json")
    if approval["status"] != "APPROVED" or approval["closure"] != "CLOSED_LOCAL":
        raise ValueError("TASK 08 needs approval and closure before TASK 09")
    if any(file_digest(root / path) != digest for path, digest in approval["protected_evidence"].items()):
        raise ValueError("Approved TASK 08 summary or evidence changed")
    artifacts = pd.read_csv(previous / "tables/artifact_manifest.csv")
    if len(artifacts) != 64 or any(file_digest(root / r.file) != r.sha256 for r in artifacts.itertuples()):
        raise ValueError("Approved TASK 08 model or evidence changed")
    identity["before_tuning_approval_sha256"] = file_digest(previous / "approval.json")
    identity["cv_membership_sha256"] = MEMBERSHIP_SHA256["cv_membership.csv"]
    return development, identity


def fold_cache(root, work, train):
    data = root / "data/processed/feature_dataset.csv"
    splits = root / "data/splits"
    effective_train = frozenset(train.rows[ORDER_ID])
    records = []
    for fold, (train_count, validation_count) in enumerate(FOLD_COUNTS, start=1):
        fit = development_partition(splits, data, "cv_train", fold).rows
        score = development_partition(splits, data, "cv_score", fold).rows
        fit_ids, score_ids = fit[ORDER_ID].tolist(), score[ORDER_ID].tolist()
        if (len(fit_ids) != train_count or len(score_ids) != validation_count
                or not effective_train.issuperset((*fit_ids, *score_ids)) or set(fit_ids).intersection(score_ids)):
            raise ValueError(f"Fold {fold} is outside Effective Train or overlaps")
        hashes = {}
        for role, values, ids in (("train", fit, fit_ids), ("validation", score, score_ids)):
            # A disposable cache excludes IDs, timestamps and all non-model metadata.
            values[[*CANDIDATES, TARGET]].to_pickle(work / f"fold-{fold}-{role}.pkl")
            hashes[f"{role}_sha256"] = _membership_sha256(ids)
        records.append({"fold": fold, "train_rows": train_count, "validation_rows": validation_count,
                        "train_positives": int(fit[TARGET].sum()), "validation_positives": int(score[TARGET].sum()),
                        **hashes})
    return records


def group(trial):
    return f"{trial['model_id']}-{trial['weight_mode']}"


def winner(records):
    accepted = [r for r in records if r["status"] == "COMPLETED" and len(r["folds"]) == 4]
    return min(accepted, key=lambda r: (-r["mean_cv_ap"], r["std_cv_ap"], r["trial"]["trial_order"]),
               default=None)
