"""EXP-02 workers: one approved fit per configuration on development only."""

import argparse
import json
import os
import platform
import tempfile
import warnings
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve
from threadpoolctl import threadpool_limits

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.evaluation import evaluate, select_threshold
from src.experimental_design.preprocessing import build_model, columns_for, positive_probability, training_xy, xy
from src.experimental_design.selection_contract import FINAL_CONFIGURATIONS
from src.feature_engineering.features import ORDER_ID, TARGET
from .benchmark import measure_inference
from .train_baseline import load_development

CONFIGURATIONS = {key: pair for key, pair in FINAL_CONFIGURATIONS.items() if key != "BASELINE"}
MODEL_DIR = Path("models/before_tuning")
RESULT_DIR = Path("results/default_models")
STATUS = "BEFORE_TUNING"
MODES = ("default_0_5", "max_f1_validation")
BASELINE_SHA256 = "5545fd94c53045117984d2e6532b8034bf443c04859ea20beaea5208d17a556d"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, record):
    path.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def write_table(path, records):
    pd.DataFrame(records).to_csv(path, index=False, lineterminator="\n")


def artifact(path, visibility="aggregate"):
    return {"file": path.name, "sha256": file_digest(path), "bytes": path.stat().st_size, "visibility": visibility}


def baseline_reference(root, identity):
    manifest = root / "results/baseline/tables/baseline_manifest.csv"
    baseline_dir = root / "models/baseline"
    metadata = read_json(baseline_dir / "artifact_manifest.json")
    if (metadata["status"] != "APPROVED"
            or any(metadata[key] != value for key, value in identity.items())
            or file_digest(baseline_dir / "baseline.joblib") != BASELINE_SHA256):
        raise ValueError("The approved Baseline artifact is not tied to this development split")
    for row in pd.read_csv(manifest).to_dict("records"):
        if row["status"] != "APPROVED" or file_digest(root / row["file"]) != row["sha256"]:
            raise ValueError(f"Changed Baseline evidence: {row['file']}")
    path = manifest.parent / "baseline_metrics.csv"
    # The round-trip parser preserves the exact published AP for strict comparison.
    metrics = pd.read_csv(path, keep_default_na=False, float_precision="round_trip")
    if (metrics["mode"].tolist() != list(MODES) or metrics["ap"].nunique() != 1
            or round(metrics["ap"].iat[0], 6) != .042820):
        raise ValueError("Unexpected approved Baseline AP")
    return metrics, file_digest(path)


def configured_pipeline(config, algorithm, feature_set):
    pipeline = build_model(config, algorithm, feature_set)
    params = pipeline.named_steps["model"].get_params()
    expected = {**config["models"][algorithm], "random_state": config["seed"], "class_weight": None}
    if algorithm == "random_forest":
        expected["criterion"] = "gini"
    if any(params.get(key) != value for key, value in expected.items()):
        raise ValueError(f"Model factory disagrees with DEC-052 for {algorithm}")
    return pipeline


def fit_default(pipeline, train, config, feature_set):
    if train.purpose != "train":
        raise PermissionError("EXP-02 requires Effective Train")
    x, y = training_xy(train, config, feature_set)
    prep, estimator = pipeline.named_steps["preprocess"], pipeline.named_steps["model"]
    start = perf_counter()
    transformed = prep.fit_transform(x, y)
    preprocessed = perf_counter()
    if len(transformed) != len(y):
        raise ValueError("Preprocessing changed Effective Train membership")
    estimator.fit(transformed, y)
    finished = perf_counter()
    return {"fit_preprocessing": preprocessed - start, "fit_model": finished - preprocessed,
            "fit_total": finished - start}


def _evaluate_holdout(pipeline, holdout, config, feature_set):
    if holdout.purpose != "holdout_selection":
        raise PermissionError("EXP-02 evaluation requires Effective Validation")
    x, y = xy(holdout, config, feature_set)
    transformed = pipeline.named_steps["preprocess"].transform(x)
    estimator = pipeline.named_steps["model"]
    if estimator.classes_.tolist() != [0, 1] or len(transformed) != len(y):
        raise ValueError("Unexpected class order or changed validation membership")
    scores = positive_probability(pipeline, x)
    fixed = evaluate(y, scores, config["evaluation"]["default_threshold"])
    maximum = select_threshold(holdout, scores)
    runtime = measure_inference({
        "inference_preprocess_and_predict_proba": lambda: positive_probability(pipeline, x),
        "inference_model_only_predict_proba": lambda: positive_probability(estimator, transformed),
    }, n_samples=len(x))
    precision, recall, pr_cuts = precision_recall_curve(y, scores)
    fpr, tpr, roc_cuts = roc_curve(y, scores)
    return scores, (fixed, maximum), runtime, (
        {"precision": precision, "recall": recall, "threshold": [*pr_cuts, None]},
        {"fpr": fpr, "tpr": tpr, "threshold": ["inf", *roc_cuts[1:]]},
    )


