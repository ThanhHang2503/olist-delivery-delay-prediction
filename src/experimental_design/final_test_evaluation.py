"""Consume the authorized DEC-059 session once and save immutable predictions."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve, roc_curve
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import ORDER_ID, PURCHASE, TARGET
from src.training.benchmark import measure_inference
from src.training.default_models import read_json, write_table
from src.training.train_baseline import _membership_sha256, technical_input
from src.training.tuning_plan import atomic_json, publish_immutable
from .evaluation import evaluate
from .lock_selection import APPROVED_CANDIDATES, MANIFEST, build_locked_manifest
from .preprocessing import positive_probability
from .selection_contract import FINAL_CONFIGURATIONS
from .selection_review import csv_frame
from .test_guard import _verify_release, final_test_partition

OUTPUT = Path("results/final_test")
AUTHORIZATION = OUTPUT / "authorization.json"
POLICY = Path("data/splits/test_access_policy.json")
LOG = Path("data/splits/test_access_log.jsonl")
CONFIG = Path("configs/experimental_protocol.json")
FEATURES = Path("data/processed/feature_dataset.csv")
LOCKED_HASH = "04d66d951d71f26843e9d98fc50bf5ef8bafc8e75e177288ede9ff964d6a2ab6"
TEST_COUNT = 14471
CUTOFF_ROLES = ("official", "comparison")


def utc():
    return datetime.now(timezone.utc).isoformat()


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def authorization(root):
    path = root / AUTHORIZATION
    record = read_json(path)
    expected = {"task10_status": "CLOSED_LOCAL", "decision": "DEC-059", "authorized_sessions": 1,
                "scope": "one_final_evaluation_after_approved_release", "selection_manifest_sha256": LOCKED_HASH,
                "configuration_ids": list(FINAL_CONFIGURATIONS)}
    _check(all(record.get(k) == v for k, v in expected.items()), "Invalid recorded scope or approval")
    return record


def preflight(root):
    selection = read_json(root / MANIFEST)
    _check(file_digest(root / MANIFEST) == LOCKED_HASH, "Locked Selection Manifest hash differs")
    _check(selection == build_locked_manifest(root, selection["selection_approval"]["date"]),
           "Manifest no longer matches the approved selection and artifacts")
    _check({key: row["source_candidate_id"] for key, row in selection["configurations"].items()} == APPROVED_CANDIDATES
           and (selection["main_model_id"], selection["control_model_id"]) == ("LR-B", "LR-A"),
           "Unexpected approved candidate scope")
    _check(not (root / LOG).exists(), "Final Test has already been claimed")
    auth = authorization(root)
    policy = read_json(root / POLICY)
    active = {**policy, "status": "OPEN_FOR_FINAL", "approval": auth["approval"],
              "task10_approval": auth["task10_approval"], "selection_manifest_sha256": LOCKED_HASH,
              "authorization_record": {"file": AUTHORIZATION.as_posix(), "sha256": file_digest(root / AUTHORIZATION)}}
    # Validate release contract without persisting an open policy or reading Test.
    _verify_release(active, read_json(root / "data/splits/split_manifest.json"), root / CONFIG, root)
    return selection, policy, active


def _models(root, selection):
    models, metadata = {}, {}
    for key, row in selection["configurations"].items():
        artifacts = row["artifacts"]
        model = joblib.load(root / artifacts["model"]["file"])
        _check(np.array_equal(model.classes_, [0, 1]), f"{key}: unexpected class order")
        if key != "BASELINE":
            prep = joblib.load(root / artifacts["preprocessing"]["file"])
            _check(prep.feature_names_in_.tolist() == row["features"], f"{key}: preprocessing allowlist mismatch")
            model = Pipeline([("preprocess", prep), ("model", model)])
        models[key] = model
        folder = Path(row["source_manifest"]).parent
        runtime = (Path("results/baseline/tables/runtime_metrics.csv") if key == "BASELINE" else folder / "runtime.csv")
        fit = csv_frame(root / runtime).set_index("operation")["seconds"].loc["fit" if key == "BASELINE" else "fit_total"]
        prep_size = 0 if key == "BASELINE" else artifacts["preprocessing"]["bytes"]
        metadata[key] = {"training_seconds_saved": float(fit), "training_runtime_source": runtime.as_posix(),
                         "training_runtime_sha256": file_digest(root / runtime),
                         "model_bytes": artifacts["model"]["bytes"], "pipeline_bytes": artifacts["model"]["bytes"]+prep_size}
    return models, metadata


def _predictions(partition, configuration, model, reference=None, *, expected_count=TEST_COUNT):
    frame = partition.rows
    common = frame[[ORDER_ID, PURCHASE, TARGET]].reset_index(drop=True)
    _check(partition.purpose == "final_evaluation" and partition.feature_set == configuration["feature_set"],
           "Expected an authorized configuration partition")
    _check(len(common) == expected_count and not common[ORDER_ID].duplicated().any(),
           "Final Test membership has wrong count or repeated order IDs")
    if reference is not None:
        _check(reference.equals(common), "Final Test ID, order or label differs from the shared cohort")
    x = frame[configuration["features"]] if configuration["features"] else technical_input(len(frame))
    scores = positive_probability(model, x)
    _check(len(scores) == expected_count and np.isfinite(scores).all() and ((0 <= scores) & (scores <= 1)).all(),
           "Invalid prediction probabilities")
    timing, = measure_inference({"predict_proba_end_to_end": lambda: positive_probability(model, x)},
                                n_samples=len(frame))
    labels = {role: (scores >= configuration[f"{role}_threshold"]).astype(int) for role in CUTOFF_ROLES}
    saved = pd.DataFrame({ORDER_ID: common[ORDER_ID], "positive_probability": scores,
                          **{f"predicted_{role}": vector for role, vector in labels.items()}})
    return common, saved, timing


def _aggregate(target, score, row):
    metrics = [dict(evaluate(target, score, row[f"{role}_threshold"]), threshold_role=role) for role in CUTOFF_ROLES]
    precision, recall, thresholds = precision_recall_curve(target, score)
    fpr, tpr, roc_thresholds = roc_curve(target, score)
    frac, mean_score = calibration_curve(target, score, n_bins=10, strategy="uniform")
    edges = np.linspace(0, 1, 11)
    bin_ids = np.searchsorted(edges[1:-1], score)
    occupied = np.flatnonzero(np.bincount(bin_ids, minlength=10))
    cal = {"bin": occupied, "lower": edges[occupied], "upper": edges[occupied+1],
           "samples": np.bincount(bin_ids, minlength=10)[occupied], "mean_probability": mean_score,
           "observed_positive_fraction": frac}
    return metrics, ({"precision": precision, "recall": recall, "threshold": [*thresholds, None]},
                     {"fpr": fpr, "tpr": tpr, "threshold": ["inf", *roc_thresholds[1:]]}, cal)


def _score_session(session, selection, models, costs, output, *, expected_count=TEST_COUNT):
    common, metrics, timing, curves = None, [], [], {"pr_curve": [], "roc_curve": [], "calibration_curve": []}
    predictions = output / "predictions"
    tables = output / "tables"
    predictions.mkdir()
    tables.mkdir()
    for key in FINAL_CONFIGURATIONS:
        config = selection["configurations"][key]
        partition = session.partition_for(key)
        common, saved, stamp = _predictions(partition, config, models[key], common, expected_count=expected_count)
        if key == "BASELINE":
            _check(common[TARGET].nunique() == 2, "Final Test does not have both labels")
            write_table(predictions / "test_cohort.csv", common)
        write_table(predictions / f"{key}.csv", saved)
        observed, grouped_curves = _aggregate(common[TARGET], saved["positive_probability"].to_numpy(), config)
        info = {"model_id": key, "candidate_id": config["source_candidate_id"], "feature_set": config["feature_set"]}
        metrics.extend(dict(row, **info, samples=len(common)) for row in observed)
        timing.append(dict(stamp, **info, **costs[key]))
        for (label, frames), values in zip(curves.items(), grouped_curves, strict=True):
            frames.append(pd.DataFrame(values).assign(model_id=key))
    write_table(tables / "test_metrics.csv", metrics)
    write_table(tables / "runtime.csv", timing)
    for label, items in curves.items():
        write_table(tables / f"{label}.csv", pd.concat(items, ignore_index=True))
    return _membership_sha256(common[ORDER_ID].tolist())


def verify_saved_predictions(output, selection, member_hash=None, *, expected_count=TEST_COUNT):
    cohort = csv_frame(output / "predictions/test_cohort.csv")
    ids, actual = cohort[ORDER_ID], cohort[TARGET].to_numpy(dtype=bool)
    ordered_hash = _membership_sha256(ids.tolist())
    _check(len(ids) == expected_count and not ids.duplicated().any() and cohort[TARGET].isin([0, 1]).all()
           and (member_hash is None or ordered_hash == member_hash), "Saved Test cohort mismatch")
    metrics = csv_frame(output / "tables/test_metrics.csv")
    _check(len(metrics) == 18 and set(metrics["model_id"]) == set(FINAL_CONFIGURATIONS), "Incomplete Test results")
    _check({p.stem for p in (output / "predictions").glob("*.csv")} == {*FINAL_CONFIGURATIONS, "test_cohort"},
           "Unexpected prediction configuration")
    for key, config in selection["configurations"].items():
        rows = csv_frame(output / "predictions" / f"{key}.csv")
        _check(rows[ORDER_ID].equals(ids), f"{key}: saved membership differs")
        probabilities = rows["positive_probability"].to_numpy()
        # AP by grouped descending scores, independently of sklearn's metric path.
        bins = pd.DataFrame({"s": probabilities, "y": actual}).groupby("s").y.agg(["size", "sum"]).iloc[::-1]
        ap = float((bins["sum"] * bins["sum"].cumsum() / bins["size"].cumsum()).sum() / actual.sum())
        observed = metrics.loc[metrics["model_id"].eq(key)]
        _check(observed["threshold_role"].tolist() == list(CUTOFF_ROLES), f"{key}: missing threshold result")
        for role, stored in zip(CUTOFF_ROLES, observed.to_dict("records"), strict=True):
            threshold = config[f"{role}_threshold"]
            predicted = probabilities >= threshold
            _check(np.array_equal(predicted, rows[f"predicted_{role}"]), f"{key}: prediction labels differ")
            counts = {"tn": (~predicted & ~actual).sum(), "fp": (predicted & ~actual).sum(),
                      "fn": (~predicted & actual).sum(), "tp": (predicted & actual).sum()}
            _check(all(stored[k] == v for k, v in counts.items()), f"{key}: independent confusion matrix differs")
            expected = evaluate(actual.astype(int), probabilities, threshold)
            _check(np.isclose(stored["ap"], ap, rtol=0, atol=1e-13), f"{key}: independent AP mismatch")
            _check(stored["threshold"] == threshold and all(np.isclose(stored[k], v, rtol=0, atol=1e-13)
                   for k, v in expected.items()), f"{key}: saved metrics differ")
    return ordered_hash


def run_once(root):
    root = root.resolve()
    output = root / OUTPUT
    receipt = output / "session_outcome.json"
    attempt = output / "session_attempt.json"
    _check(not attempt.exists() and not receipt.exists() and not (output / "tables").exists()
           and not (output / "predictions").exists(),
           "An evaluation attempt or its output already exists")
    selection, locked_policy, active = preflight(root)
    paths = {file: file_digest(root / file) for file in (MANIFEST, CONFIG, FEATURES)}
    with threadpool_limits(limits=2):
        models, costs = _models(root, selection)
        # No Test data has been loaded yet. From this point every exception seals the attempt.
        outcome = {"status": "FAILED_LOCKED", "started_utc": utc(), "selection_manifest_sha256": LOCKED_HASH,
                   "test_membership_sha256": selection["test_membership_sha256"]}
        with attempt.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps({"started_utc": outcome["started_utc"], "selection_manifest_sha256": LOCKED_HASH,
                                     "authorized_sessions": 1}) + "\n")
        try:
            atomic_json(root / POLICY, active)
            session = final_test_partition(root / "data/splits", root / FEATURES, root / CONFIG, root,
                                           purpose="final_evaluation")
            _check(set(session.configuration_ids) == set(FINAL_CONFIGURATIONS), "Unexpected session scope")
            ordered_hash = _score_session(session, selection, models, costs, output)
            verify_saved_predictions(output, selection, ordered_hash)
            _check(all(file_digest(root / path) == digest for path, digest in paths.items()),
                   "Selection, config or dataset changed during evaluation")
            for key, row in selection["configurations"].items():
                for role, ref in row["artifacts"].items():
                    if key != "BASELINE" or role != "preprocessing":
                        _check(file_digest(root / ref["file"]) == ref["sha256"], f"{key} {role} changed")
            outcome.update(status="EVALUATED_LOCKED", candidates=len(FINAL_CONFIGURATIONS), samples=TEST_COUNT,
                           ordered_prediction_ids_sha256=ordered_hash)
        except BaseException as exc:
            outcome["error_type"] = type(exc).__name__
            # Keep underlying data and identifiers out of the publishable audit.
            raise
        finally:
            outcome["closed_utc"] = utc()
            log = root / LOG
            outcome["session_claimed"] = log.exists()
            if log.exists():
                outcome["access_log_sha256"] = file_digest(log)
            atomic_json(root / POLICY, {**locked_policy, **{
                k: active[k] for k in ("approval", "task10_approval", "selection_manifest_sha256", "authorization_record")},
                "status": outcome["status"]})
            publish_immutable(receipt, outcome)
    print(f"EXP-10 {outcome['status']}: {outcome['candidates']} configurations, {outcome['samples']} orders")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluate-once", action="store_true", required=True)
    parser.parse_args()
    run_once(Path(__file__).resolve().parents[2])
