"""Verify all EXP-02 artifact links, holdout scores and independently calculated metrics."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer
from threadpoolctl import threadpool_limits

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.preprocessing import columns_for, positive_probability, xy
from src.experimental_design.test_guard import final_test_partition
from src.feature_engineering.features import ORDER_ID, TARGET
from src.training.default_models import CONFIGURATIONS, MODEL_DIR, RESULT_DIR, STATUS, baseline_reference, read_json
from src.training.train_baseline import load_development


def _csv(path):
    return pd.read_csv(path, keep_default_na=False, float_precision="round_trip")


def _components(y, scores, threshold):
    predicted = scores >= threshold
    tp = np.count_nonzero(predicted & y)
    fp = np.count_nonzero(predicted & ~y)
    tn = np.count_nonzero(~predicted & ~y)
    fn = np.count_nonzero(~predicted & y)
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "precision": tp / (tp + fp) if tp + fp else 0.,
            "recall": tp / (tp + fn), "f1": 2 * tp / (2 * tp + fn + fp),
            "accuracy": (tp + tn) / len(y), "precision_defined": bool(tp + fp)}


def _score_summary(labels, scores):
    positive = labels.sum()
    bins = pd.DataFrame({"score": scores, "positive": labels}).groupby("score").positive.agg(["sum", "count"])
    bins = bins.iloc[::-1]
    tp, called = bins["sum"].cumsum().to_numpy(), bins["count"].cumsum().to_numpy()
    precision, recall = tp / called, tp / positive
    ap = np.dot(bins["sum"] / positive, precision)
    trap = np.trapezoid(np.r_[1, precision], np.r_[0, recall])
    ranks = pd.Series(scores).rank(method="average").to_numpy()
    auc = (ranks[labels].sum() - positive * (positive + 1) / 2) / (positive * (len(labels) - positive))
    brier = np.mean((scores - labels)**2)
    f1 = 2 * tp / (positive + called)
    default = _components(labels, scores, .5)
    candidates = list(zip(f1, precision, bins.index, strict=True))
    candidates.append((default["f1"], default["precision"], .5))
    greatest = max(row[0] for row in candidates)
    tuned = max((p, t) for f, p, t in candidates if abs(f - greatest) <= 1e-12)[1]
    return {"ap": ap, "roc_auc": auc, "pr_auc_trapezoidal": trap, "brier": brier}, tuned


def _check_preprocessing(prep, train_x, holdout_x, algorithm, manifest):
    assert prep.feature_names_in_.tolist() == list(train_x.columns)
    assert prep.get_feature_names_out().tolist() == manifest["transformed_features"]
    for label, transformer, columns in prep.transformers_:
        if label == "remainder":
            continue
        train = train_x[columns].to_numpy()
        if algorithm == "lightgbm":
            assert isinstance(transformer, FunctionTransformer) and transformer.func is None
            continue
        imputer = transformer.named_steps["impute"] if label == "numeric_scaled" else transformer
        np.testing.assert_allclose(imputer.statistics_, np.nanmedian(train, axis=0))
        if label == "numeric_scaled":
            assert algorithm == "logistic" and "is_weekend_order" not in columns
            filled = np.where(np.isnan(train), imputer.statistics_, train)
            np.testing.assert_allclose(transformer.named_steps["scale"].mean_, filled.mean(axis=0))
    transformed = prep.transform(holdout_x)
    values = np.asarray(transformed)
    indices = manifest["transformed_features"]
    np.testing.assert_array_equal(values[:, indices.index("is_weekend_order")], holdout_x["is_weekend_order"])
    assert len(values) == len(holdout_x)
    if algorithm == "lightgbm":
        np.testing.assert_array_equal(np.isnan(values), holdout_x.isna().to_numpy())
    else:
        assert np.isfinite(values).all()


def main():
    config_path = ROOT / "configs/experimental_protocol.json"
    config = read_json(config_path)
    data, identity = load_development(ROOT)
    baseline, _ = baseline_reference(ROOT, identity)
    baseline_ap = baseline["ap"].iat[0]
    assert baseline_ap == .042819551869866836
    train, val = data["train"], data["holdout_selection"]
    assert train.rows.shape == (64429, 11) and val.rows.shape == (12541, 11)
    assert not set(train.rows[ORDER_ID]).intersection(val.rows[ORDER_ID])
    assert any(val.rows["seller_customer_distance_km"].isna())
    split_path = ROOT / "data/splits"
    try:
        final_test_partition(split_path, ROOT / "data/processed/feature_dataset.csv", config_path,
                             ROOT / MODEL_DIR, purpose="final_evaluation")
    except PermissionError as exc:
        assert "LOCKED" in str(exc)
    else:
        raise AssertionError("Test was opened")
    assert not (split_path / "test_access_log.jsonl").exists()
    assert {path.name for path in (ROOT / MODEL_DIR).iterdir()} == CONFIGURATIONS.keys()
    tables = ROOT / RESULT_DIR / "tables"
    public = _csv(tables / "artifact_manifest.csv")
    observed = {}
    with threadpool_limits(limits=2):
        for key, (algorithm, set_name) in CONFIGURATIONS.items():
            path = ROOT / MODEL_DIR / key
            manifest = read_json(path / "manifest.json")
            assert manifest["status"] == STATUS and manifest["algorithm"] == algorithm
            assert manifest["feature_set"] == set_name and manifest["model_id"] == key
            assert manifest["fit_count"] == 1 and manifest["fit_rows"] == 64429 and manifest["validation_rows"] == 12541
            assert manifest["class_order"] == [0, 1] and manifest["class_weight"] is None and manifest["seed"] == 42
            assert manifest["features"] == list(columns_for(config, set_name))
            assert all(manifest[k] == v for k, v in identity.items())
            files = manifest["artifacts"]
            for entry in files.values():
                file = path / entry["file"]
                assert file_digest(file) == entry["sha256"] and file.stat().st_size == entry["bytes"]
            preprocessor = joblib.load(path / files["preprocessing"]["file"])
            estimator = joblib.load(path / files["model"]["file"])
            params = estimator.get_params()
            assert params == manifest["hyperparameters"]
            assert params["class_weight"] is None and params["random_state"] == 42
            assert all(params[param] == value for param, value in config["models"][algorithm].items())
            assert algorithm != "random_forest" or params["criterion"] == "gini"
            x_train, _ = xy(train, config, set_name)
            x_val, labels = xy(val, config, set_name)
            _check_preprocessing(preprocessor, x_train, x_val, algorithm, manifest)
            preds = _csv(path / files["predictions"]["file"])
            assert not preds[ORDER_ID].duplicated().any() and preds[ORDER_ID].tolist() == val.rows[ORDER_ID].tolist()
            np.testing.assert_array_equal(preds[TARGET], labels)
            scores = preds["positive_probability"].to_numpy()
            assert (np.isfinite(scores) & (scores >= 0) & (scores <= 1)).all()
            pipeline = Pipeline([("preprocess", preprocessor), ("model", estimator)])
            np.testing.assert_allclose(positive_probability(pipeline, x_val), scores, rtol=0, atol=1e-14)
            reference, tuned = _score_summary(labels.to_numpy(dtype=bool), scores)
            observed[key] = reference["ap"]
            threshold = read_json(path / files["threshold"]["file"])
            assert threshold["default_threshold"] == .5 and threshold["threshold"] == tuned
            assert threshold["comparison_operator"] == ">=" and threshold["selection_partition"] == "effective_validation"
            assert threshold["model_sha256"] == files["model"]["sha256"]
            assert threshold["preprocessing_sha256"] == files["preprocessing"]["sha256"]
            assert all(threshold[k] == identity[k] for k in ("effective_validation_membership_sha256", "config_sha256"))
            metrics = _csv(path / "metrics.csv")
            for row, cutoff, column in zip(metrics.to_dict("records"), (.5, tuned),
                                            ("predicted_at_0_5", "predicted_at_max_f1"), strict=True):
                assert row["threshold"] == cutoff and row["cv_ap_mean"] == row["cv_ap_std"] == "N/A"
                np.testing.assert_array_equal(preds[column], scores >= cutoff)
                independent = _components(labels.to_numpy(dtype=bool), scores, cutoff) | reference
                np.testing.assert_allclose([row[k] for k in independent], list(independent.values()), rtol=0, atol=1e-14)
            timings = _csv(path / "runtime.csv").set_index("operation")
            assert timings.loc["fit_total", "repetitions"] == 1
            for op in ("inference_preprocess_and_predict_proba", "inference_model_only_predict_proba"):
                assert timings.loc[op, ["repetitions", "warmups", "batch_size"]].tolist() == [31, 3, 12541]
            print(f"PASS {key}: verified 12,541 scores, both thresholds, model and preprocessing")
    comparison = _csv(tables / "baseline_comparison.csv")
    a_ap = max(ap for key, ap in observed.items() if key.endswith("-A"))
    for row in comparison.loc[comparison["model_id"].ne("BASELINE")].to_dict("records"):
        ap = observed[row["model_id"]]
        np.testing.assert_allclose([row["ap"], row["delta_ap_vs_baseline"]], [ap, ap - baseline_ap], atol=1e-14)
        assert row["beats_baseline"] == (ap > baseline_ap)
        if row["feature_set"] == "B":
            assert str(row["dec057_descriptive_pass"]) == str(ap > max(a_ap, baseline_ap))
    assert len(public) == 64 and all(file_digest(ROOT / p) == h for p, h in zip(public["file"], public["sha256"]))
    print("PASS all eight EXP-02 configurations, artifact hashes, immutable Baseline and Test Lock")


if __name__ == "__main__":
    main()
