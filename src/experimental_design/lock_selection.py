"""Lock the student-approved TASK 10 draft without authorizing Test access."""

import argparse
import hashlib
from pathlib import Path

from src.data_processing.run_data_preparation import file_digest
from src.training.default_models import MODES, read_json
from src.training.train_baseline import _membership_sha256
from src.training.tuning_plan import publish_immutable
from .selection_contract import FINAL_CONFIGURATIONS, IDENTITY_HASHES, validate_scope
from .selection_review import BASELINE_AP, RESULTS, _scores, artifact_matches, csv_frame
from .test_guard import _verify_artifacts

DRAFT = RESULTS / "draft_selection_proposal.json"
MANIFEST = Path("model_selection_manifest.json")
APPROVED_DRAFT_SHA256 = "d97f0419c2c92209793d3b3f86552aeadf7499502fbcef46b55ef25120582ac6"
APPROVED_CANDIDATES = {
    "BASELINE": "BASELINE",
    "LR-A": "LR-A-before", "DT-A": "DT-A-before", "RF-A": "RF-A-balanced", "LGBM-A": "LGBM-A-balanced",
    "LR-B": "LR-B-before", "DT-B": "DT-B-balanced", "RF-B": "RF-B-none", "LGBM-B": "LGBM-B-balanced",
}
APPROVED_POLICY = {
    "margin": .005, "metric_mode": MODES[1], "minimum_b_ap": "strictly_greater_than_baseline_and_chosen_a",
    "missing_cv_std": "skip_for_entire_near_tie_scope", "sensitivity_margins": [.002, .005, .010],
    "within_group_then_set": True,
}


def _require(condition, detail):
    if not condition:
        raise ValueError(detail)


def _check_draft(draft, digest):
    _require(digest == APPROVED_DRAFT_SHA256 and draft["status"] == "DRAFT"
             and draft["pending_decisions"] == ["DEC-065"] and draft["test_access"] == "LOCKED",
             "The draft differs from the reviewed DEC-065 package")
    _require(draft["proposed_main_model_id"] == "LR-B" and draft["proposed_control_model_id"] == "LR-A"
             and draft["proposed_policy"] == APPROVED_POLICY
             and draft["availability_caveat"] == "Set B conditional: 2 CONFIRMED, 3 ASSUMED, 2 UNKNOWN",
             "Approved selection roles, policy or Set B limits differ")
    records = draft["configurations"]
    _require({key: value["source_candidate_id"] for key, value in records.items()} == APPROVED_CANDIDATES,
             "Candidate IDs differ from the student's approved slate")
    _require(all(record["status"] == "DRAFT" for record in records.values()), "Unexpected draft record status")


def _identity(root, draft):
    directory = root / "data/splits"
    split_path, policy_path = (directory / n for n in ("split_manifest.json", "test_access_policy.json"))
    split, policy = read_json(split_path), read_json(policy_path)
    config_path = root / "configs/experimental_protocol.json"
    config = read_json(config_path)
    _require(split["status"] == config["status"] == "APPROVED" and policy["status"] == "LOCKED",
             "Expected approved split/config and a locked Test policy")
    _require(all(policy[key] is None for key in ("approval", "task10_approval", "scope_exception_approval",
                                                "selection_manifest_sha256"))
             and not (directory / "test_access_log.jsonl").exists(), "Unexpected Test approval or session")
    _require(all(policy[key] == split[key] for key in ("nominal_membership_sha256", "test_membership_sha256", "test_start")),
             "Locked Test metadata disagrees with split")
    paths = {"feature_dataset_sha256": root / "data/processed/feature_dataset.csv", "config_sha256": config_path,
             "split_manifest_sha256": split_path, "test_access_policy_sha256": policy_path,
             "nominal_membership_sha256": directory / "nominal_membership.csv",
             "development_effective_membership_sha256": directory / "development_effective_membership.csv",
             "cv_membership_sha256": directory / "cv_membership.csv",
             "before_tuning_approval_sha256": root / "results/default_models/approval.json"}
    for key, path in paths.items():
        _require(draft[key] == file_digest(path), f"Approved input differs: {key}")
    _require(policy["split_manifest_sha256"] == draft["split_manifest_sha256"], "Test policy split hash differs")
    for key in IDENTITY_HASHES:
        if key != "split_manifest_sha256":
            _require(draft[key] == split[key], f"Split provenance differs: {key}")
    split_names = {"nominal_membership_sha256": "nominal_membership.csv",
                   "development_effective_membership_sha256": "development_effective_membership.csv",
                   "cv_membership_sha256": "cv_membership.csv"}
    for key, name in split_names.items():
        _require(draft[key] == split["artifacts"][f"data/splits/{name}"], f"Split inventory differs: {name}")
    membership = csv_frame(paths["development_effective_membership_sha256"])
    member = membership.loc[membership["eligible"].eq(True)]
    _require(not member["order_id"].duplicated().any(), "Effective development partitions overlap")
    for name, count in (("train", 64429), ("validation", 12541)):
        ids = member.loc[member["partition"].eq(name), "order_id"].tolist()
        _require(len(ids) == count and _membership_sha256(ids) == draft[f"effective_{name}_membership_sha256"],
                 f"Effective {name} membership differs")
    _require(config["evaluation"]["threshold_objective"] == "max_f1_on_effective_validation"
             and config["evaluation"]["default_threshold"] == .5
             and config["evaluation"]["model_ap_near_tie"] == .005
             and config["evaluation"]["refit_after_selection"] is False
             and config["evaluation"]["calibration_after_selection"] is False, "Approved evaluation policy differs")
    return config, policy


