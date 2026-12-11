"""Create EXP-02 comparison tables and figures from saved runs without fitting."""

import platform
from pathlib import Path

import numpy as np
import pandas as pd

from .baseline_outputs import _cpu_name
from .default_models import CONFIGURATIONS, MODEL_DIR, MODES, RESULT_DIR, artifact, read_json, write_json, write_table


def _csv(path):
    return pd.read_csv(path, keep_default_na=False, float_precision="round_trip")


def _comparison(metrics):
    score = metrics.loc[metrics["mode"].eq(MODES[0])].copy()
    baseline_ap = score.loc[score["model_id"].eq("BASELINE"), "ap"].item()
    score["delta_ap_vs_baseline"] = score["ap"] - baseline_ap
    score["relative_ap_change"] = score["delta_ap_vs_baseline"] / baseline_ap
    score["beats_baseline"] = score["delta_ap_vs_baseline"].gt(0)
    score["rank_within_set"] = score.loc[score["feature_set"].isin(["A", "B"])].groupby("feature_set")["ap"].rank(
        ascending=False, method="min").astype("Int64")
    a = score.loc[score["feature_set"].eq("A"), "ap"]
    score["best_a_ap"] = a.max() if len(a) == 4 else float("nan")
    score["dec057_descriptive_pass"] = pd.NA
    if len(a) == 4:
        mask = score["feature_set"].eq("B")
        score.loc[mask, "dec057_descriptive_pass"] = score.loc[mask, "ap"].gt(max(baseline_ap, a.max()))
    return score


def _paired(metrics, runtime):
    metric_names = ["ap", "precision", "recall", "f1", "roc_auc", "brier"]
    paired = metrics.loc[metrics["feature_set"].eq("A")].merge(
        metrics.loc[metrics["feature_set"].eq("B")], on=["algorithm", "mode"], suffixes=("_a", "_b"))
    out = paired[["algorithm", "mode"]].copy()
    for metric in metric_names:
        out[f"{metric}_a"] = paired[f"{metric}_a"]
        out[f"{metric}_b"] = paired[f"{metric}_b"]
        out[f"delta_{metric}_b_minus_a"] = paired[f"{metric}_b"] - paired[f"{metric}_a"]
    for label, operation in (("fit_seconds", "fit_total"),
                             ("inference_seconds", "inference_preprocess_and_predict_proba")):
        timings = runtime.loc[runtime["operation"].eq(operation)].set_index("model_id")["seconds"]
        out[f"{label}_a"] = paired["model_id_a"].map(timings)
        out[f"{label}_b"] = paired["model_id_b"].map(timings)
        out[f"delta_{label}_b_minus_a"] = out[f"{label}_b"] - out[f"{label}_a"]
    return out


