"""Frozen-score and archived-CV checks. Hypothetical costs never select a threshold."""

import json
from collections import defaultdict

import pandas as pd

from src.feature_engineering.features import ACTUAL, TARGET
from .error_analysis import summarize_group

MODELS = ("LR-B", "LR-A", "BASELINE")


def threshold_scenarios(validation, selection):
    rows = []
    for key in MODELS:
        row = selection["configurations"][key]
        official, reference = row["official_threshold"], row["comparison_threshold"]
        scenarios = [("locked", official), ("comparison", reference)]
        scenarios.extend((f"locked_times_{factor:.1f}", min(1., official * factor)) for factor in (.8, .9, 1.1, 1.2))
        scores = validation[f"score_{key}"]
        for name, threshold in scenarios:
            rows.append({"model_id": key, "scenario": name, "threshold": threshold, "scope": "effective_validation",
                         **summarize_group(validation[TARGET], scores, scores.ge(threshold))})
    return rows


def _value_order(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return (0, float(value))
    return (1, json.dumps(value))


def hyperparameter_neighbors(trials):
    valid = trials.loc[trials["status"].eq("COMPLETED") & trials["completed_folds"].eq(4)].copy()
    valid["mean_cv_ap"] = pd.to_numeric(valid["mean_cv_ap"], errors="raise")
    grouped = defaultdict(list)
    for row in valid.itertuples():
        parameters = json.loads(row.parameters)
        for name, value in parameters.items():
            other = json.dumps({k: v for k, v in parameters.items() if k != name}, sort_keys=True)
            grouped[(row.algorithm, row.feature_set, row.weight_mode, name, other)].append((value, row))
    paired = []
    for (algo, feature_set, weight_mode, name, other), group in sorted(grouped.items()):
        ordered = sorted(group, key=lambda item: _value_order(item[0]))
        for (left, a), (right, b) in zip(ordered, ordered[1:]):
            if left == right:
                continue
            paired.append({"algorithm": algo, "feature_set": feature_set, "weight_mode": weight_mode,
                           "parameter": name, "parameters_held_fixed": other, "from_value": json.dumps(left),
                           "to_value": json.dumps(right), "from_trial": a.trial_id, "to_trial": b.trial_id,
                           "from_mean_cv_ap": a.mean_cv_ap, "to_mean_cv_ap": b.mean_cv_ap,
                           "delta_mean_cv_ap": b.mean_cv_ap - a.mean_cv_ap})
    spread = valid.groupby(["algorithm", "feature_set", "weight_mode"]).mean_cv_ap.agg(["count", "min", "median", "max"])
    return paired, spread.reset_index()


def maturity_and_chronology(partitions, selection, split):
    validation = partitions["validation"]
    freeze = pd.Timestamp(split["test_start"])
    delivered = pd.to_datetime(validation[ACTUAL])
    score_rows, chronology_rows = [], []
    for day in (0, 1, 3, 7):
        subset = validation.loc[delivered.add(pd.Timedelta(days=day)).lt(freeze)]
        for key in MODELS:
            threshold = selection["configurations"][key]["official_threshold"]
            rows = summarize_group(subset[TARGET], subset[f"score_{key}"], subset[f"pred_{key}"])
            score_rows.append({"model_id": key, "delay_days": day, "threshold": threshold,
                               "excluded_vs_effective_validation": len(validation)-len(subset), **rows})
    for set_name, frame in partitions.items():
        for scope, subset in (("as_locked", frame),
                              ("without_intermediate_flag", frame.loc[~frame["intermediate_chronology_flag"]])):
            summary = {"stage": set_name, "scope": scope, "samples": len(subset), "late": int(subset[TARGET].sum()),
                       "late_rate": subset[TARGET].mean(), "excluded": len(frame)-len(subset)}
            if set_name == "validation":
                for key in MODELS:
                    chronology_rows.append({"model_id": key, **summary, **summarize_group(
                        subset[TARGET], subset[f"score_{key}"], subset[f"pred_{key}"])})
            else:
                chronology_rows.append({"model_id": None, **summary})
    return score_rows, chronology_rows


def business_cost(official):
    """Fixed scenario ratios, in units of one false-positive alert."""
    rates = (.5, 1., 2., 5., 10., 20.)
    rows = []
    for ratio in rates:
        for key in MODELS:
            source = official.loc[key]
            fp, fn, n = (int(source[k]) for k in ("fp", "fn", "samples"))
            total = fp + ratio * fn
            rows.append({"model_id": key, "source_candidate_id": source["candidate_id"], "threshold": source["threshold"],
                         "cost_fp": 1., "cost_fn": ratio, "samples": n, "fp": fp, "fn": fn,
                         "total_cost_units": total, "cost_per_1000": 1000 * total / n})
    return rows
