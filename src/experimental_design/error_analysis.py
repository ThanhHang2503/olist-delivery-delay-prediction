"""Post-Test descriptive analysis on authorized predictions and development data."""

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import average_precision_score, roc_auc_score

from src.feature_engineering.features import CANDIDATES, CONFIRMED, HOUR, PURCHASE, STATUS, TARGET, WEEKEND

MODELS = ("LR-B", "LR-A")
MISSING = "missing"
MONTH = "month"


def train_groups(train):
    """Observed Train levels for calendar features and fixed Train quartiles elsewhere."""
    result = {}
    for feature in CANDIDATES:
        values = train[feature].dropna()
        if feature in CONFIRMED:
            result[feature] = ("levels", sorted(values.unique().tolist()))
        else:
            result[feature] = ("quartiles", sorted(set(values.quantile([.25, .5, .75]).tolist())))
    return result


def apply_groups(values, spec):
    kind, points = spec
    if kind == "levels":
        names = {p: str(int(p)) for p in points}
        return values.map(names).where(values.isna() | values.isin(points), "outside_train_levels").fillna(MISSING)
    bounds = [-np.inf, *points, np.inf]
    labels = [f"({a:.8g}, {b:.8g}{']' if np.isfinite(b) else ')'}" for a, b in zip(bounds, bounds[1:])]
    return pd.cut(values, bounds, labels=labels).astype("object").fillna(MISSING)


def _psi(first, second):
    # Jeffreys smoothing keeps zero-count and all-missing bins finite.
    a, b = np.asarray(first, dtype=float) + .5, np.asarray(second, dtype=float) + .5
    a, b = a / a.sum(), b / b.sum()
    return float(np.sum((b - a) * np.log(b / a)))


def distributions(partitions, grouping, *, features=CANDIDATES, pairs=None):
    profiles, drift, counts = [], [], []
    paired = pairs if pairs is not None else (("train", "validation"), ("train", "test"), ("validation", "test"))
    for feature in features:
        available = {stage: data[feature] for stage, data in partitions.items() if feature in data}
        categorized = {key: apply_groups(values, grouping[feature]) for key, values in available.items()}
        all_bins = set().union(*(set(x) for x in categorized.values())) | {MISSING}
        for stage, values in available.items():
            q = values.quantile([.05, .25, .5, .75, .95])
            profiles.append({"feature": feature, "availability": STATUS[feature], "stage": stage,
                             "samples": len(values), "missing": int(values.isna().sum()), "missing_rate": values.isna().mean(),
                             **{label: quantile for label, quantile in zip(("p05", "p25", "median", "p75", "p95"), q)}})
            for name, n in categorized[stage].value_counts().reindex(sorted(all_bins), fill_value=0).items():
                counts.append({"feature": feature, "stage": stage, "bin": name, "samples": n, "share": n / len(values)})
        for reference, compared in paired:
            if reference not in available or compared not in available:
                drift.append({"feature": feature, "reference": reference, "compared": compared, "status": "BLOCKED",
                              "reason": "feature absent from saved EXP-10 cohort"})
                continue
            a, b = (categorized[key].value_counts().reindex(sorted(all_bins), fill_value=0) for key in (reference, compared))
            x, y = available[reference].dropna(), available[compared].dropna()
            drift.append({"feature": feature, "reference": reference, "compared": compared, "status": "OBSERVED",
                          "psi": _psi(a, b), "ks_statistic_nonmissing": ks_2samp(x, y).statistic if len(x) and len(y) else None,
                          "missing_rate_delta": available[compared].isna().mean() - available[reference].isna().mean()})
    return profiles, drift, counts


def relationships(partitions, grouping, *, features=CANDIDATES):
    by_bin, signals = [], []
    for feature in features:
        for stage, frame in partitions.items():
            if feature not in frame:
                signals.append({"feature": feature, "stage": stage, "status": "BLOCKED",
                                "reason": "feature absent from saved EXP-10 cohort"})
                continue
            groups = apply_groups(frame[feature], grouping[feature])
            rates = frame.groupby(groups)[TARGET].agg(["size", "sum", "mean"])
            prevalence = frame[TARGET].mean()
            for name, row in rates.iterrows():
                n, late = int(row["size"]), int(row["sum"])
                by_bin.append({"feature": feature, "stage": stage, "bin": name, "samples": n, "late": late,
                               "late_rate": row["mean"], "stage_prevalence": prevalence,
                               "late_rate_minus_stage": row["mean"] - prevalence,
                               "low_n": n < 30, "single_class": late in (0, n)})
            valid = frame[[feature, TARGET]].dropna()
            coefficient = (valid[feature].corr(valid[TARGET], method="spearman")
                           if valid[feature].nunique() > 1 and valid[TARGET].nunique() == 2 else None)
            signals.append({"feature": feature, "stage": stage, "status": "OBSERVED", "samples_nonmissing": len(valid),
                            "late_rate": prevalence, "spearman_nonmissing": coefficient,
                            "direction": ("positive" if coefficient > 0 else "negative" if coefficient < 0 else "flat")
                            if coefficient is not None else "not_available"})
    return by_bin, signals


