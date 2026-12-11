"""Development-only score perturbations with observed Train donor constraints."""

import numpy as np
import pandas as pd

from src.feature_engineering.features import (
    CANDIDATES, DISTANCE, FREIGHT, HOUR, ITEM_COUNT, PURCHASE, VOLUME, WEIGHT, WEEKEND, temporal_features,
)
from .preprocessing import positive_probability

TRANSPORT = (DISTANCE, FREIGHT)
PRODUCT = (ITEM_COUNT, WEIGHT, VOLUME)
PHYSICAL = (*TRANSPORT, *PRODUCT)
SCENARIOS = {
    "distance": (DISTANCE,), "freight": (FREIGHT,), "transport": TRANSPORT,
    "basket_and_freight": (*PRODUCT, FREIGHT),
    "hour": (HOUR,), "weekday_weekend": (WEEKEND,),
}
ANCHOR_LIMIT = 400
RELATIVE_MATCH = .10
MIN_CHANGE = {DISTANCE: 25., FREIGHT: 1., ITEM_COUNT: 1.}


def _bounded(frame, bounds):
    values = frame[list(PHYSICAL)]
    return values.notna().all(axis=1) & values.ge(bounds.loc[.01]).all(axis=1) & values.le(bounds.loc[.99]).all(axis=1)


def _bins(values, cutoffs):
    return np.searchsorted(cutoffs, values, side="left")


def _calendar(row, direction, scenario, time_pairs):
    scheduled = pd.Timestamp(row[PURCHASE])
    if scenario == "hour":
        target = 9 if direction < 0 else 19
        if direction * (target - scheduled.hour) <= 0:
            return None
        scheduled = scheduled.replace(hour=target)
    else:
        target = 0 if direction < 0 else 1
        if row[WEEKEND] == target:
            return None
        day_in_week = 0 if direction < 0 else 5
        scheduled += pd.Timedelta(days=day_in_week - scheduled.weekday())
    changed = temporal_features(pd.Series([scheduled])).iloc[0]
    if tuple(changed[[HOUR, WEEKEND]]) not in time_pairs:
        return None
    return changed[[HOUR, WEEKEND]]


def _donor(context, row, scenario, direction, targets):
    focus = (ITEM_COUNT,) if scenario == "basket_and_freight" else SCENARIOS[scenario]
    eligible = np.ones(len(context), dtype=bool)
    for field in focus:
        eligible &= direction * (context[field].to_numpy() - row[field]) >= MIN_CHANGE[field]
    if scenario == "distance":
        eligible &= context[FREIGHT].eq(row[FREIGHT]).to_numpy()
    if scenario in ("freight", "basket_and_freight"):
        eligible &= (context[DISTANCE] - row[DISTANCE]).abs().le(max(5., RELATIVE_MATCH * row[DISTANCE])).to_numpy()
    offered = context.loc[eligible, list(SCENARIOS[scenario])]
    if offered.empty:
        return None
    search = targets[list(focus)]
    if scenario == "basket_and_freight":
        # Choose the smallest observed count step that meets the directional constraint.
        index = (offered[ITEM_COUNT] - row[ITEM_COUNT]).abs().idxmin()
    else:
        cost = ((offered[list(focus)] - search.loc[.25 if direction < 0 else .75]).abs()
                / (search.loc[.75] - search.loc[.25]).replace(0., 1.)).sum(axis=1)
        index = cost.idxmin()
    return offered.loc[index]


