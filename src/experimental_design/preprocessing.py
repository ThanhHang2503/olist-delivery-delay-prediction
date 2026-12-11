"""Feature contract, estimator factories and deterministic search schedules."""

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import ParameterGrid
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

from src.feature_engineering.features import FORBIDDEN, TARGET
from .test_guard import SET_A, SET_B

ESTIMATORS = {"baseline": DummyClassifier, "logistic": LogisticRegression, "decision_tree": DecisionTreeClassifier,
              "random_forest": RandomForestClassifier}


def columns_for(config, feature_set):
    declared = config["feature_sets"]
    if set(declared) != {"A", "B"} or tuple(declared["A"]) != SET_A or tuple(declared["B"]) != SET_B:
        raise ValueError("DEC-044 requires the exact A/B feature allowlists")
    if feature_set not in declared:
        raise ValueError("Unknown feature set")
    cols = tuple(declared[feature_set])
    if any(c in FORBIDDEN for c in cols):
        raise ValueError("Metadata or prohibited features in model input")
    return cols


def xy(partition, config, feature_set):
    if partition.purpose == "final_evaluation" and partition.feature_set != feature_set:
        raise PermissionError("Final evaluation may use only the released feature set")
    return partition.rows[list(columns_for(config, feature_set))], partition.rows[TARGET]


def build_preprocessor(config, algorithm, feature_set, *, lightgbm_median=False):
    cols = columns_for(config, feature_set)
    if algorithm not in config["preprocessing"] or (lightgbm_median and algorithm != "lightgbm"):
        raise ValueError("Unsupported preprocessing configuration")
    policy = config["preprocessing"][algorithm]
    imputation = policy["comparison_imputation"] if lightgbm_median else policy["imputation"]
    scale = [c for c in cols if c in policy["scale"]]
    kept = [c for c in cols if c not in scale]
    transformers = []
    if scale:
        transformers.append(("numeric_scaled", Pipeline([
            ("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("scale", StandardScaler()),
        ]), scale))
    if kept:
        step = SimpleImputer(strategy="median", keep_empty_features=True) if imputation == "median" else "passthrough"
        transformers.append(("unscaled", step, kept))
    return ColumnTransformer(transformers, remainder="drop", verbose_feature_names_out=False)


def valid_parameters(algorithm, params):
    if algorithm == "logistic":
        return params.get("solver") == "liblinear" and params.get("penalty") in ("l1", "l2")
    if algorithm == "lightgbm":
        d = params["max_depth"]
        return d == -1 or params["num_leaves"] <= 2**d
    return True


def trial_schedule(config, algorithm):
    tuning = config["tuning"]
    fixed = tuning["fixed"].get(algorithm, {})
    grid = [{**fixed, **p} for p in ParameterGrid(tuning["search"][algorithm])]
    valid = [p for p in grid if valid_parameters(algorithm, p)]
    n = tuning["trials_per_set"][algorithm]
    if not 1 <= n <= len(valid):
        raise ValueError("Trial budget exceeds valid search space")
    rng = np.random.default_rng(config["seed"])
    return [valid[i] for i in rng.choice(len(valid), n, replace=False)]


def build_model(config, algorithm, feature_set, *, weight_mode="none", overrides=None, lightgbm_median=False):
    columns_for(config, feature_set)
    if algorithm not in {*ESTIMATORS, "lightgbm"} or weight_mode not in ("none", "balanced"):
        raise ValueError("Unknown algorithm or class-weight mode")
    given = overrides or {}
    if set(given) - (set(config["models"][algorithm]) | set(config["tuning"]["search"].get(algorithm, {}))):
        raise ValueError("Unregistered estimator override")
    params = {**config["models"][algorithm], **given}
    if algorithm == "baseline":
        if weight_mode != "none" or given or lightgbm_median:
            raise ValueError("Shared baseline is the unweighted fixed prior")
        return DummyClassifier(**params, random_state=config["seed"])
    if not valid_parameters(algorithm, params):
        raise ValueError("Incompatible model parameters")
    params["class_weight"] = None if weight_mode == "none" else "balanced"
    params["random_state"] = config["seed"]
    if params.get("n_jobs", 1) < 1 or params.get("n_jobs", 1) > config["tuning"]["worker_threads_max"]:
        raise ValueError("Estimator thread allocation exceeds the proposed CPU budget")
    preprocessor = build_preprocessor(config, algorithm, feature_set, lightgbm_median=lightgbm_median)
    if algorithm == "lightgbm":
        from lightgbm import LGBMClassifier
        model = LGBMClassifier(**params)
        preprocessor.set_output(transform="pandas")
    else:
        model = ESTIMATORS[algorithm](**params)
    return Pipeline([("preprocess", preprocessor), ("model", model)])


def training_xy(partition, config, feature_set):
    """Validate the guarded training input before fitting any pipeline stage."""
    if partition.purpose not in {"train", "cv_train"}:
        raise PermissionError("Fit requires Effective Train or a purged CV training fold")
    x, y = xy(partition, config, feature_set)
    if y.nunique() != 2:
        raise ValueError("Training subset must contain both classes")
    if x.isna().all().any():
        raise ValueError("Training subset has an entirely missing model input")
    return x, y


def fit_training(estimator, partition, config, feature_set):
    """The supported fit path accepts only a guarded training partition."""
    x, y = training_xy(partition, config, feature_set)
    with threadpool_limits(limits=config["tuning"]["worker_threads_max"], user_api="blas"):
        return estimator.fit(x, y)


def positive_probability(estimator, x):
    indices = np.flatnonzero(np.asarray(estimator.classes_) == 1)
    if len(indices) != 1 or len(estimator.classes_) != 2:
        raise ValueError("Expected a binary estimator with class 1")
    return estimator.predict_proba(x)[:, indices.item()]

