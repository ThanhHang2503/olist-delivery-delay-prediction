"""Independently verify the locked search and reload successful holdout candidates."""

import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, pstdev

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.utils.class_weight import compute_class_weight
from threadpoolctl import threadpool_limits

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.preprocessing import columns_for, positive_probability, xy
from src.experimental_design.test_guard import final_test_partition
from src.feature_engineering.features import ORDER_ID, TARGET
from src.training.default_models import MODES, read_json
from src.training.run_tuning import registered
from src.training.tuning_plan import MODELS, OUTPUT, approved_inputs, atomic_json, group, schedule
from verify_default_models import _check_preprocessing, _components, _csv, _score_summary


def verify_search(root, selection, configuration):
    base = root / OUTPUT
    path = base / "trial_schedule.json"
    plan = read_json(path)
    assert plan["trials"] == schedule(configuration)
    assert len(plan["trials"]) == 192
    assert selection["identity"]["schedule_sha256"] == file_digest(path)
    groups, counts, fit_count = defaultdict(list), Counter(), 0
    for trial in plan["trials"]:
        record = registered(base / "trials" / trial["trial_id"], trial, selection["identity"])
        assert record is not None
        counts[record["status"]] += 1
        fit_count += record["fit_count"]
        folds = record["folds"]
        if record["status"] != "COMPLETED":
            assert "mean_cv_ap" not in record
            continue
        assert [r["fold"] for r in folds] == [1, 2, 3, 4] and record["fit_count"] == 4
        assert record["worker_seconds"] < 300 and 0 < record["peak_rss_bytes"] <= 8 * 2**30
        for official, row in zip(plan["folds"], folds, strict=True):
            assert all(row[k] == val for k, val in official.items())
            assert 0 <= row["ap"] <= 1 and row["fit_seconds"] <= row["fold_seconds"]
            if trial["weight_mode"] == "balanced":
                positive = row["train_positives"]
                train = np.repeat([0, 1], [row["train_rows"] - positive, positive])
                actual = compute_class_weight("balanced", classes=np.array([0, 1]), y=train)
                np.testing.assert_array_equal(actual, list(row["expected_balanced_train_weights"].values()))
            else:
                assert row["expected_balanced_train_weights"] is None
        values = [r["ap"] for r in folds]
        assert mean(values) == record["mean_cv_ap"] and pstdev(values) == record["std_cv_ap"]
        groups[group(trial)].append((record["mean_cv_ap"], -record["std_cv_ap"], -trial["trial_order"], trial))
    assert len(groups) <= 16 and set(groups) == selection["selected"].keys()
    for name, records in groups.items():
        ap, minus_std, _, trial = sorted(records, key=lambda r: r[:3], reverse=True)[0]
        actual = selection["selected"][name]
        assert actual == {"mean_cv_ap": ap, "std_cv_ap": -minus_std, "trial": trial}
    print(f"PASS CV provenance, paired schedule, train-only weights and shortlist; {dict(counts)}; {fit_count} fits")
    return counts