def scenarios(train, validation, pipeline, seed, reference_scores):
    """Pair Validation anchors with Train-supported input changes without using labels."""
    if train.purpose != "train" or validation.purpose != "holdout_selection":
        raise PermissionError("What-if requires Effective Train support and Effective Validation anchors")
    source = train.rows.dropna(subset=list(PHYSICAL)).reset_index(drop=True)
    bounds = source[list(PHYSICAL)].quantile([.01, .25, .5, .75, .99])
    source = source.loc[_bounded(source, bounds)]
    holdout = validation.rows
    eligible = holdout.loc[_bounded(holdout, bounds)]
    anchors = eligible.sample(n=min(ANCHOR_LIMIT, len(eligible)), random_state=seed).sort_index()
    if anchors.empty:
        raise ValueError("No supported What-if anchor")
    time_pairs = set(train.rows[[HOUR, WEEKEND]].itertuples(index=False, name=None))
    cutoffs = {field: bounds.loc[[.25, .5, .75], field] for field in (WEIGHT, VOLUME)}
    keys = [source[ITEM_COUNT], *(_bins(source[field], cutoffs[field]) for field in cutoffs)]
    donor_contexts = {key: frame for key, frame in source.groupby(keys)}
    rows, changed_rows = [], []
    attempted = {(scenario, d): 0 for scenario in SCENARIOS for d in (-1, 1)}
    for number, (index, row) in enumerate(anchors.iterrows(), 1):
        key = (row[ITEM_COUNT], *(_bins(row[field], cutoffs[field]) for field in cutoffs))
        context = donor_contexts.get(key, source.iloc[:0])
        basket = source.loc[source[ITEM_COUNT].ne(row[ITEM_COUNT])]
        for scenario, fields in SCENARIOS.items():
            for direction in (-1, 1):
                if scenario == "hour" and direction * ((9 if direction < 0 else 19) - row[HOUR]) <= 0:
                    continue
                if scenario == "weekday_weekend" and row[WEEKEND] == (direction > 0):
                    continue
                attempted[(scenario, direction)] += 1
                changed = (_calendar(row, direction, scenario, time_pairs) if scenario in ("hour", "weekday_weekend")
                           else _donor(basket if scenario == "basket_and_freight" else context,
                                       row, scenario, direction, bounds))
                if changed is None:
                    continue
                altered = row[list(CANDIDATES)].copy()
                altered.loc[list(fields)] = changed.loc[list(fields)].to_numpy()
                unchanged = [field for field in CANDIDATES if field not in fields]
                if not altered[unchanged].equals(row[unchanged]):
                    raise ValueError("What-if changed a variable outside the registered scope")
                changed_rows.append(altered)
                rows.append({"anchor": f"V{number:04d}", "scenario": scenario, "direction": direction,
                             "score_before": float(reference_scores[index]),
                             **{f"before_{field}": float(row[field]) for field in CANDIDATES},
                             **{f"after_{field}": float(altered[field]) for field in CANDIDATES}})
    details = pd.DataFrame(rows)
    x = pd.DataFrame(changed_rows).astype(float)
    if not len(x) or not _bounded(x, bounds).all() or not x[ITEM_COUNT].mod(1).eq(0).all():
        raise ValueError("What-if scenario violates the observed Train support")
    details["score_after"] = positive_probability(pipeline, x)
    details["delta_score"] = details["score_after"] - details["score_before"]
    summary = []
    changes = []
    for (scenario, direction), count in attempted.items():
        group = details.loc[details["scenario"].eq(scenario) & details["direction"].eq(direction)]
        delta = group["delta_score"]
        if group.empty:
            raise ValueError(f"No feasible cases for {scenario}, direction {direction}")
        summary.append({"scenario": scenario, "direction": direction, "anchors": len(anchors), "eligible": count,
                        "matched": len(group), "match_rate": len(group) / count,
                        "mean_delta": delta.mean(), "median_delta": delta.median(), "p10_delta": delta.quantile(.1),
                        "p90_delta": delta.quantile(.9), "share_score_increase": delta.gt(0).mean(),
                        "share_score_decrease": delta.lt(0).mean()})
        for field in SCENARIOS[scenario]:
            movement = group[f"after_{field}"] - group[f"before_{field}"]
            changes.append({"scenario": scenario, "direction": direction, "feature": field, "matched": len(group),
                            "p10_change": movement.quantile(.1), "median_change": movement.median(),
                            "p90_change": movement.quantile(.9)})
    return details, pd.DataFrame(summary), pd.DataFrame(changes), bounds
