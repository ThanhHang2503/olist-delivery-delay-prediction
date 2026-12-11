"""Summarize the already sealed EXP-10 outputs without accessing Test again."""

from pathlib import Path

import numpy as np
import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.training.default_models import MODES, artifact, read_json, write_json, write_table
from .final_test_evaluation import LOG, LOCKED_HASH, MANIFEST, OUTPUT, POLICY, verify_saved_predictions
from .selection_contract import FINAL_CONFIGURATIONS
from .selection_review import csv_frame

SCORES = ("ap", "pr_auc_trapezoidal", "roc_auc", "precision", "recall", "f1", "accuracy", "brier")


def compare(selection, metrics):
    rows = []
    base_ap = metrics.loc[metrics["model_id"].eq("BASELINE") & metrics["threshold_role"].eq("official"), "ap"].item()
    for observed in metrics.to_dict("records"):
        model = observed["model_id"]
        role = observed["threshold_role"]
        ref = selection["configurations"][model]
        mode = ref["official_threshold_mode"] if role == "official" else next(k for k in MODES if k != ref["official_threshold_mode"])
        validation = ref["validation_metrics"][mode]
        row = {k: observed[k] for k in ("model_id", "candidate_id", "feature_set", "threshold_role", "threshold")}
        for name in SCORES:
            row.update({f"validation_{name}": validation[name], f"test_{name}": observed[name],
                        f"delta_{name}_test_minus_validation": observed[name] - validation[name]})
        row["relative_ap_test_vs_validation"] = row["delta_ap_test_minus_validation"] / validation["ap"]
        row["delta_ap_test_vs_baseline"] = observed["ap"] - base_ap
        row["relative_ap_test_vs_baseline"] = row["delta_ap_test_vs_baseline"] / base_ap
        rows.append(row)
    return pd.DataFrame(rows)


def pairwise(metrics, selection):
    indexed = metrics.set_index(["model_id", "threshold_role"])
    main, control = selection["main_model_id"], selection["control_model_id"]
    pairs = [("main_vs_baseline", main, "BASELINE"), ("main_vs_control", main, control)]
    pairs.extend((f"{prefix}_set_b_vs_a", f"{prefix}-B", f"{prefix}-A") for prefix in ("LR", "DT", "RF", "LGBM"))
    records = []
    for pair, left, right in pairs:
        for role in ("official", "comparison"):
            a, b = indexed.loc[(left, role)], indexed.loc[(right, role)]
            records.append({"comparison": pair, "candidate_model": left, "reference_model": right, "threshold_role": role,
                            **{f"candidate_{k}": a[k] for k in SCORES}, **{f"reference_{k}": b[k] for k in SCORES},
                            **{f"delta_{k}": a[k]-b[k] for k in SCORES}, "relative_delta_ap": (a["ap"]-b["ap"])/b["ap"]})
    return records


