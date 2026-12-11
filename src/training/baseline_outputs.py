"""Deterministic EXP-01 evidence and separate observed runtime metadata."""

import json
import platform
from importlib.metadata import version

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import ORDER_ID, TARGET

EXPERIMENT = "EXP-01"
MODEL_ID = "BASELINE"
PENDING_STATUS = "PENDING_TASK07_APPROVAL"
HOLDOUT = "effective_validation"


def _json(path, record):
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def _csv(path, rows):
    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")


def _cpu_name():
    if platform.system() == "Windows":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    return platform.processor() or platform.machine()


def _figures(directory, comparisons, pr, roc, sample_count):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    directory.mkdir()
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.1), layout="constrained")
    for axis, row, name in zip(axes, comparisons, ("Mặc định", "Tối đa F1"), strict=True):
        matrix = np.array([[row["tn"], row["fp"]], [row["fn"], row["tp"]]])
        axis.imshow(matrix, cmap="Blues", vmin=0, vmax=sample_count)
        for (i, j), count in np.ndenumerate(matrix):
            axis.text(j, i, f"{count:,}", ha="center", va="center", fontsize=13,
                      color="white" if count > sample_count / 2 else "#102540")
        axis.set(xticks=[0, 1], yticks=[0, 1], xlabel="Nhãn dự báo", ylabel="Nhãn thực tế",
                 title=f"{name} · ngưỡng {row['threshold']:.6f}")
    fig.suptitle(f"Baseline · Confusion Matrix · Effective Validation (n={sample_count:,})")
    fig.savefig(directory / "01_confusion_matrix.png", dpi=160)
    plt.close(fig)

    default = comparisons[0]
    score = comparisons[1]["threshold"]
    fig, axis = plt.subplots(figsize=(7, 4.6), layout="constrained")
    axis.plot(pr["recall"], pr["precision"], marker="o", color="#205f9a", label="Đường nối dùng tính diện tích hình thang")
    axis.axhline(default["ap"], color="#a80e43", linestyle="--", label=f"AP / tỷ lệ trễ = {default['ap']:.4f}")
    axis.set(xlim=(-.03, 1.03), ylim=(-.03, 1.03), xlabel="Recall", ylabel="Precision",
             title=f"Precision–Recall · Effective Validation (n={sample_count:,})\n"
                   f"Điểm hằng {score:.6f} · PR-AUC hình thang = {default['pr_auc_trapezoidal']:.4f}")
    axis.legend(loc="upper right", fontsize=8)
    fig.savefig(directory / "02_precision_recall_curve.png", dpi=160)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(7, 4.6), layout="constrained")
    axis.plot(roc["fpr"], roc["tpr"], color="#205f9a", linewidth=2, marker="o", label="ROC của Baseline")
    axis.plot([0, 1], [0, 1], color="#a80e43", linestyle="--", label="Đường tham chiếu")
    axis.set(xlim=(-.03, 1.03), ylim=(-.03, 1.03), xlabel="False Positive Rate", ylabel="True Positive Rate",
             title=f"ROC · Effective Validation (n={sample_count:,})\n"
                   f"Điểm hằng {score:.6f} · ROC-AUC = {default['roc_auc']:.2f}")
    axis.legend(loc="lower right")
    fig.savefig(directory / "03_roc_curve.png", dpi=160)
    plt.close(fig)


