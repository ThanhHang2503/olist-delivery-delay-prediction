"""Audit approved candidates and simulate proposed rules without releasing Test."""

from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.training.default_models import MODES, read_json, write_json, write_table
from src.training.tuning_plan import MODELS, approved_inputs
from .model_selection import EXPLAINABILITY
from .selection_contract import FINAL_CONFIGURATIONS
from .test_guard import final_test_partition

BASELINE_AP = .042819551869866836
RESULTS = Path("results/model_selection")
BEFORE = Path("models/before_tuning")
REPORT_FIELDS = ("ap", "precision", "recall", "f1", "accuracy", "roc_auc", "pr_auc_trapezoidal",
                 "brier", "tn", "fp", "fn", "tp", "precision_defined")


def csv_frame(path):
    return pd.read_csv(path, keep_default_na=False, float_precision="round_trip")


def verify_files(root, publication, count):
    entries = csv_frame(root / publication).to_dict("records")
    if len(entries) != count or len({r["file"] for r in entries}) != count:
        raise ValueError(f"Incomplete artifact inventory {publication}")
    return {r["file"]: {**r, "verified": artifact_matches(root, r)} for r in entries}


def artifact_matches(root, ref):
    path = (root / ref["file"]).resolve()
    return (path.is_relative_to(root.resolve()) and path.is_file() and path.stat().st_size == int(ref["bytes"])
            and file_digest(path) == ref["sha256"])


def _check_source(root, path, expected, published):
    ref = published.get((path / "manifest.json").relative_to(root).as_posix())
    if not ref or not ref["verified"]:
        raise ValueError("Source manifest hash is missing or differs")
    manifest = read_json(path / "manifest.json")
    if any(manifest.get(key) != value for key, value in expected.items()):
        raise ValueError("Source metadata disagrees with approved candidate or development identity")
    artifacts = {}
    for role, item in manifest["artifacts"].items():
        file = (path / item["file"]).relative_to(root).as_posix()
        indexed = published.get(file)
        if (not indexed or not indexed["verified"] or indexed["role"] != role
                or indexed["sha256"] != item["sha256"] or indexed["bytes"] != item["bytes"]):
            raise ValueError(f"Source artifact hash differs for {role}")
        artifacts[role] = {**item, "file": file}
    if set(artifacts) != {"model", "preprocessing", "threshold", "predictions", "metrics", "pr_curve", "roc_curve"}:
        raise ValueError("Incomplete model, preprocessing, threshold or validation evidence")
    return manifest, artifacts


def _scores(path):
    rows = csv_frame(path).to_dict("records")
    if (len(rows) != 2 or tuple(r.get("mode") for r in rows) != MODES
            or any((r["samples"], r["partition"]) != (12541, "effective_validation") for r in rows)
            or rows[0]["threshold"] != .5 or rows[0]["ap"] != rows[1]["ap"]):
        raise ValueError("The two development operating points do not share the approved evidence")
    for row in rows:
        if (any(not 0 <= row[k] <= 1 for k in (*REPORT_FIELDS[:8], "threshold"))
                or row["tn"] + row["fp"] != 12004 or row["tp"] + row["fn"] != 537):
            raise ValueError("Invalid Effective Validation metrics or confusion counts")
    return {mode: {k: r[k] for k in ("threshold", *REPORT_FIELDS)} for mode, r in zip(MODES, rows, strict=True)}, rows


def _runtime(path, baseline=False):
    rows = csv_frame(path).set_index("operation")["seconds"]
    fit = float(rows["fit" if baseline else "fit_total"])
    inference = float(rows["predict_proba" if baseline else "inference_preprocess_and_predict_proba"])
    if not 0 < fit < float("inf") or not 0 < inference < float("inf"):
        raise ValueError("Invalid benchmark")
    return fit, inference