def _figures(output, metrics, summary, runtime):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    figures = output / "figures"
    figures.mkdir(exist_ok=True)
    names = list(FINAL_CONFIGURATIONS)
    official = metrics.loc[metrics["threshold_role"].eq("official")].set_index("model_id").loc[names]
    official_summary = summary.loc[summary["threshold_role"].eq("official")].set_index("model_id").loc[names]
    baseline_ap = official.loc["BASELINE", "ap"]
    count = official["samples"].iat[0]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
    ax.bar(x-.19, official_summary["validation_ap"], .38, label="Effective Validation", color="#6988aa")
    ax.bar(x+.19, official_summary["test_ap"], .38, label="Test", color="#b5522b")
    ax.set(xticks=x, xticklabels=names, ylabel="Average Precision", title=f"So sánh AP · Test n={count:,}")
    ax.legend()
    fig.savefig(figures / "01_ap_validation_test.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True, layout="constrained")
    for ax, role, title in zip(axes, ("official", "comparison"), ("Ngưỡng chính thức", "Ngưỡng đối chứng"), strict=True):
        rows = metrics.loc[metrics["threshold_role"].eq(role)].set_index("model_id").loc[names]
        for i, key in enumerate(("precision", "recall", "f1")):
            ax.bar(x+(i-1)*.23, rows[key], .23, label=key.capitalize())
        ax.set(xticks=x, xticklabels=names, ylim=(0, 1.12), title=title)
        ax.tick_params(axis="x", labelrotation=30)
    axes[0].legend()
    fig.suptitle(f"Precision, Recall và F1 · Test n={count:,}")
    fig.savefig(figures / "02_threshold_scores.png", dpi=150)
    plt.close(fig)

    pr, roc = (csv_frame(output / "tables" / f"{side}_curve.csv") for side in ("pr", "roc"))
    fig, axes = plt.subplots(2, 2, figsize=(10, 8), layout="constrained")
    for i, set_name in enumerate(("A", "B")):
        axes[i,0].axhline(baseline_ap, color="#606c78", linestyle="--", label="Tỷ lệ dương / AP Baseline")
        axes[i,1].plot([0, 1], [0, 1], "--", color="#606c78", label="ROC Baseline")
        for key in names:
            if key.endswith(f"-{set_name}"):
                p, r = (curve.loc[curve["model_id"].eq(key)] for curve in (pr, roc))
                axes[i,0].plot(p["recall"], p["precision"], label=key)
                axes[i,1].plot(r["fpr"], r["tpr"], label=key)
        axes[i,0].set(title=f"Precision–Recall · Set {set_name}", xlabel="Recall", ylabel="Precision")
        axes[i,1].set(title=f"ROC · Set {set_name}", xlabel="False Positive Rate", ylabel="True Positive Rate")
        axes[i,0].legend(loc="upper right", fontsize=8)
        axes[i,1].legend(loc="lower right", fontsize=8)
    fig.suptitle(f"Đường cong theo xác suất đã lưu · Test n={count:,}")
    fig.savefig(figures / "03_pr_roc_curves.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), layout="constrained")
    for ax, role, title in zip(axes, ("official", "comparison"), ("Ngưỡng chính thức", "Ngưỡng đối chứng"), strict=True):
        rows = metrics.loc[metrics["threshold_role"].eq(role)].set_index("model_id").loc[names]
        matrix = rows[["tn", "fp", "fn", "tp"]].to_numpy()
        ax.imshow(matrix, aspect="auto", vmin=0, vmax=count, cmap="Blues")
        for (i, j), n in np.ndenumerate(matrix):
            ax.text(j, i, f"{n:,}", ha="center", va="center", color="white" if n > count/2 else "#14263d")
        ax.set(xticks=range(4), xticklabels=["TN", "FP", "FN", "TP"], yticks=range(len(names)),
               yticklabels=names, title=title)
    fig.suptitle(f"Confusion Matrix · Test n={count:,}")
    fig.savefig(figures / "04_confusion_matrix.png", dpi=150)
    plt.close(fig)

    cal = csv_frame(output / "tables/calibration_curve.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), layout="constrained")
    for ax, set_name in zip(axes, ("A", "B"), strict=True):
        ax.plot([0, 1], [0, 1], "--", color="#606c78", label="Tham chiếu")
        for key in ("BASELINE", *[name for name in names if name.endswith(f"-{set_name}")]):
            row = cal.loc[cal["model_id"].eq(key)]
            ax.plot(row["mean_probability"], row["observed_positive_fraction"],
                    marker="o", linestyle="-" if len(row) > 1 else "None", label=key)
        ax.set(title=f"Set {set_name} · 10 bin đều", xlabel="Xác suất dự báo trung bình", ylabel="Tỷ lệ trễ quan sát")
        ax.legend(fontsize=8)
    fig.suptitle(f"Calibration Curve mô tả · Test n={count:,}")
    fig.savefig(figures / "05_calibration_curve.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), layout="constrained")
    rows = runtime.set_index("model_id").loc[names]
    for ax, column, title in zip(axes, ("training_seconds_saved", "seconds"),
                                 ("Thời gian fit đã lưu", "Inference cả batch Test"), strict=True):
        ax.bar(names, rows[column]*1000, color="#24789e")
        ax.set(yscale="log", ylabel="ms · thang log", title=title)
        ax.tick_params(axis="x", labelrotation=32)
    fig.savefig(figures / "06_runtime.png", dpi=150)
    plt.close(fig)


def summarize(root):
    output = root / OUTPUT
    table = output / "tables"
    outcome = read_json(output / "session_outcome.json")
    policy = read_json(root / POLICY)
    if (outcome["status"] != "EVALUATED_LOCKED" or policy["status"] != "EVALUATED_LOCKED"
            or file_digest(root / MANIFEST) != LOCKED_HASH or file_digest(root / LOG) != outcome["access_log_sha256"]):
        raise ValueError("EXP-10 was not successfully evaluated and sealed")
    selection = read_json(root / MANIFEST)
    verify_saved_predictions(output, selection, outcome["ordered_prediction_ids_sha256"])
    metrics, runtime = (csv_frame(table / f"{name}.csv") for name in ("test_metrics", "runtime"))
    summary = compare(selection, metrics)
    write_table(table / "validation_test_comparison.csv", summary)
    write_table(table / "pairwise_comparison.csv", pairwise(metrics, selection))
    write_table(table / "confusion_matrix.csv", metrics[["model_id", "threshold_role", "threshold", "tn", "fp", "fn", "tp"]])
    _figures(output, metrics, summary, runtime)
    evidence = sorted([*table.glob("*.csv"), *(output / "figures").glob("*.png"), *(output / "predictions").glob("*.csv"),
                       output / "session_attempt.json", output / "session_outcome.json", output / "authorization.json", root / LOG])
    manifest = {**outcome, "experiment_id": "EXP-10", "scope": list(FINAL_CONFIGURATIONS),
                "main_model_id": selection["main_model_id"], "control_model_id": selection["control_model_id"],
                "test_policy_sha256": file_digest(root / POLICY),
                "artifacts": [{**artifact(p, "local" if p.parent.name == "predictions" or p == root / LOG else "aggregate"),
                               "file": p.relative_to(root).as_posix()} for p in evidence]}
    write_json(output / "result_manifest.json", manifest)
    print(f"PASS published {len(evidence)} result artifacts from saved predictions; Test remains sealed")


if __name__ == "__main__":
    summarize(Path(__file__).resolve().parents[2])
