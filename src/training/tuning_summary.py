"""Summarize EXP-03 through EXP-05 without refitting any model."""

import json
import platform
from pathlib import Path

import pandas as pd

from .baseline_outputs import _cpu_name
from .default_models import MODES, artifact, read_json, write_json, write_table
from .run_tuning import registered
from .tuning_plan import MODELS, OUTPUT, group

BASELINE_AP = .042819551869866836
METRICS = ["ap", "precision", "recall", "f1", "roc_auc", "pr_auc_trapezoidal", "accuracy", "brier"]


def _csv(path):
    return pd.read_csv(path, keep_default_na=False, float_precision="round_trip")


def _trial_rows(root, plan, chosen):
    out = root / OUTPUT
    trial_rows, fold_rows = [], []
    for trial in plan["trials"]:
        rec = registered(out / "trials" / trial["trial_id"], trial, chosen["identity"])
        prefix = dict(trial, parameters=json.dumps(trial["parameters"], sort_keys=True, separators=(",", ":")),
                      candidate_id=group(trial))
        included = {k: v for k, v in rec.items() if k not in {"trial", "identity", "folds"}}
        trial_rows.append({**prefix, **included, "completed_folds": len(rec["folds"]),
                           "warning_count": sum(len(f["warnings"]) for f in rec["folds"])})
        for row in rec["folds"]:
            fold_rows.append({**prefix, **row, "warnings": json.dumps(row["warnings"], ensure_ascii=False),
                              "expected_balanced_train_weights": json.dumps(row["expected_balanced_train_weights"])})
    return pd.DataFrame(trial_rows), pd.DataFrame(fold_rows)


def _models(root, chosen):
    out = root / OUTPUT
    results, runtime, artifacts, curves, status = [], [], [], [], []
    for model_id, cv in chosen["selected"].items():
        record = read_json(out / "holdout_runs" / model_id / "attempt-001/terminal.json")
        status.append(dict(record, model_id=model_id))
        if record["status"] != "COMPLETED":
            continue
        path = root / MODELS / model_id
        manifest = read_json(path / "manifest.json")
        weight_mode = cv["trial"]["weight_mode"]
        results.append(_csv(path / "metrics.csv").assign(
            weight_mode=weight_mode, cv_trial_id=cv["trial"]["trial_id"],
            cv_to_holdout_ap=lambda r: r["ap"] - r["cv_ap_mean"],
            delta_ap_vs_baseline=lambda r: r["ap"] - BASELINE_AP,
        ))
        files = manifest["artifacts"]
        native, prep = files["model"]["bytes"], files["preprocessing"]["bytes"]
        runtime.append(_csv(path / "runtime.csv").assign(
            model_id=model_id, peak_rss_bytes=record["peak_rss_bytes"],
            descendant_count=record["descendant_count"], model_bytes=native, pipeline_bytes=native+prep,
            warnings=len(read_json(path / "warnings.json"))))
        curves.append(_csv(path / "pr_curve.csv").assign(model_id=model_id))
        for role, entry in {**files, "manifest": artifact(path / "manifest.json")}.items():
            artifacts.append(dict(entry, model_id=model_id, role=role,
                                  file=(path / entry["file"]).relative_to(root).as_posix()))
    return (pd.concat(results, ignore_index=True), pd.concat(runtime, ignore_index=True),
            pd.DataFrame(artifacts), pd.concat(curves, ignore_index=True), pd.DataFrame(status))


def _paired(frame, keys, side, left, right, fields):
    a, b = (frame.loc[frame[side].eq(value), [*keys, *fields]] for value in (left, right))
    merged = a.merge(b, on=keys, suffixes=(f"_{left}", f"_{right}"), validate="one_to_one")
    for metric in fields:
        merged[f"delta_{metric}_{right}_minus_{left}"] = merged[f"{metric}_{right}"] - merged[f"{metric}_{left}"]
    return merged