def read_candidate(root, path, model, weight, stage, config, identity, selected, published):
    algorithm, set_name = FINAL_CONFIGURATIONS[model]
    name = f"{model}-before" if stage == "BEFORE_TUNING" else path.name
    package = {"candidate_id": name, "model_id": model, "algorithm": algorithm, "feature_set": set_name, "stage": stage,
               "class_weight": weight, "eligibility": "INELIGIBLE", "reason": "", "source_manifest": ""}
    expected = {**identity, "model_id": path.name, "algorithm": algorithm, "feature_set": set_name,
                "status": stage, "seed": config["seed"], "class_weight": weight, "features": config["feature_sets"][set_name],
                "interpretation": config["model_input"][f"set_{set_name}"],
                "preprocessing_contract": config["preprocessing"][algorithm], "class_order": [0, 1],
                "fit_rows": 64429, "fit_count": 1, "validation_rows": 12541, "fit_partition": "effective_train",
                "validation_partition": "effective_validation"}
    try:
        manifest, refs = _check_source(root, path, expected, published)
        source = (path / "manifest.json").relative_to(root).as_posix()
        parameters = manifest["hyperparameters"]
        expected_parameters = config["models"][algorithm] | (selected["trial"]["parameters"] if selected else {})
        for key, value in (expected_parameters | {"class_weight": weight, "random_state": config["seed"]}).items():
            if parameters.get(key) != value:
                raise ValueError(f"Approved parameter mismatch: {key}")
        if algorithm == "random_forest" and parameters["criterion"] != "gini":
            raise ValueError("Random Forest criterion differs from DEC-052")
        if manifest.get("cv_selection") != selected:
            raise ValueError("CV shortlist provenance differs")
        scores, rows = _scores(root / refs["metrics"]["file"])
        cv_pair = (selected["mean_cv_ap"], selected["std_cv_ap"]) if selected else ("N/A", "N/A")
        if (any((r["cv_ap_mean"], r["cv_ap_std"]) != cv_pair for r in rows)
                or (selected and not all(0 <= v <= 1 for v in cv_pair))):
            raise ValueError("CV AP summary differs")
        thresholds = read_json(root / refs["threshold"]["file"])
        expected_threshold = {"model_id": path.name, "status": stage, "comparison_operator": ">=",
                              "default_threshold": .5, "threshold": scores[MODES[1]]["threshold"],
                              "selection_partition": "effective_validation", "model_sha256": refs["model"]["sha256"],
                              "preprocessing_sha256": refs["preprocessing"]["sha256"],
                              "config_sha256": identity["config_sha256"],
                              "effective_validation_membership_sha256": identity["effective_validation_membership_sha256"]}
        if any(thresholds.get(key) != value for key, value in expected_threshold.items()):
            raise ValueError("Threshold is not bound to model, preprocessing and holdout")
        fit, latency = _runtime(path / "runtime.csv")
        model_bytes, prep_bytes = refs["model"]["bytes"], refs["preprocessing"]["bytes"]
        package.update(eligibility="VERIFIED_DEVELOPMENT",
                       reason="CV_STD_NOT_MEASURED" if not selected else "",
                       ap=scores[MODES[0]]["ap"], scores=scores, cv_ap_mean=cv_pair[0] if selected else None,
                       cv_ap_std=cv_pair[1] if selected else None, hyperparameters=parameters,
                       preprocessing_contract=manifest["preprocessing_contract"], artifacts=refs,
                       source_manifest=source, source_manifest_sha256=published[source]["sha256"],
                       threshold_hash=refs["threshold"]["sha256"], model_hash=refs["model"]["sha256"],
                       preprocessing_hash=refs["preprocessing"]["sha256"], model_size_bytes=model_bytes,
                       pipeline_size_bytes=model_bytes+prep_bytes, training_time=fit, inference_time=latency,
                       seed=manifest["seed"], features=manifest["features"], interpretation=manifest["interpretation"],
                       python=manifest["python"], library_versions=manifest["library_versions"],
                       trial_id=selected["trial"]["trial_id"] if selected else name)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        package["reason"] = str(exc)
    return package


