"""Exact log-odds explanations for the fitted binary Logistic Regression pipeline."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.utils.validation import check_is_fitted


@dataclass(frozen=True)
class LogOddsExplanation:
    intercept: float
    transformed: pd.DataFrame
    contributions: pd.DataFrame
    log_odds: pd.Series
    score: pd.Series


def explain_log_odds(pipeline, orders):
    """Return exact per-feature contributions and the class-1 score for raw feature rows.

    Pass a nonempty DataFrame with exactly the fitted input field names. Column
    order can vary. The fitted preprocessing handles missing inputs.
    """
    prep = pipeline.named_steps["preprocess"]
    model = pipeline.named_steps["model"]
    if not isinstance(model, LogisticRegression):
        raise ValueError("Expected a fitted LogisticRegression model")
    check_is_fitted(prep)
    check_is_fitted(model)
    if not np.array_equal(model.classes_, [0, 1]):
        raise ValueError("Expected binary class ordering [0, 1]")
    fields = list(prep.feature_names_in_)
    if (not isinstance(orders, pd.DataFrame) or orders.empty or not orders.columns.is_unique
            or set(orders.columns) != set(fields)):
        raise ValueError("Expected exactly the fitted feature fields in a nonempty DataFrame")
    ordered = orders[fields]
    names = prep.get_feature_names_out().tolist()
    if len(names) != len(set(names)) or set(names) != set(fields):
        raise ValueError("Expected one transformed column per raw feature")
    transformed = pd.DataFrame(prep.transform(ordered), index=orders.index, columns=names)
    weights = model.coef_[0]
    intercept = float(model.intercept_[0])
    if not np.isfinite(transformed.to_numpy()).all() or not np.isfinite(weights).all() or not np.isfinite(intercept):
        raise ValueError("Log-odds explanation requires finite transformed values and coefficients")
    contributions = transformed.mul(weights, axis="columns")
    log_odds = contributions.sum(axis=1).add(intercept).rename("log_odds")
    score = pd.Series(expit(log_odds), index=orders.index, name="score")
    if not (np.allclose(log_odds, pipeline.decision_function(ordered), rtol=0, atol=1e-12)
            and np.allclose(score, pipeline.predict_proba(ordered)[:, 1], rtol=0, atol=1e-14)):
        raise ValueError("Log-odds decomposition does not reproduce the fitted pipeline")
    return LogOddsExplanation(intercept, transformed, contributions, log_odds, score)
