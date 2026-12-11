"""EA-01–EA-06 using saved EXP-10 predictions and guarded development inputs."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import CANDIDATES, CONFIRMED, ORDER_ID, PURCHASE, TARGET, temporal_features
from src.training.default_models import artifact, read_json, write_json, write_table
from .error_analysis import (
    MONTH, distributions, illustrative_cases, overlap_errors, relationships, score_separation, subgroup_scores, train_groups,
)
from .final_test_evaluation import MANIFEST, OUTPUT, POLICY
from .selection_review import csv_frame
from .sensitivity_analysis import MODELS, business_cost, hyperparameter_neighbors, maturity_and_chronology, threshold_scenarios
from .test_guard import sealed_development_analysis

ERRORS = Path("results/error_analysis")
SENSITIVITY = Path("results/sensitivity")
APPROVAL = Path("docs/task_reports/task_11/approval.json")


def protected(root):
    approval = read_json(root / APPROVAL)
    source = OUTPUT / "result_manifest.json"
    result = read_json(root / source)
    if (approval.get("closure") != "CLOSED_LOCAL" or approval.get("status") != "APPROVED"
            or file_digest(root / source) != approval["result_manifest_sha256"]
            or file_digest(root / MANIFEST) != approval["selection_manifest_sha256"]
            or file_digest(root / POLICY) != result["test_policy_sha256"]
            or read_json(root / POLICY)["status"] != "EVALUATED_LOCKED"
            or result["status"] != "EVALUATED_LOCKED" or len(result["artifacts"]) != 28):
        raise ValueError("Expected approved EXP-10 and unchanged sealed Test")
    hashes = {p.as_posix(): file_digest(root / p) for p in (APPROVAL, source, MANIFEST, POLICY)}
    for ref in result["artifacts"]:
        expected = ref["sha256"]
        if file_digest(root / ref["file"]) != expected:
            raise ValueError(f"Archived EXP-10 artifact differs: {ref['file']}")
        hashes[ref["file"]] = expected
    return hashes


def _attach_scores(frame, saved, model, threshold, *, include_labels):
    if saved[ORDER_ID].duplicated().any() or frame[ORDER_ID].duplicated().any() or set(saved[ORDER_ID]) != set(frame[ORDER_ID]):
        raise ValueError(f"{model}: scored membership differs")
    aligned = saved.set_index(ORDER_ID).loc[frame[ORDER_ID]].reset_index()
    if include_labels and not np.array_equal(aligned[TARGET], frame[TARGET]):
        raise ValueError(f"{model}: saved labels differ from the development membership")
    score = aligned["positive_probability"].to_numpy()
    label_column = "predicted_official"
    if include_labels:
        label_column = "predicted_at_0_5" if threshold == .5 else "predicted_at_max_f1"
    label = aligned[label_column].to_numpy()
    if (not np.isfinite(score).all() or ((score < 0) | (score > 1)).any()
            or not np.array_equal(label, score >= threshold)):
        raise ValueError(f"{model}: saved score or official threshold differs")
    frame[f"score_{model}"] = score
    frame[f"pred_{model}"] = label


def _dev_scores(root, selection, validation):
    for key in MODELS:
        row = selection["configurations"][key]
        path = (Path("results/baseline/predictions/effective_validation_predictions.csv") if key == "BASELINE" else
                Path(row["source_manifest"]).parent / "validation_predictions.csv")
        saved = csv_frame(root / path)
        _attach_scores(validation, saved, key, row["official_threshold"], include_labels=True)


def _time(frame):
    frame[MONTH] = pd.to_datetime(frame[PURCHASE]).dt.to_period("M").astype(str)


def saved_test(root, selection):
    base = root / OUTPUT / "predictions"
    test = csv_frame(base / "test_cohort.csv")
    if set(test.columns) != {ORDER_ID, PURCHASE, TARGET} or len(test) != 14471 or test[TARGET].sum() != 620:
        raise ValueError("Saved EXP-10 cohort differs from the sealed evidence")
    test[list(CONFIRMED)] = temporal_features(test[PURCHASE])[list(CONFIRMED)]
    _time(test)
    for key in MODELS:
        _attach_scores(test, csv_frame(base / f"{key}.csv"), key,
                       selection["configurations"][key]["official_threshold"], include_labels=False)
    return test


def _plot(root, error, sensitivity):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    e = root / ERRORS / "figures"
    s = root / SENSITIVITY / "figures"
    e.mkdir(exist_ok=True)
    s.mkdir(exist_ok=True)
    colors = {"LR-B": "#b85432", "LR-A": "#256b94", "BASELINE": "#596678"}
    groups = error["test_subgroup_metrics"]
    dates = groups.loc[groups["dimension"].eq(MONTH)]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2), layout="constrained")
    for ax, field, label in zip(axes, ("ap", "false_negative_rate", "false_positive_rate"),
                                ("Average Precision", "FN / đơn trễ", "FP / đơn không trễ"), strict=True):
        for model, rows in dates.groupby("model_id"):
            ax.plot(rows["bin"], rows[field], "o-", label=model, color=colors[model])
        ax.set_title(label)
    axes[0].legend()
    fig.suptitle("Hiệu suất theo tháng · EXP-10 đã lưu · ngưỡng chính thức")
    fig.savefig(e / "01_monthly_error.png", dpi=150)
    plt.close(fig)

    drift = error["feature_drift"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), layout="constrained")
    for ax, compared in zip(axes, ("validation", "test"), strict=True):
        rows = drift.loc[drift["reference"].eq("train") & drift["compared"].eq(compared) & drift["status"].eq("OBSERVED")]
        ax.barh(rows["feature"], rows["psi"], color="#256b94")
        ax.set(title=f"Train → {compared} · {len(rows)} biến có dữ liệu", xlabel="PSI · cùng bin Train")
    fig.savefig(e / "02_train_binned_drift.png", dpi=150)
    plt.close(fig)

    scores = error["score_separation"]
    fig, ax = plt.subplots(figsize=(7.8, 4.6), layout="constrained")
    for model, rows in scores.groupby("model_id"):
        ax.plot(rows["stage"], rows["late_minus_on_time_mean"], "o-", color=colors[model], label=model)
    ax.axhline(0, color="#596678", linestyle="--", linewidth=1)
    ax.set(title="Chênh lệch xác suất trung bình theo nhãn thật", ylabel="Trễ − đúng hạn")
    ax.legend()
    fig.savefig(e / "03_score_separation.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), layout="constrained")
    for ax, model in zip(axes, ("LR-A", "LR-B"), strict=True):
        rows = sensitivity["threshold_development"].loc[sensitivity["threshold_development"]["model_id"].eq(model)].sort_values("threshold")
        for field in ("precision", "recall", "f1"):
            ax.plot(rows["threshold"], rows[field], "o-", label=field)
        ax.set(xlabel="Threshold giả định", title=model)
    axes[0].legend()
    fig.suptitle("Độ nhạy ngưỡng · Effective Validation · điểm số đã lưu")
    fig.savefig(s / "01_threshold_development.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for model, rows in sensitivity["business_cost"].groupby("model_id"):
        ax.plot(rows["cost_fn"], rows["cost_per_1000"], "o-", label=model, color=colors[model])
    ax.set(title="Chi phí giả định tại ngưỡng đã khóa", xlabel="Chi phí FN / chi phí FP",
           ylabel="Đơn vị giả định trên 1.000 đơn")
    ax.legend()
    fig.savefig(s / "02_business_cost.png", dpi=150)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parents[2]
    before = protected(root)
    selection = read_json(root / MANIFEST)
    if selection["main_model_id"] != "LR-B" or selection["control_model_id"] != "LR-A":
        raise ValueError("Unexpected locked model roles")
    development, split = sealed_development_analysis(root)
    if [len(development[k]) for k in ("train", "validation")] != [64429, 12541]:
        raise ValueError("Effective development membership differs")
    validation = development["validation"]
    _dev_scores(root, selection, validation)
    _time(validation)
    test = saved_test(root, selection)
    stages = {**development, "test": test}
    groups = train_groups(development["train"])
    profiles, drift, counts = distributions(stages, groups)
    rates, directions = relationships(stages, groups)
    test_groups = subgroup_scores(test, groups, "test")
    official = csv_frame(root / OUTPUT / "tables/test_metrics.csv")
    official = official.loc[official["threshold_role"].eq("official")].set_index("model_id")
    for row in test_groups:
        if row["dimension"] == "all" and any(row[k] != official.loc[row["model_id"], k] for k in ("tn", "fp", "fn", "tp")):
            raise ValueError("Error analysis confusion counts differ from locked EXP-10")
    by_hyperparameter, ranges = hyperparameter_neighbors(csv_frame(root / "results/tuning/tables/trial_results.csv"))
    maturity, chronology = maturity_and_chronology(development, selection, split)
    errors = {"official_error_counts": [r for r in test_groups if r["dimension"] == "all"],
              "error_overlap": overlap_errors(test), "illustrative_errors": illustrative_cases(test),
              "test_subgroup_metrics": test_groups, "development_subgroup_metrics": subgroup_scores(validation, groups, "validation"),
              "train_bins": [{"feature": key, "method": kind, "cutoffs_or_levels": json.dumps(points),
                              "missing_bin": "missing"} for key, (kind, points) in groups.items()],
              "feature_profile": profiles, "feature_bin_distribution": counts, "feature_drift": drift,
              "relationship_by_bin": rates, "relationship_direction": directions,
              "score_separation": score_separation({"validation": validation, "test": test}),
              "availability_scope": [{"feature": f, "effective_train": "AVAILABLE", "effective_validation": "AVAILABLE",
                                      "test": "DERIVED_FROM_SAVED_TIMESTAMP" if f in CONFIRMED else "BLOCKED",
                                      "test_reason": "separate EXP-10 timestamp" if f in CONFIRMED else "absent from saved cohort"}
                                     for f in CANDIDATES]}
    sensitivity = {"threshold_development": threshold_scenarios(validation, selection),
                   "hyperparameter_matched_cv": by_hyperparameter, "hyperparameter_cv_range": ranges,
                   "class_weight_paired_cv": csv_frame(root / "results/tuning/tables/class_weight_paired_cv.csv"),
                   "class_weight_validation": csv_frame(root / "results/tuning/tables/class_weight_comparison.csv"),
                   "label_delay_membership": csv_frame(root / "results/experimental_design/tables/label_delay_sensitivity.csv"),
                   "development_purge": csv_frame(root / "results/experimental_design/tables/development_label_purge_summary.csv"),
                   "label_delay_fixed_scores": maturity, "development_chronology": chronology,
                   "business_cost": business_cost(official)}
    errors, sensitivity = ({key: pd.DataFrame(data) for key, data in group.items()} for group in (errors, sensitivity))
    for folder, items in ((ERRORS, errors), (SENSITIVITY, sensitivity)):
        (root / folder / "tables").mkdir(parents=True, exist_ok=True)
        for name, frame in items.items():
            write_table(root / folder / "tables" / f"{name}.csv", frame)
    _plot(root, errors, sensitivity)
    if protected(root) != before:
        raise ValueError("Protected EXP-10 evidence changed during analysis")
    refs = [p for folder in (ERRORS, SENSITIVITY) for p in (root / folder).rglob("*") if p.suffix in {".csv", ".png"}]
    write_json(root / ERRORS / "analysis_manifest.json", {
        "task": "TASK 12", "status": "BLOCKED", "test_access": "EVALUATED_LOCKED",
        "blocked": {"EA-02": list(CANDIDATES[2:]), "EA-03": list(CANDIDATES[2:]), "EA-04": list(CANDIDATES[2:])},
        "test_sources": "Saved EXP-10 predictions and cohort only",
        "selection_manifest_sha256": before[MANIFEST.as_posix()], "result_manifest_sha256": before[(OUTPUT / "result_manifest.json").as_posix()],
        "artifacts": [{**artifact(p), "file": p.relative_to(root).as_posix()} for p in sorted(refs)],
    })
    print(f"EA-01–EA-06 available phases complete, five Test features BLOCKED; {len(refs)} artifacts; Test sealed")


if __name__ == "__main__":
    main()