def verify_candidate(root, name, record, identity, config, development):
    path = root / MODELS / name
    manifest = read_json(path / "manifest.json")
    assert manifest["cv_selection"] == record and manifest["fit_count"] == 1
    assert manifest["fit_rows"] == 64429 and manifest["fit_partition"] == "effective_train"
    assert manifest["validation_rows"] == 12541 and manifest["validation_partition"] == "effective_validation"
    assert manifest["seed"] == 42 and manifest["class_order"] == [0, 1]
    assert all(manifest[k] == value for k, value in identity.items())
    assert manifest["shortlist_sha256"] == file_digest(root / OUTPUT / "shortlist.json")
    files = manifest["artifacts"]
    for row in files.values():
        file = path / row["file"]
        assert file_digest(file) == row["sha256"] and file.stat().st_size == row["bytes"]
    model = joblib.load(path / files["model"]["file"])
    preprocessor = joblib.load(path / files["preprocessing"]["file"])
    trial = record["trial"]
    expected = config["models"][trial["algorithm"]] | trial["parameters"]
    actual = model.get_params()
    assert actual == manifest["hyperparameters"]
    assert all(actual[key] == val for key, val in expected.items())
    assert actual["class_weight"] == (None if trial["weight_mode"] == "none" else "balanced")
    assert manifest["fit_class_counts"] == [60042, 4387]
    expected_weights = [64429 / (2 * n) for n in (60042, 4387)] if trial["weight_mode"] == "balanced" else None
    assert manifest["expected_balanced_fit_weights"] == expected_weights
    assert manifest["features"] == list(columns_for(config, trial["feature_set"]))
    train_x, _ = xy(development["train"], config, trial["feature_set"])
    holdout = development["holdout_selection"]
    x, y = xy(holdout, config, trial["feature_set"])
    _check_preprocessing(preprocessor, train_x, x, trial["algorithm"], manifest)
    data = _csv(path / files["predictions"]["file"])
    assert data[ORDER_ID].tolist() == holdout.rows[ORDER_ID].tolist()
    np.testing.assert_array_equal(data[TARGET], y)
    labels, scores = y.to_numpy(dtype=bool), data["positive_probability"].to_numpy()
    reloaded = positive_probability(Pipeline([("preprocess", preprocessor), ("model", model)]), x)
    np.testing.assert_allclose(scores, reloaded, atol=1e-14, rtol=0)
    metric, cutoff = _score_summary(labels, scores)
    threshold = read_json(path / files["threshold"]["file"])
    assert threshold["threshold"] == cutoff and threshold["default_threshold"] == .5
    assert threshold["model_sha256"] == files["model"]["sha256"]
    assert threshold["preprocessing_sha256"] == files["preprocessing"]["sha256"]
    assert threshold["effective_validation_membership_sha256"] == identity["effective_validation_membership_sha256"]
    assert threshold["status"] == "AFTER_TUNING" and threshold["comparison_operator"] == ">="
    metrics = _csv(path / "metrics.csv").to_dict("records")
    assert [r["mode"] for r in metrics] == list(MODES)
    for t, row, column in zip((.5, cutoff), metrics, ("predicted_at_0_5", "predicted_at_max_f1"), strict=True):
        assert row["threshold"] == t
        np.testing.assert_array_equal(data[column], scores >= t)
        for key, reference in (_components(labels, scores, t) | metric).items():
            assert math.isclose(row[key], reference, abs_tol=1e-14, rel_tol=0), (name, key)


def main():
    base = ROOT / OUTPUT
    config_path = ROOT / "configs/experimental_protocol.json"
    config = read_json(config_path)
    development, identity = approved_inputs(ROOT)
    selection = read_json(base / "shortlist.json")
    assert all(selection["identity"][k] == v for k, v in identity.items())
    counts = verify_search(ROOT, selection, config)
    actual = 0
    with threadpool_limits(limits=2):
        for name, record in selection["selected"].items():
            terminal = read_json(base / "holdout_runs" / name / "attempt-001/terminal.json")
            if terminal["status"] != "COMPLETED":
                continue
            assert terminal["fit_count"] == 1 and 0 < terminal["peak_rss_bytes"] <= 8 * 2**30
            verify_candidate(ROOT, name, record, selection["identity"], config, development)
            actual += 1
    paths = _csv(base / "tables/artifact_manifest.csv")
    assert len(paths) == actual * 8 and actual <= 16
    assert all(file_digest(ROOT / p) == h for p, h in zip(paths["file"], paths["sha256"], strict=True))
    try:
        final_test_partition(ROOT / "data/splits", ROOT / "data/processed/feature_dataset.csv", config_path,
                             ROOT / MODELS, purpose="final_evaluation")
    except PermissionError as exc:
        assert "LOCKED" in str(exc)
    else:
        raise AssertionError("Unexpected Test release")
    assert not (ROOT / "data/splits/test_access_log.jsonl").exists()
    atomic_json(base / "verification.json", {"status": "VERIFIED", "cv_trial_statuses": dict(counts),
                                            "loaded_holdout_candidates": actual, "public_manifest_rows": len(paths),
                                            "test_lock": "LOCKED", "cv_retrained_for_verification": False,
                                            "probability_reload_absolute_tolerance": 1e-14})
    print(f"PASS {actual} holdout candidates, reload and independent evaluation, {len(paths)} publication hashes, Test LOCKED")


if __name__ == "__main__":
    main()
