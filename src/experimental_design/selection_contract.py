"""DEC-059 nine-configuration selection schema vocabulary and approval checks."""

FINAL_CONFIGURATIONS = {
    "BASELINE": ("baseline", "shared"),
    "LR-A": ("logistic", "A"), "DT-A": ("decision_tree", "A"), "RF-A": ("random_forest", "A"),
    "LGBM-A": ("lightgbm", "A"), "LR-B": ("logistic", "B"), "DT-B": ("decision_tree", "B"),
    "RF-B": ("random_forest", "B"), "LGBM-B": ("lightgbm", "B"),
}

IDENTITY_HASHES = (
    "feature_dataset_sha256", "config_sha256", "split_manifest_sha256",
    "nominal_membership_sha256", "test_membership_sha256",
)


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_scope(selection, policy, config):
    records = selection.get("configurations")
    if not isinstance(records, dict) or any(key not in FINAL_CONFIGURATIONS for key in records):
        raise PermissionError("Final evaluation contains an unknown configuration")
    approved_scope = config["test_lock"]["configuration_ids"]
    if approved_scope != list(FINAL_CONFIGURATIONS):
        raise PermissionError("Experiment configuration deviates from DEC-059")
    missing = set(FINAL_CONFIGURATIONS) - records.keys()
    exception = selection.get("scope_exception")
    if missing:
        if not isinstance(exception, dict):
            raise PermissionError("Final Test requires all nine configurations or an approved failure exception")
        failures = exception.get("failed_configurations")
        if (not isinstance(failures, dict) or set(failures) != missing
                or any(not _nonempty(reason) for reason in failures.values())
                or not _nonempty(exception.get("approval"))
                or exception["approval"] != policy.get("scope_exception_approval")):
            raise PermissionError("Incomplete or unapproved Final Test failure exception")
    elif exception is not None or policy.get("scope_exception_approval") is not None:
        raise PermissionError("Unexpected exception for the complete Final Test scope")
    if "BASELINE" not in records:
        raise PermissionError("Final Test must include the shared baseline")
    main, control = selection.get("main_model_id"), selection.get("control_model_id")
    if (main not in records or FINAL_CONFIGURATIONS[main][1] != "B"
            or control not in records or FINAL_CONFIGURATIONS[control][1] != "A"):
        raise PermissionError("Final release requires a locked main model in Set B and a locked control in Set A")
    for name, record in records.items():
        algorithm, set_name = FINAL_CONFIGURATIONS[name]
        declared_set = record.get("feature_set")
        features = [] if set_name == "shared" else config["feature_sets"][set_name]
        if ((record.get("algorithm"), declared_set) != (algorithm, set_name)
                or record.get("features") != features or record.get("status") != "LOCKED"
                or type(record.get("seed")) is not int or record["seed"] != config["seed"]
                or not isinstance(record.get("hyperparameters"), dict) or not record["hyperparameters"]
                or "class_weight" not in record or record["class_weight"] not in (None, "balanced")):
            raise PermissionError(f"Invalid locked configuration: {name}")
        if set_name == "shared" and (record["class_weight"] is not None
                                     or record["hyperparameters"] != config["models"]["baseline"]):
            raise PermissionError("The shared baseline must use the locked unweighted prior policy")
        if set_name == "B" and record.get("interpretation") != "conditional_snapshot_research":
            raise PermissionError("Set B requires its approved conditional snapshot interpretation")
    return records


def selection_contract():
    """Publish the approved schema vocabulary only, with no placeholder model artifacts."""
    return {
        "version": "task06-final-selection-1",
        "status_required": "LOCKED",
        "authorizations": ["task10_approval", "approval (student's TASK 11 Test release)"],
        "configurations": {key: {"algorithm": algorithm, "feature_set": set_name}
                           for key, (algorithm, set_name) in FINAL_CONFIGURATIONS.items()},
        "required_shared_hashes": list(IDENTITY_HASHES),
        "required_selection_keys": ["main_model_id (Set B)", "control_model_id (Set A)", "configurations"],
        "required_configuration_keys": ["status", "algorithm", "feature_set", "features", "hyperparameters",
                                        "class_weight", "seed", "interpretation (required for B)", "artifacts"],
        "artifact_record": {"model": "file + sha256", "preprocessing": "file + sha256 or baseline not_applicable",
                            "threshold": "file + sha256; JSON binds model/preprocessing hashes and selected partition"},
        "scope_exception": "Only recorded failed configurations, with separately approved exception and reasons",
        "access": "One final_evaluation session, no reselection, retuning, calibration or refitting",
    }

