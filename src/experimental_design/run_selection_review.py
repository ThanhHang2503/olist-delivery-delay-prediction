"""Publish development audits and an explicitly conditional TASK 10 draft."""

import json
from pathlib import Path

from src.data_processing.run_data_preparation import file_digest
from src.training.default_models import MODES, write_json, write_table
from .selection_review import BASELINE_AP, REPORT_FIELDS, RESULTS, gather, simulate

MARGINS = (.002, .005, .010)


def _flat(row):
    omit = {"scores", "artifacts", "library_versions", "preprocessing_contract"}
    values = {key: val for key, val in row.items() if key not in omit}
    if "ap" not in values:
        return values
    values["hyperparameters"] = json.dumps(values["hyperparameters"], sort_keys=True)
    values["features"] = "|".join(values["features"])
    values["delta_ap_vs_baseline"] = row["ap"] - BASELINE_AP
    values["cv_ap_mean"] = row.get("cv_ap_mean") if row.get("cv_ap_mean") is not None else "N/A"
    values["cv_ap_std"] = row.get("cv_ap_std") if row.get("cv_ap_std") is not None else "N/A"
    for mode, metrics in row["scores"].items():
        values.update({f"{mode}_{key}": metrics[key] for key in ("threshold", *REPORT_FIELDS)})
    return values


def _draft_record(row, selected_mode):
    threshold = row["scores"][MODES[0] if row["model_id"] == "BASELINE" else selected_mode]["threshold"]
    other_mode = MODES[1] if row["model_id"] == "BASELINE" else MODES[0]
    return {"status": "DRAFT", "source_candidate_id": row["candidate_id"], "stage": row["stage"],
            **{k: row[k] for k in ("algorithm", "feature_set", "features", "interpretation", "hyperparameters",
                                    "class_weight", "seed", "python", "library_versions", "preprocessing_contract",
                                    "source_manifest", "source_manifest_sha256")},
            "artifacts": {k: row["artifacts"][k] for k in ("model", "preprocessing", "threshold")},
            "proposed_operating_threshold": threshold,
            "comparison_threshold": row["scores"][other_mode]["threshold"], "validation_metrics": row["scores"]}


def _outputs(root, rows, baseline, identity):
    output = root / RESULTS
    tables = output / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    registry = [_flat(row) for row in [baseline, *rows]]
    write_table(tables / "candidate_registry.csv", registry)
    write_table(tables / "eligibility_audit.csv", [
        {key: r[key] for key in ("candidate_id", "model_id", "stage", "eligibility", "reason", "source_manifest")}
        for r in [baseline, *rows]])
    sensitivity, all_audit = [], []
    for margin in MARGINS:
        for mode in MODES:
            scenario = simulate(rows, margin, mode)
            sensitivity.append({
                "status": "DRAFT", "margin": margin, "metric_mode": mode,
                "representatives": "|".join(r["candidate_id"] for r in scenario["representatives"]),
                "best_a_candidate": scenario["control"]["candidate_id"] if scenario["control"] else "",
                "best_a_criterion": scenario["control_criterion"],
                "main_b_candidate": scenario["main"]["candidate_id"] if scenario["main"] else "",
                "main_b_criterion": scenario["main_criterion"],
                "ap_leader_a": scenario["ap_leader_a"]["candidate_id"] if scenario["ap_leader_a"] else "",
            })
            all_audit.extend(dict(row, status="DRAFT", margin=margin, metric_mode=mode) for row in scenario["audit"])
    write_table(tables / "near_tie_sensitivity.csv", sensitivity)
    write_table(tables / "near_tie_audit.csv", all_audit)
    central = simulate(rows, .005, MODES[1])
    central_audit = [dict(row, status="DRAFT") for row in central["audit"]]
    write_table(tables / "draft_representative_selection.csv",
                [row for row in central_audit if row["scope"] not in {"SET_A", "SET_B"}])
    for scope, file in (("SET_A", "draft_best_set_a_selection"), ("SET_B", "draft_main_model_selection")):
        write_table(tables / f"{file}.csv", [row for row in central_audit if row["scope"] == scope])
    comparison = [baseline, *central["representatives"]]
    write_table(tables / "draft_model_comparison.csv", [dict(_flat(row), status="DRAFT") for row in comparison])
    names = ("model_id", "candidate_id", "source_manifest")
    configs = {r["model_id"]: _draft_record(r, MODES[1]) for r in comparison}
    for record, source in zip(configs.values(), comparison, strict=True):
        record["selection_rationale"] = ("Shared approved prior" if source["model_id"] == "BASELINE" else
            next(entry["decisive_criterion"] for entry in central_audit
                 if entry["scope"] == source["model_id"] and entry["candidate_id"] == source["candidate_id"]))
    write_table(tables / "draft_threshold_summary.csv", [{
        **{k:r[k] for k in names}, "status": "DRAFT",
        "proposed_operating_threshold": configs[r["model_id"]]["proposed_operating_threshold"],
        "comparison_threshold": configs[r["model_id"]]["comparison_threshold"], "threshold_hash": r["threshold_hash"],
        "validation_membership_sha256": identity["effective_validation_membership_sha256"],
    } for r in comparison])
    write_table(tables / "draft_selection_artifact_manifest.csv", [
        {"model_id": key, "source_candidate_id": value["source_candidate_id"], "role": role, **artifact, "status": "DRAFT"}
        for key,value in configs.items() for role, artifact in value["artifacts"].items()])
    write_json(output / "draft_selection_proposal.json", {
        **identity, "status": "DRAFT", "test_access": "LOCKED", "pending_decisions": ["DEC-065"],
        "proposed_policy": {"missing_cv_std": "skip_for_entire_near_tie_scope", "metric_mode": MODES[1],
                            "within_group_then_set": True, "minimum_b_ap": "strictly_greater_than_baseline_and_chosen_a",
                            "margin": .005, "sensitivity_margins": MARGINS},
        "availability_caveat": "Set B conditional: 2 CONFIRMED, 3 ASSUMED, 2 UNKNOWN",
        "proposed_main_model_id": central["main"]["model_id"] if central["main"] else None,
        "proposed_control_model_id": central["control"]["model_id"] if central["control"] else None,
        "configurations": configs,
    })
    _figures(output, rows, comparison, central_audit)