def _publish(staging, model_id, algorithm, feature_set, config, identity, versions, train, holdout,
             pipeline, fit, scores, assessments, timings, curves, recorded, *, experiment_id="EXP-02",
             status=STATUS, cv=None):
    prep, estimator = pipeline.named_steps["preprocess"], pipeline.named_steps["model"]
    model_path, prep_path = (staging / name for name in ("model.joblib", "preprocessing.joblib"))
    joblib.dump(estimator, model_path, compress=3, protocol=5)
    joblib.dump(prep, prep_path, compress=3, protocol=5)
    model_ref, prep_ref = artifact(model_path, "local"), artifact(prep_path, "local")
    threshold_path = staging / "threshold.json"
    write_json(threshold_path, {
        "model_id": model_id, "status": status, "comparison_operator": ">=",
        "default_threshold": assessments[0]["threshold"], "threshold": assessments[1]["threshold"],
        "selection_partition": "effective_validation", "objective": "max_f1",
        "tie_break": config["evaluation"]["threshold_tie_break"],
        "model_sha256": model_ref["sha256"], "preprocessing_sha256": prep_ref["sha256"],
        "config_sha256": identity["config_sha256"],
        "effective_validation_membership_sha256": identity["effective_validation_membership_sha256"],
    })
    prediction = staging / "validation_predictions.csv"
    write_table(prediction, {ORDER_ID: holdout.rows[ORDER_ID], TARGET: holdout.rows[TARGET], "positive_probability": scores,
                             "predicted_at_0_5": (scores >= assessments[0]["threshold"]).astype(int),
                             "predicted_at_max_f1": (scores >= assessments[1]["threshold"]).astype(int)})
    metrics = [dict(row, model_id=model_id, algorithm=algorithm, feature_set=feature_set, mode=mode,
                    samples=len(scores), partition="effective_validation",
                    cv_ap_mean=cv["mean_cv_ap"] if cv else "N/A", cv_ap_std=cv["std_cv_ap"] if cv else "N/A")
               for mode, row in zip(MODES, assessments, strict=True)]
    write_table(staging / "metrics.csv", metrics)
    write_table(staging / "pr_curve.csv", curves[0])
    write_table(staging / "roc_curve.csv", curves[1])
    counts = np.bincount(train.rows[TARGET].to_numpy(), minlength=2)
    expected_weights = (len(train.rows) / (2 * counts)).tolist() if estimator.class_weight == "balanced" else None
    write_json(staging / "manifest.json", {
        **identity, "experiment_id": experiment_id, "model_id": model_id, "status": status, "algorithm": algorithm,
        "feature_set": feature_set, "features": columns_for(config, feature_set),
        "interpretation": config["model_input"][f"set_{feature_set}"],
        "preprocessing_contract": config["preprocessing"][algorithm],
        "transformed_features": prep.get_feature_names_out().tolist(),
        "hyperparameters": estimator.get_params(), "seed": config["seed"], "class_weight": estimator.class_weight,
        "fit_rows": len(train.rows), "validation_rows": len(scores), "class_order": estimator.classes_.tolist(),
        "fit_partition": "effective_train", "validation_partition": "effective_validation",
        "fit_count": 1, "python": platform.python_version(), "library_versions": versions,
        **({"cv_selection": cv, "fit_class_counts": counts.tolist(),
            "expected_balanced_fit_weights": expected_weights} if cv else {}),
        "artifacts": {"model": model_ref, "preprocessing": prep_ref, "threshold": artifact(threshold_path),
                      "predictions": artifact(prediction, "local"), **{
                          key: artifact(staging / f"{key}.csv") for key in ("metrics", "pr_curve", "roc_curve")}},
    })
    sample_count = len(train.rows)
    fit_rows = [{"operation": name, "samples": sample_count, "batch_size": sample_count,
                 "repetitions": 1, "warmups": 0, "aggregation": "single", "seconds": elapsed,
                 "seconds_per_order": elapsed / sample_count} for name, elapsed in fit.items()]
    write_table(staging / "runtime.csv", fit_rows + timings)
    write_json(staging / "warnings.json", [{"category": item.category.__name__, "message": str(item.message)}
                                           for item in recorded])


def run_worker(root, model_id, *, output_root=None):
    pid_file = os.environ.get("OLIST_EXP02_WORKER_PID_FILE")
    if pid_file:
        Path(pid_file).write_text(str(os.getpid()) + "\n", encoding="ascii")
    algorithm, feature_set = CONFIGURATIONS[model_id]
    parent = (output_root or root) / MODEL_DIR
    parent.mkdir(parents=True, exist_ok=True)
    destination = parent / model_id
    if destination.exists():
        raise FileExistsError(f"Protected Before Tuning artifact already exists: {model_id}")
    config = read_json(root / "configs/experimental_protocol.json")
    development, identity = load_development(root)
    train, holdout = development["train"], development["holdout_selection"]
    pins = (line.split("==")[0] for line in (root / "requirements.txt").read_text().splitlines()
            if line and not line.startswith("#"))
    versions = {name: version(name) for name in pins}
    with (tempfile.TemporaryDirectory(prefix=".exp02-", dir=parent) as temporary,
          threadpool_limits(limits=config["tuning"]["worker_threads_max"]),
          warnings.catch_warnings(record=True) as recorded):
        warnings.simplefilter("always")
        pipeline = configured_pipeline(config, algorithm, feature_set)
        fit = fit_default(pipeline, train, config, feature_set)
        scores, assessments, times, curves = _evaluate_holdout(pipeline, holdout, config, feature_set)
        staging = Path(temporary) / "run"
        staging.mkdir()
        _publish(staging, model_id, algorithm, feature_set, config, identity, versions, train, holdout,
                 pipeline, fit, scores, assessments, times, curves, recorded)
        staging.rename(destination)
    print(f"{model_id}: AP={assessments[0]['ap']:.12f} fit={fit['fit_total']:.3f}s", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_id", choices=CONFIGURATIONS)
    parser.add_argument("--artifact-root", type=Path, help="Isolated output root for a verification run")
    args = parser.parse_args()
    run_worker(Path(__file__).resolve().parents[2], args.model_id, output_root=args.artifact_root)