def _comparisons(root, trials, metrics, runtime):
    official = _csv(root / "results/default_models/tables/baseline_comparison.csv")
    assert official.loc[official["model_id"].eq("BASELINE"), "ap"].item() == BASELINE_AP
    default = metrics.loc[metrics["mode"].eq(MODES[0])].copy()
    o = official.loc[official["feature_set"].isin(["A", "B"]), ["model_id", "algorithm", "feature_set", "ap"]]
    none = default.loc[default["weight_mode"].eq("none"), ["algorithm", "feature_set", "ap"]]
    before_after = o.merge(none, on=["algorithm", "feature_set"], suffixes=("_before", "_after"), how="left")
    before_after["delta_ap_after_minus_before"] = before_after["ap_after"] - before_after["ap_before"]
    cv_pair = _paired(trials.loc[trials["status"].eq("COMPLETED")],
                      ["algorithm", "feature_set", "trial_order", "parameters"], "weight_mode", "none", "balanced",
                      ["mean_cv_ap", "std_cv_ap", "worker_seconds", "peak_rss_bytes"])
    fit = runtime.loc[runtime["operation"].eq("fit_total")].set_index("model_id")
    scored = metrics.assign(fit_seconds=metrics["model_id"].map(fit["seconds"]),
                            peak_rss_bytes=metrics["model_id"].map(fit["peak_rss_bytes"]))
    fields = [*METRICS, "tn", "fp", "fn", "tp", "fit_seconds", "peak_rss_bytes"]
    weight = _paired(scored, ["algorithm", "feature_set", "mode"], "weight_mode", "none", "balanced", fields)
    sets = _paired(scored, ["algorithm", "weight_mode", "mode"], "feature_set", "A", "B", fields)
    default["stage"] = "AFTER_TUNING"
    before = o.assign(stage="BEFORE_TUNING", weight_mode="none")
    pooled = pd.concat([before, default[["model_id", "algorithm", "feature_set", "weight_mode", "ap", "stage"]]],
                       ignore_index=True)
    best_a = pooled.loc[pooled["feature_set"].eq("A"), "ap"].max()
    default["best_after_a_ap"] = default.loc[default["feature_set"].eq("A"), "ap"].max()
    default["dec057_descriptive_pass"] = default["feature_set"].eq("B") & default["ap"].gt(
        max(BASELINE_AP, default["best_after_a_ap"].iat[0]))
    pooled["best_a_ap"] = best_a
    pooled["delta_ap_vs_baseline"] = pooled["ap"] - BASELINE_AP
    pooled["dec057_descriptive_pass"] = pooled["feature_set"].eq("B") & pooled["ap"].gt(max(BASELINE_AP, best_a))
    pooled["rank_within_set"] = pooled.groupby("feature_set")["ap"].rank(ascending=False, method="min").astype(int)
    return {"before_after_comparison": before_after, "class_weight_paired_cv": cv_pair,
            "class_weight_comparison": weight, "set_ab_comparison": sets, "baseline_comparison": default,
            "candidate_comparison_descriptive": pooled}