def _figures(output, rows, comparison, audit):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    import numpy as np

    colors = ("#69758a", "#246a92", "#c46132")
    figures = output / "figures"
    figures.mkdir(exist_ok=True)
    labels = list(dict.fromkeys(row["model_id"] for row in rows))
    pos = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(11, 4.5), layout="constrained")
    for i, (title, bucket) in enumerate(zip(("Before", "After None", "After Balanced"),
                                            (rows[::3], rows[1::3], rows[2::3]), strict=True)):
        ax.bar(pos+(i-1)*.24, [r.get("ap", 0) for r in bucket], .24, color=colors[i], label=title)
    ax.axhline(BASELINE_AP, color="#3b495c", linestyle="--", label="Baseline")
    ax.set(xticks=pos, xticklabels=labels, title="AP Effective Validation · 24 ứng viên", ylabel="AP")
    ax.legend(loc="upper left")
    fig.savefig(figures / "01_candidate_ap.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), layout="constrained")
    names = [r["model_id"] for r in comparison]
    x = np.arange(len(names))
    axes[0,0].bar(names, [r["ap"] for r in comparison], color="#246a92")
    axes[0,0].set(ylabel="AP", title="Tám đại diện giả định và Baseline")
    for i, key in enumerate(("precision","recall","f1")):
        vals = [r["scores"][MODES[0] if r["model_id"]=="BASELINE" else MODES[1]][key] for r in comparison]
        axes[0,1].bar(x+(i-1)*.24, vals, .24, label=key.capitalize())
    axes[0,1].set(xticks=x, xticklabels=names, title="Baseline 0,5 · ML Max F1")
    axes[0,1].legend()
    for ax, key, title in ((axes[1,0],"training_time","Fit model và preprocessing"),
                           (axes[1,1],"inference_time","Predict_proba cả batch")):
        ax.bar(names,[r[key]*1000 for r in comparison], color="#c46132")
        ax.set(ylabel="ms · thang log", yscale="log", title=title)
    fig.suptitle("DRAFT · DEC-065 chờ duyệt · Effective Validation")
    fig.savefig(figures / "02_draft_comparison.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1,2,figsize=(11,4.7),layout="constrained")
    for ax, scope in zip(axes, ("SET_A","SET_B"),strict=True):
        entries = sorted([r for r in audit if r["scope"]==scope and r.get("ap") is not None], key=lambda r:r["ap"])
        colors_tie = ["#c46132" if r["selected"] else "#246a92" if r["in_near_tie"] else "#aeb9c5" for r in entries]
        ax.barh([r["candidate_id"] for r in entries],[r["ap"] for r in entries],color=colors_tie)
        if entries:
            ax.axvline(entries[-1]["highest_eligible_ap"]-.005,color="#535d6c",linestyle="--",label="Cận gần hòa")
            ax.legend()
        selected = next((r for r in entries if r["selected"]),None)
        ax.set(xlabel="AP",title=f"{scope} · {selected['decisive_criterion'] if selected else 'Thiếu ứng viên'}")
    fig.suptitle("DRAFT · 0,005 · Cam: chọn giả định · Xanh: trong nhóm gần hòa")
    fig.savefig(figures / "03_draft_near_tie.png",dpi=150)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parents[2]
    policy = root / "data/splits/test_access_policy.json"
    before = file_digest(policy)
    rows, baseline, identity = gather(root)
    assert len(rows) == 24 and len({r["candidate_id"] for r in rows}) == 24
    _outputs(root, rows, baseline, identity)
    assert file_digest(policy) == before and not (policy.parent / "test_access_log.jsonl").exists()
    print(f"Selection DRAFT; {sum(r['eligibility']=='VERIFIED_DEVELOPMENT' for r in rows)}/24 candidates verified")


if __name__ == "__main__":
    main()