def baseline_row(root, identity):
    folder = root / "models/baseline"
    ref = read_json(folder / "artifact_manifest.json")
    for key in ("feature_dataset_sha256", "effective_train_membership_sha256",
                "effective_validation_membership_sha256", "split_manifest_sha256", "config_sha256"):
        if ref[key] != identity[key]:
            raise ValueError("Baseline identity mismatch")
    meta = read_json(folder / "model_metadata.json")
    inventory = verify_files(root, "results/baseline/tables/baseline_manifest.csv", 14)
    if ref["status"] != "APPROVED" or not all(r["verified"] and r["status"] == "APPROVED" for r in inventory.values()):
        raise ValueError("Baseline inventory is not verified and approved")
    sources = {}
    for role in ("model", "threshold", "metadata"):
        item = ref["artifacts"][role]
        indexed = inventory[(folder / item["file"]).relative_to(root).as_posix()]
        if indexed["sha256"] != item["sha256"]:
            raise ValueError("Baseline artifact hash differs")
        sources[role] = {**item, "file": indexed["file"]}
    sources["preprocessing"] = ref["artifacts"]["preprocessing"]
    table = root / "results/baseline/tables"
    scores, _ = _scores(table / "baseline_metrics.csv")
    thresholds = read_json(root / sources["threshold"]["file"])
    if (scores[MODES[0]]["ap"] != BASELINE_AP or thresholds["threshold"] != .5
            or thresholds["max_f1_development"]["threshold"] != scores[MODES[1]]["threshold"]
            or thresholds["model_sha256"] != sources["model"]["sha256"]
            or sources["preprocessing"] != {"status": "not_applicable"}):
        raise ValueError("Baseline threshold or reference metric mismatch")
    fit, latency = _runtime(table / "runtime_metrics.csv", baseline=True)
    return {"candidate_id": "BASELINE", "model_id": "BASELINE", "algorithm": "baseline", "feature_set": "shared",
            "stage": "BASELINE", "class_weight": None, "eligibility": "VERIFIED_BASELINE", "reason": "",
            "ap": BASELINE_AP, "scores": scores, "seed": meta["seed"], "features": [], "interpretation": "shared_prior",
            "hyperparameters": meta["hyperparameters"], "preprocessing_contract": sources["preprocessing"],
            "artifacts": sources, "model_hash": sources["model"]["sha256"], "threshold_hash": sources["threshold"]["sha256"],
            "model_size_bytes": sources["model"]["bytes"], "pipeline_size_bytes": sources["model"]["bytes"],
            "training_time": fit, "inference_time": latency, "python": meta["python"],
            "library_versions": meta["library_versions"], "source_manifest": "models/baseline/artifact_manifest.json",
            "source_manifest_sha256": file_digest(folder / "artifact_manifest.json")}


def gather(root):
    _, identity = approved_inputs(root)
    split = read_json(root / "data/splits/split_manifest.json")
    selection_identity = {**identity, **{key: split[key] for key in ("nominal_membership_sha256", "test_membership_sha256")}}
    config_file = root / "configs/experimental_protocol.json"
    config = read_json(config_file)
    try:
        final_test_partition(root / "data/splits", root / "data/processed/feature_dataset.csv", config_file,
                             root / RESULTS, purpose="final_evaluation")
    except PermissionError as exc:
        if "LOCKED" not in str(exc):
            raise
    else:
        raise RuntimeError("Unexpected Final Test access")
    task09 = root / "results/tuning"
    approval = read_json(task09 / "approval.json")
    if (approval["status"], approval["closure"]) != ("APPROVED", "CLOSED_LOCAL"):
        raise ValueError("TASK 09 approval must precede selection review")
    if any(file_digest(root / path) != digest for path, digest in approval["protected_evidence"].items()):
        raise ValueError("Approved TASK 09 numerical evidence changed")
    prior = verify_files(root, "results/default_models/tables/artifact_manifest.csv", 64)
    tuned = verify_files(root, "results/tuning/tables/artifact_manifest.csv", 128)
    shortlist = read_json(task09 / "shortlist.json")
    tuned_identity = {**identity, "schedule_sha256": file_digest(task09 / "trial_schedule.json")}
    if shortlist["identity"] != tuned_identity:
        raise ValueError("Approved tuning shortlist provenance differs")
    tuned_identity["shortlist_sha256"] = file_digest(task09 / "shortlist.json")
    rows = []
    for model in list(FINAL_CONFIGURATIONS)[1:]:
        early_identity = {k: v for k, v in identity.items()
                          if k not in {"before_tuning_approval_sha256", "cv_membership_sha256"}}
        rows.append(read_candidate(root, root / BEFORE / model, model, None, "BEFORE_TUNING",
                                   config, early_identity, None, prior))
        for mode, weight in (("none", None), ("balanced", "balanced")):
            key = f"{model}-{mode}"
            rows.append(read_candidate(root, root / MODELS / key, model, weight, "AFTER_TUNING",
                                       config, tuned_identity, shortlist["selected"][key], tuned))
    return rows, baseline_row(root, identity), selection_identity