def _figures(fig_dir, score, metrics, curves, runtime):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    subtitle = "Effective Validation · n = 12.541"
    fig_dir.mkdir(exist_ok=True)
    names = score["model_id"].tolist()
    colors = {"A": "#247ba0", "B": "#d76b39", "shared": "#70757d"}
    fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
    bars = ax.bar(names, score["ap"], color=score["feature_set"].map(colors))
    ax.bar_label(bars, fmt="%.4f", fontsize=8)
    ax.axhline(score["ap"].iat[0], linestyle="--", color=colors["shared"], linewidth=1)
    ax.set(title=f"Average Precision · {subtitle}\nXanh: Set A · cam: Set B · xám: Baseline", ylabel="AP",
           ylim=(0, score["ap"].max() * 1.23))
    fig.savefig(fig_dir / "01_ap_comparison.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True, layout="constrained")
    fields = ("precision", "recall", "f1")
    for ax, mode, label in zip(axes, MODES, ("Ngưỡng 0,5", "Ngưỡng tối đa F1"), strict=True):
        group = metrics.loc[metrics["mode"].eq(mode)]
        for i, field in enumerate(fields):
            ax.bar(np.arange(len(names)) + (i - 1) * .25, group[field], .25, label=field.capitalize())
        ax.set(xticks=range(len(names)), xticklabels=names, title=label, ylim=(0, 1.12))
        ax.tick_params(axis="x", labelrotation=40)
    axes[0].legend(loc="upper right")
    fig.suptitle(f"Precision, Recall, F1 · {subtitle}")
    fig.savefig(fig_dir / "02_threshold_comparison.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(10, 8), layout="constrained")
    for row, set_name in enumerate(("A", "B")):
        visible = ["BASELINE", *score.loc[score["feature_set"].eq(set_name), "model_id"]]
        for key in visible:
            pr, roc = curves[key]
            if key == "BASELINE":
                axes[row, 0].axhline(score["ap"].iat[0], linestyle="--", color="#70757d", label="Baseline (AP)")
                axes[row, 1].plot(roc["fpr"], roc["tpr"], "--", color="#70757d", label=key)
            else:
                axes[row, 0].plot(pr["recall"], pr["precision"], label=key)
                axes[row, 1].plot(roc["fpr"], roc["tpr"], label=key)
        axes[row, 0].set(title=f"Precision–Recall · Set {set_name}", xlabel="Recall", ylabel="Precision")
        axes[row, 1].set(title=f"ROC · Set {set_name}", xlabel="False Positive Rate", ylabel="True Positive Rate")
        axes[row, 0].legend(loc="upper right", fontsize=8)
        axes[row, 1].legend(loc="lower right", fontsize=8)
    fig.suptitle(f"Đường cong theo xác suất · {subtitle}")
    fig.savefig(fig_dir / "03_pr_roc_curves.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 5), layout="constrained")
    columns = ["tn", "fp", "fn", "tp"]
    for ax, mode, label in zip(axes, MODES, ("Ngưỡng 0,5", "Ngưỡng tối đa F1"), strict=True):
        data = metrics.loc[metrics["mode"].eq(mode), columns].to_numpy()
        ax.imshow(data, vmin=0, vmax=12541, cmap="Blues", aspect="auto")
        for (i, j), value in np.ndenumerate(data):
            ax.text(j, i, f"{value:,}", ha="center", va="center",
                    color="white" if value > 6270 else "#14263d")
        ax.set(yticks=range(len(names)), yticklabels=names, xticks=range(4),
               xticklabels=[c.upper() for c in columns], title=label)
    fig.suptitle(f"Confusion Matrix · {subtitle}")
    fig.savefig(fig_dir / "04_confusion_matrix.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), layout="constrained")
    for ax, operation, title in zip(axes, ("fit_total", "inference_preprocess_and_predict_proba"),
                                    ("Fit preprocessing và model", "Preprocessing và predict_proba · 12.541 đơn"),
                                    strict=True):
        data = runtime.loc[runtime["operation"].eq(operation)]
        ax.bar(data["model_id"], data["seconds"])
        ax.set(title=title, ylabel="Giây · thang log", yscale="log")
        ax.tick_params(axis="x", labelrotation=40)
    fig.savefig(fig_dir / "05_runtime.png", dpi=160)
    plt.close(fig)


def summarize(root):
    output = root / RESULT_DIR
    tables = output / "tables"
    tables.mkdir(exist_ok=True)
    baseline_tables = root / "results/baseline/tables"
    baseline = _csv(baseline_tables / "baseline_metrics.csv")
    baseline["algorithm"], baseline["feature_set"] = "baseline", "shared"
    base_time = _csv(baseline_tables / "runtime_metrics.csv").assign(
        model_id="BASELINE", model_bytes=418, pipeline_bytes=418, preprocessing_scope="not_applicable")
    metrics, runtime, status_rows, configurations, artifacts, curve_rows = [baseline], [base_time], [], [], [], []
    curves = {"BASELINE": (_csv(baseline_tables / "pr_curve.csv"), _csv(baseline_tables / "roc_curve.csv"))}
    for model_id in CONFIGURATIONS:
        record = read_json(output / "training_runs" / f"{model_id}.json")
        path = root / MODEL_DIR / model_id
        warning_file = path / "warnings.json"
        warnings = read_json(warning_file) if warning_file.exists() else []
        rss_scope = record.get("rss_scope", "venv_launcher_only")
        record["rss_scope"] = rss_scope
        record["launcher_peak_rss_bytes"] = record["peak_rss_bytes"] if rss_scope == "venv_launcher_only" else None
        if rss_scope == "venv_launcher_only":
            record["peak_rss_bytes"] = None
        status_rows.append({**record, "model_id": model_id, "warning_count": len(warnings),
                            "warnings": " | ".join(f"{w['category']}: {w['message']}" for w in warnings)})
        if record["status"] != "SUCCESS":
            continue
        manifest = read_json(path / "manifest.json")
        metrics.append(_csv(path / "metrics.csv").assign(experiment_id="EXP-02"))
        pair = (_csv(path / "pr_curve.csv"), _csv(path / "roc_curve.csv"))
        curves[model_id] = pair
        details = manifest["artifacts"]
        model_bytes, prep_bytes = (details[name]["bytes"] for name in ("model", "preprocessing"))
        runtime.append(_csv(path / "runtime.csv").assign(model_id=model_id, model_bytes=model_bytes,
                       pipeline_bytes=model_bytes + prep_bytes, preprocessing_scope="see operation"))
        configurations.append({**{k: manifest[k] for k in ("model_id", "algorithm", "feature_set", "seed",
                                                           "fit_rows", "validation_rows", "interpretation")},
                               "status": manifest["status"], "class_weight": "None",
                               "features": "|".join(manifest["features"]),
                               "imputation": manifest["preprocessing_contract"]["imputation"],
                               "scaling": "|".join(c for c in manifest["features"]
                                                  if c in manifest["preprocessing_contract"]["scale"]),
                               "locked_params_and_versions": (path / "manifest.json").relative_to(root).as_posix()})
        for role, entry in [*details.items(), ("manifest", artifact(path / "manifest.json"))]:
            artifacts.append({"model_id": model_id, "role": role, **entry,
                              "file": (path / entry["file"]).relative_to(root).as_posix()})
    full = pd.concat(metrics, ignore_index=True)
    times = pd.concat(runtime, ignore_index=True)
    score = _comparison(full)
    paired = _paired(full, times)
    for model_id, pair in curves.items():
        for kind, curve in zip(("pr", "roc"), pair, strict=True):
            curve_rows.append(curve.assign(model_id=model_id, curve=kind))
    values = {"default_model_metrics": full.loc[full["model_id"].ne("BASELINE")],
              "baseline_comparison": score, "set_ab_comparison": paired,
              "threshold_comparison": full[["model_id", "feature_set", "mode", "threshold", "precision_defined",
                                            "precision", "recall", "f1", "accuracy"]],
              "confusion_matrix": full[["model_id", "mode", "threshold", "samples", "tn", "fp", "fn", "tp"]],
              "runtime_comparison": times, "model_configuration": configurations, "artifact_manifest": artifacts,
              "training_status": status_rows, "curves": pd.concat(curve_rows, ignore_index=True)}
    for name, data in values.items():
        write_table(tables / f"{name}.csv", data)
    write_json(output / "runtime_environment.json", {
        "cpu": _cpu_name(), "system": platform.platform(), "python": platform.python_version(),
        "clock": "time.perf_counter", "worker_threads_max": 2, "concurrent_fits": 1,
        "holdout_batch": 12541, "inference_repetitions": 31, "inference_warmups": 3, "inference_aggregation": "median",
        "scope": "CPU; data in RAM; end-to-end includes fitted preprocessing and positive probability",
        "comparison_note": "Baseline uses its approved technical input without preprocessing; no new Baseline timing",
        "pipeline_bytes": "Compressed model plus preprocessing; threshold metadata has its own byte count",
    })
    _figures(output / "figures", score, full, curves, times)


if __name__ == "__main__":
    summarize(Path(__file__).resolve().parents[2])