def _figures(output, metrics, cv, before_after, curves, runtime):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    import numpy as np

    output.mkdir(exist_ok=True)
    dev = metrics.loc[metrics["mode"].eq(MODES[0])]
    candidates = dev["model_id"].tolist()
    palette = ["#317ba4" if key.endswith("-none") else "#cf7139" for key in candidates]
    idx = np.arange(len(candidates))
    fig, ax = plt.subplots(figsize=(12, 5), layout="constrained")
    ax.bar(idx, dev["cv_ap_mean"], yerr=dev["cv_ap_std"], color=palette, capsize=3)
    ax.set(xticks=idx, xticklabels=candidates, ylabel="Mean CV AP", title="Bốn fold Expanding Window · thanh sai số là Std AP")
    ax.tick_params(axis="x", labelrotation=42)
    fig.savefig(output / "01_cv_ap.png", dpi=150)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(11, 5), layout="constrained")
    x = np.arange(len(before_after))
    ax.bar(x - .18, before_after["ap_before"], .36, label="Before")
    ax.bar(x + .18, before_after["ap_after"], .36, label="After")
    ax.axhline(BASELINE_AP, color="#4d575b", linestyle="--", label="Baseline")
    ax.set(xticks=x, xticklabels=before_after["model_id"], ylabel="AP", title="Before và After Tuning · class weight None · Effective Validation")
    ax.legend()
    fig.savefig(output / "02_before_after.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    abbreviations = {"logistic": "LR", "decision_tree": "DT", "random_forest": "RF", "lightgbm": "LGBM"}
    for ax, field, title in zip(axes, ("mean_cv_ap", "ap"), ("Δ Mean CV AP · cùng hyperparameters", "Holdout AP · ứng viên tốt nhất mỗi chế độ"), strict=True):
        if field == "mean_cv_ap":
            grouped = cv.groupby(["algorithm", "feature_set"])["delta_mean_cv_ap_balanced_minus_none"]
            ax.boxplot([g.to_numpy() for _, g in grouped],
                       tick_labels=[f"{abbreviations[a]}-{b}" for (a, b), _ in grouped])
            ax.axhline(0, color="#777", linewidth=1)
        else:
            for mode in ("none", "balanced"):
                values = dev.loc[dev["weight_mode"].eq(mode)]
                ax.plot(values["model_id"].str.rsplit("-", n=1).str[0], values["ap"], marker="o", label=mode)
            ax.tick_params(axis="x", labelrotation=35)
            ax.legend()
        ax.set_title(title)
    fig.savefig(output / "03_class_weight.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    for ax, (mode, rows) in zip(axes[0], dev.groupby("weight_mode"), strict=False):
        for name, values in rows.groupby("feature_set"):
            ax.plot(values["algorithm"].map(abbreviations), values["ap"], marker="o", label=f"Set {name}")
        ax.set(title=f"AP theo A/B · {mode}", ylabel="AP")
        ax.tick_params(axis="x", labelrotation=24)
        ax.legend()
    values = metrics.loc[metrics["mode"].eq(MODES[1])]
    for field in ("precision", "recall", "f1"):
        axes[1, 0].plot(values["model_id"], values[field], marker=".", label=field)
    axes[1, 0].set_title("Ngưỡng tối đa F1 · Effective Validation")
    axes[1, 0].tick_params(axis="x", labelrotation=65, labelsize=7)
    axes[1, 0].legend(fontsize=8)
    for name in dev.sort_values("ap", ascending=False).groupby(["feature_set", "weight_mode"], sort=False).head(1)["model_id"]:
        pr = curves.loc[curves["model_id"].eq(name)]
        axes[1, 1].plot(pr["recall"], pr["precision"], label=name)
    axes[1, 1].axhline(BASELINE_AP, linestyle="--", color="#777", label="Baseline (AP)")
    axes[1, 1].set(title="Precision–Recall · đại diện A/B × weight", xlabel="Recall", ylabel="Precision")
    axes[1, 1].legend(fontsize=8)
    fig.savefig(output / "04_holdout_metrics.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    titles = {"fit_total": "Fit preprocessing và model",
              "inference_preprocess_and_predict_proba": "Inference cả batch 12.541 đơn"}
    for ax, (operation, title) in zip(axes, titles.items(), strict=True):
        rows = runtime.loc[runtime["operation"].eq(operation)]
        ax.bar(rows["model_id"], rows["seconds"])
        ax.set(title=title, ylabel="Giây · thang log", yscale="log")
        ax.tick_params(axis="x", labelrotation=55, labelsize=7)
    fig.savefig(output / "05_runtime.png", dpi=150)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parents[2]
    out = root / OUTPUT
    plan = read_json(out / "trial_schedule.json")
    chosen = read_json(out / "shortlist.json")
    trials, folds = _trial_rows(root, plan, chosen)
    metrics, runtime, manifest, curves, status = _models(root, chosen)
    comparisons = _comparisons(root, trials, metrics, runtime)
    best = [{"candidate_id": key, "mean_cv_ap": cv["mean_cv_ap"], "std_cv_ap": cv["std_cv_ap"],
             **dict(cv["trial"], parameters=json.dumps(cv["trial"]["parameters"], sort_keys=True))}
            for key, cv in chosen["selected"].items()]
    tables = out / "tables"
    tables.mkdir(exist_ok=True)
    for name, data in {"trial_schedule": trials[[*plan["trials"][0]]].assign(initial_status="PENDING"),
                       "trial_results": trials,
                       "fold_results": folds, "best_hyperparameters": best, "after_tuning_metrics": metrics,
                       "threshold_comparison": metrics[["model_id", "mode", "threshold", "precision_defined",
                                                         "precision", "recall", "f1", "accuracy"]],
                       "confusion_matrix": metrics[["model_id", "mode", "threshold", "tn", "fp", "fn", "tp"]],
                       "runtime_resource": runtime, "holdout_status": status, "artifact_manifest": manifest,
                       "failed_timeout_trials": trials.loc[trials["status"].ne("COMPLETED")],
                       "pr_curves": curves, **comparisons}.items():
        write_table(tables / f"{name}.csv", data)
    write_json(out / "runtime_environment.json", {
        "cpu": _cpu_name(), "system": platform.platform(), "python": platform.python_version(),
        "trial_timeout_seconds": 300, "ram_limit_gib": 8, "worker_threads_max": 2,
        "parallel_trials": 1, "timing": "time.perf_counter",
        "rss_scope": "Sampled Python worker peak working set plus peaks of observed concurrent descendants",
        "inference": {"batch_size": 12541, "repetitions": 31, "warmups": 3, "aggregation": "median"},
    })
    _figures(out / "figures", metrics, comparisons["class_weight_paired_cv"], comparisons["before_after_comparison"],
             curves, runtime)


if __name__ == "__main__":
    main()