def _delta(peak, value):
    # Decimal uses the full round-trip string and treats the exact margin inclusively.
    return Decimal(str(peak)) - Decimal(str(value))


def rank_scope(candidates, margin, mode, *, floor=None):
    eligible = [r for r in candidates if r["eligibility"] == "VERIFIED_DEVELOPMENT"
                and (floor is None or r["ap"] > floor)]
    if not eligible:
        return None, [{"candidate_id": r["candidate_id"], "selected": False, "in_near_tie": False,
                       "reason": "FAILED_MINIMUM_AP_OR_ARTIFACT"} for r in candidates], "NO_ELIGIBLE_CANDIDATE"
    peak = max(r["ap"] for r in eligible)
    tied = [r for r in eligible if _delta(peak, r["ap"]) <= Decimal(str(margin))]
    omit_std = len(tied) > 1 and any(row["cv_ap_std"] is None for row in tied)
    selectors = [
        ("f1", lambda r: -r["scores"][mode]["f1"]), ("recall", lambda r: -r["scores"][mode]["recall"]),
        ("precision", lambda r: -r["scores"][mode]["precision"]), ("brier", lambda r: r["scores"][mode]["brier"]),
        ("fit_time", lambda r: r["training_time"]), ("model_size", lambda r: r["model_size_bytes"]),
        ("explainability", lambda r: EXPLAINABILITY.index(r["algorithm"])), ("trial_id", lambda r: r["trial_id"]),
    ]
    if not omit_std and len(tied) > 1:
        selectors.insert(0, ("cv_ap_std", lambda r: r["cv_ap_std"]))
    current = tied
    decision = "only_candidate_in_near_tie"
    for label, metric in selectors:
        if len(current) == 1:
            break
        best = min(metric(r) for r in current)
        current = [r for r in current if metric(r) == best]
        decision = label
    selected, = current
    audit = []
    for row in candidates:
        reason = "SELECTED_PROVISIONALLY"
        if row not in eligible:
            reason = "FAILED_MINIMUM_AP_OR_ARTIFACT"
        elif row not in tied:
            reason = "OUTSIDE_NEAR_TIE_OF_HIGHEST_ELIGIBLE_AP"
        elif row is not selected:
            criterion = next(label for label, metric in selectors if metric(row) != metric(selected))
            reason = f"LOWER_PRIORITY_{criterion.upper()}"
        audit.append({"candidate_id": row["candidate_id"], "ap": row.get("ap"), "highest_eligible_ap": peak,
                      "delta_from_max": str(_delta(peak, row["ap"])) if "ap" in row else "",
                      "minimum_ap_exclusive": floor, "in_near_tie": row in tied,
                      "cv_std_skipped_for_group": omit_std, "selected": row is selected,
                      "decisive_criterion": decision, "reason": reason})
    return selected, audit, decision


def simulate(candidates, margin, mode):
    groups = defaultdict(list)
    for candidate in candidates:
        groups[candidate["model_id"]].append(candidate)
    winners, audits = [], []
    for key, rows in groups.items():
        winner, audit, _ = rank_scope(rows, margin, mode)
        audits.extend(dict(entry, scope=key) for entry in audit)
        if winner:
            winners.append(winner)
    set_a = [r for r in winners if r["feature_set"] == "A"]
    control, audit_a, a_criterion = rank_scope(set_a, margin, mode)
    audits.extend(dict(entry, scope="SET_A") for entry in audit_a)
    set_b = [r for r in winners if r["feature_set"] == "B"]
    b_floor = max(BASELINE_AP, control["ap"]) if control else float("inf")
    main, audit_b, b_criterion = rank_scope(set_b, margin, mode, floor=b_floor)
    audits.extend(dict(entry, scope="SET_B") for entry in audit_b)
    return {"status": "DRAFT", "margin": margin, "metric_mode": mode, "representatives": winners,
            "control": control, "main": main, "control_criterion": a_criterion, "main_criterion": b_criterion,
            "ap_leader_a": max(set_a, key=lambda r: r["ap"], default=None), "audit": audits}