def write_outputs(root, model_dir, result_dir, identity, model, train, holdout, scores,
                  default, tuned, fit_time, runtime, *, verification, status):
    tables, predictions = result_dir / "tables", result_dir / "predictions"
    tables.mkdir()
    predictions.mkdir()
    actual = holdout.rows[TARGET].to_numpy()
    train_counts = np.bincount(train.rows[TARGET], minlength=2)
    modes = ("default_0_5", "max_f1_validation")
    comparison = [{"experiment_id": EXPERIMENT, "model_id": MODEL_ID, "partition": HOLDOUT,
                   "mode": mode, "samples": len(actual), **metrics}
                  for mode, metrics in zip(modes, (default, tuned), strict=True)]
    _csv(tables / "baseline_prior.csv", [
        {"partition": "effective_train", "class_label": int(label), "class_count": int(train_counts[label]),
         "class_prior": float(prior), "fit_samples": int(train_counts.sum()), "majority": prior > .5}
        for label, prior in zip(model.classes_, model.class_prior_, strict=True)
    ])
    _csv(tables / "baseline_metrics.csv", [dict(row, cv_ap_mean="N/A", cv_ap_std="N/A") for row in comparison])
    _csv(tables / "threshold_comparison.csv", [
        {k: row[k] for k in ("mode", "threshold", "samples", "precision_defined", "precision", "recall", "f1", "accuracy")}
        | {"predicted_positive": row["tp"] + row["fp"], "predicted_negative": row["tn"] + row["fn"]}
        for row in comparison
    ])
    _csv(tables / "confusion_matrix.csv", [
        {k: row[k] for k in ("partition", "mode", "threshold", "samples", "tn", "fp", "fn", "tp")}
        for row in comparison
    ])
    precision, recall, pr_thresholds = precision_recall_curve(actual, scores)
    fpr, tpr, roc_thresholds = roc_curve(actual, scores)
    pr, roc = {"precision": precision, "recall": recall, "threshold": [*pr_thresholds, None]}, {
        "fpr": fpr, "tpr": tpr, "threshold": ["inf", *roc_thresholds[1:]],
    }
    _csv(tables / "pr_curve.csv", pr)
    _csv(tables / "roc_curve.csv", roc)
    _figures(result_dir / "figures", comparison, pr, roc, len(actual))
    prediction_path = predictions / "effective_validation_predictions.csv"
    _csv(prediction_path, {
        ORDER_ID: holdout.rows[ORDER_ID].tolist(), TARGET: actual, "positive_probability": scores,
        "predicted_at_0_5": (scores >= default["threshold"]).astype(int),
        "predicted_at_max_f1": (scores >= tuned["threshold"]).astype(int),
    })

    model_path = model_dir / "baseline.joblib"
    threshold_path = model_dir / "threshold.json"
    model_hash = file_digest(model_path)
    _json(threshold_path, {
        "status": status, "model_id": MODEL_ID, "threshold": default["threshold"], "comparison_operator": ">=",
        "selection_partition": "locked_baseline_default", "model_sha256": model_hash, "preprocessing_sha256": None,
        "config_sha256": identity["config_sha256"], "split_manifest_sha256": identity["split_manifest_sha256"],
        "effective_validation_membership_sha256": identity["effective_validation_membership_sha256"],
        "max_f1_development": {"threshold": tuned["threshold"], "selection_partition": HOLDOUT,
                               "objective": "f1", "tie_break": ["higher_precision", "higher_threshold"],
                               "candidate_thresholds": sorted({default["threshold"], *map(float, np.unique(scores))})},
        "final_test_selection_manifest": False,
    })
    pinned = (line.split("==")[0] for line in (root / "requirements.txt").read_text().splitlines()
              if line and not line.startswith("#"))
    metadata_path = model_dir / "model_metadata.json"
    _json(metadata_path, {
        **identity, "experiment_id": EXPERIMENT, "model_id": MODEL_ID, "algorithm": "baseline",
        "status": status, "seed": model.random_state, "class_weight": None, "fit_samples": int(train_counts.sum()),
        "shared_by": ["A", "B"], "feature_set": "shared",
        "feature_contract": {"research_features": [], "technical_input": "one all-zero uint8 column",
                             "input_uses_order_id_timestamp_or_target": False},
        "preprocessing": {"status": "not_applicable"},
        "estimator": "sklearn.dummy.DummyClassifier", "hyperparameters": {"strategy": model.strategy},
        "classes": model.classes_.tolist(), "class_counts": train_counts.tolist(),
        "class_prior": model.class_prior_.tolist(), "positive_label": 1,
        "python": platform.python_version(), "library_versions": {name: version(name) for name in pinned},
        "model_sha256": model_hash, "model_size_bytes": model_path.stat().st_size,
        "threshold_sha256": file_digest(threshold_path), "fit_partition": "effective_train",
        "scoring_partition": HOLDOUT, "cv": "not_applicable", "refit": False, "calibration": False,
    })
    artifacts = {p.name: {"file": p.name, "sha256": file_digest(p), "bytes": p.stat().st_size}
                 for p in (model_path, threshold_path, metadata_path)}
    _json(model_dir / "artifact_manifest.json", {
        **identity, "experiment_id": EXPERIMENT, "model_id": MODEL_ID, "status": status,
        "artifacts": {"model": artifacts[model_path.name], "threshold": artifacts[threshold_path.name],
                      "metadata": artifacts[metadata_path.name], "preprocessing": {"status": "not_applicable"}},
        "final_test_selection_manifest": False,
    })

    public_files = sorted([*tables.glob("*.csv"), *(result_dir / "figures").glob("*.png")])
    records = [
        (f"models/baseline/{p.name}", p, "local" if p == model_path else "aggregate")
        for p in (model_path, threshold_path, metadata_path, model_dir / "artifact_manifest.json")
    ]
    records += [(f"results/baseline/{p.relative_to(result_dir).as_posix()}", p, "aggregate") for p in public_files]
    records.append(("results/baseline/predictions/effective_validation_predictions.csv", prediction_path, "local"))
    _csv(tables / "baseline_manifest.csv", [
        {"file": name, "sha256": file_digest(path), "bytes": path.stat().st_size, "visibility": visibility,
         "experiment_id": EXPERIMENT, "model_id": MODEL_ID, "status": status}
        for name, path, visibility in records
    ])
    if not verification:
        _csv(tables / "runtime_metrics.csv", [
            {"operation": "fit", "samples": len(train.rows), "batch_size": len(train.rows), "repetitions": 1,
             "warmups": 0, "aggregation": "single", "seconds": fit_time, "seconds_per_order": fit_time / len(train.rows)},
            *runtime,
        ])
        _json(result_dir / "runtime_environment.json", {
            "cpu": _cpu_name(), "system": platform.platform(), "python": platform.python_version(),
            "clock": "time.perf_counter (wall-clock seconds)", "worker_threads_max": 2,
            "scope": "In-memory full batch; excludes loading, synthetic input creation, I/O and preprocessing",
            "fit_scope": "DummyClassifier.fit only; official fit count 1; no warm-up",
            "inference_scope": "Positive probability extraction and/or vectorized threshold application",
            "model_bytes": model_path.stat().st_size,
        })