def _verify_source(root, key, row, draft):
    artifacts = row["artifacts"]
    _verify_artifacts(root, key, row)
    for role in ("model", "preprocessing", "threshold"):
        if key != "BASELINE" or role != "preprocessing":
            _require(artifact_matches(root, artifacts[role]), f"{key}: {role} hash or size differs")
    source = root / row["source_manifest"]
    _require(source.resolve().is_relative_to(root) and file_digest(source) == row["source_manifest_sha256"],
             f"{key}: approved source manifest differs")
    manifest = read_json(source)
    for identity in ("feature_dataset_sha256", "config_sha256", "split_manifest_sha256",
                     "effective_train_membership_sha256", "effective_validation_membership_sha256"):
        _require(manifest[identity] == draft[identity], f"{key}: source provenance differs for {identity}")
    metadata = read_json(source.parent / manifest["artifacts"]["metadata"]["file"]) if key == "BASELINE" else manifest
    if key == "BASELINE":
        info = manifest["artifacts"]["metadata"]
        _require(file_digest(source.parent / info["file"]) == info["sha256"], "Baseline source metadata differs")
    for field in ("seed", "hyperparameters", "class_weight", "python", "library_versions"):
        _require(metadata[field] == row[field], f"{key}: source metadata differs for {field}")
    if key == "BASELINE":
        _require(manifest["status"] == "APPROVED" and row["stage"] == "BASELINE", "Baseline approval differs")
        metrics = root / "results/baseline/tables/baseline_metrics.csv"
    else:
        _require(source.parent.name == (key if row["stage"] == "BEFORE_TUNING" else row["source_candidate_id"])
                 and manifest["status"] == row["stage"] and manifest["features"] == row["features"]
                 and manifest["interpretation"] == row["interpretation"]
                 and manifest["preprocessing_contract"] == row["preprocessing_contract"],
                 f"{key}: candidate provenance or Feature Contract differs")
        if row["stage"] == "AFTER_TUNING":
            _require(manifest["shortlist_sha256"] == file_digest(root / "results/tuning/shortlist.json")
                     and manifest["schedule_sha256"] == file_digest(root / "results/tuning/trial_schedule.json"),
                     f"{key}: CV shortlist or schedule differs")
        ref = manifest["artifacts"]["metrics"]
        metrics = source.parent / ref["file"]
        _require(file_digest(metrics) == ref["sha256"], f"{key}: source evaluation hash differs")
    for role, info in artifacts.items():
        original = manifest["artifacts"][role]
        if role == "preprocessing" and key == "BASELINE":
            _require(original == info, "Baseline preprocessing must stay not_applicable")
        else:
            _require((root / info["file"]).resolve() == (source.parent / original["file"]).resolve()
                     and info["sha256"] == original["sha256"], f"{key}: source reference differs for {role}")
    metrics_by_mode, _ = _scores(metrics)
    threshold = read_json(root / artifacts["threshold"]["file"])
    primary, comparison = MODES if key == "BASELINE" else MODES[::-1]
    saved_comparison = threshold["max_f1_development"]["threshold"] if key == "BASELINE" else threshold["default_threshold"]
    _require(metrics_by_mode == row["validation_metrics"]
             and row["proposed_operating_threshold"] == threshold["threshold"] == metrics_by_mode[primary]["threshold"]
             and row["comparison_threshold"] == saved_comparison == metrics_by_mode[comparison]["threshold"]
             and threshold["effective_validation_membership_sha256"] == draft["effective_validation_membership_sha256"]
             and threshold["config_sha256"] == draft["config_sha256"], f"{key}: threshold or approved scores differ")


def build_locked_manifest(root, approval_date):
    root = root.resolve()
    # Decode and hash the same snapshot of the approved input.
    import json
    raw = (root / DRAFT).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    draft = json.loads(raw)
    _check_draft(draft, digest)
    config, policy = _identity(root, draft)
    configs = {}
    for key in FINAL_CONFIGURATIONS:
        row = draft["configurations"][key]
        _verify_source(root, key, row, draft)
        fields = {k: v for k, v in row.items() if k not in {"status", "proposed_operating_threshold"}}
        configs[key] = {**fields, "status": "LOCKED", "final_model_id": key,
                        "official_threshold": row["proposed_operating_threshold"],
                        "official_threshold_mode": MODES[0] if key == "BASELINE" else MODES[1]}
    ap = {key: row["validation_metrics"][MODES[0]]["ap"] for key, row in configs.items()}
    _require(ap["BASELINE"] == BASELINE_AP and ap["LR-B"] > max(ap["BASELINE"], ap["LR-A"]),
             "Approved main model fails the strictly higher AP rule")
    excluded = {"status", "pending_decisions", "proposed_control_model_id", "proposed_main_model_id",
                "proposed_policy", "configurations"}
    selection = {**{key: value for key, value in draft.items() if key not in excluded}, "status": "LOCKED",
                 "main_model_id": "LR-B", "control_model_id": "LR-A", "configurations": configs,
                 "selection_policy": APPROVED_POLICY, "locked_decisions": ["DEC-055", "DEC-056", "DEC-057",
                                                                         "DEC-059", "DEC-061", "DEC-065"],
                 "selection_approval": {"date": approval_date, "reference": "Student TASK 10 finalization instruction",
                                        "approved_draft": DRAFT.as_posix(), "approved_draft_sha256": digest,
                                        "timing": "after_effective_validation_before_test_release"},
                 "task10_approval": None, "approval": None}
    validate_scope(selection, policy, config)
    return selection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approval-date", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    selection = build_locked_manifest(root, args.approval_date)
    digest = publish_immutable(root / MANIFEST, selection)
    print(f"Final Selection Manifest LOCKED; Test LOCKED; sha256={digest}")


if __name__ == "__main__":
    main()