def summarize_group(actual, score, predicted):
    y, p = np.asarray(actual, dtype=bool), np.asarray(predicted, dtype=bool)
    s = np.asarray(score)
    n, late = len(y), int(y.sum())
    if not n or len(p) != n or len(s) != n:
        raise ValueError("Empty or unmatched subgroup predictions")
    tn, fp, fn, tp = (int(count.sum()) for count in (~p & ~y, p & ~y, ~p & y, p & y))
    both = 0 < late < n
    return {"samples": n, "late": late, "late_rate": late / n, "tn": tn, "fp": fp, "fn": fn, "tp": tp,
            "false_negative_rate": fn / late if late else None, "false_positive_rate": fp / (n-late) if n-late else None,
            "error_rate": (fp+fn) / n, "precision": tp / (tp+fp) if tp+fp else 0.,
            "precision_defined": bool(tp+fp), "recall": tp / late if late else None,
            "f1": 2*tp / (2*tp+fp+fn) if 2*tp+fp+fn else 0., "accuracy": (tp+tn) / n,
            "brier": float(np.mean((s-y)**2)), "ap": average_precision_score(y, s) if both else None,
            "roc_auc": roc_auc_score(y, s) if both else None, "low_n": n < 30, "single_class": not both}


def subgroup_scores(joined, grouping, stage, *, include_time=True):
    rows = []
    scopes = {"all": pd.Series("all", index=joined.index), MONTH: joined[MONTH]} if include_time else {}
    scopes.update({feature: apply_groups(joined[feature], spec) for feature, spec in grouping.items() if feature in joined})
    for dimension, group in scopes.items():
        for label, subset in joined.groupby(group, sort=True):
            for model in MODELS:
                rows.append({"stage": stage, "dimension": dimension, "bin": label, "model_id": model,
                             **summarize_group(subset[TARGET], subset[f"score_{model}"], subset[f"pred_{model}"])})
    return rows


def illustrative_cases(test):
    """Choose extreme-margin errors by category and comparison outcome; publish no IDs."""
    cases = []
    for label, actual, predicted, ascending in (("FN", 1, 0, True), ("FP", 0, 1, False)):
        for agrees in (False, True):
            overlap = test["pred_LR-A"].eq(predicted) if agrees else test["pred_LR-A"].ne(predicted)
            chosen = test.loc[test[TARGET].eq(actual) & test["pred_LR-B"].eq(predicted) & overlap]
            if chosen.empty:
                continue
            row = chosen.sort_values(["score_LR-B", PURCHASE], ascending=[ascending, True]).iloc[0]
            cases.append({"case": f"{label}_{'both_wrong' if agrees else 'control_correct'}",
                          "error": label, "month": row[MONTH], "hour": row[HOUR], "weekend": row[WEEKEND],
                          "actual": actual, "main_probability": row["score_LR-B"],
                          "control_probability": row["score_LR-A"], "main_predicted": predicted,
                          "control_predicted": row["pred_LR-A"], "eligible_examples": len(chosen),
                          "selection_rule": "highest-margin main error within category"})
    return cases


def overlap_errors(test):
    rows = []
    a = test["pred_LR-A"].ne(test[TARGET])
    b = test["pred_LR-B"].ne(test[TARGET])
    for label, scope in (("all", test.index == test.index), ("late", test[TARGET].eq(1)), ("on_time", test[TARGET].eq(0))):
        rows.append({"label_group": label, "samples": int(scope.sum()), "both_correct": int((scope & ~a & ~b).sum()),
                     "only_main_error": int((scope & b & ~a).sum()), "only_control_error": int((scope & a & ~b).sum()),
                     "both_error": int((scope & a & b).sum())})
    return rows


def score_separation(partitions):
    rows = []
    for stage, frame in partitions.items():
        for model in MODELS:
            late = frame.loc[frame[TARGET].eq(1), f"score_{model}"]
            on_time = frame.loc[frame[TARGET].eq(0), f"score_{model}"]
            rows.append({"stage": stage, "model_id": model, "late_n": len(late), "on_time_n": len(on_time),
                         "late_mean": late.mean(), "on_time_mean": on_time.mean(),
                         "late_median": late.median(), "on_time_median": on_time.median(),
                         "late_minus_on_time_mean": late.mean()-on_time.mean(),
                         "roc_auc": roc_auc_score(frame[TARGET], frame[f"score_{model}"])})
    return rows
