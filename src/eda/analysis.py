"""Aggregate the two exploratory label rules, timing, geography and data quality."""

from itertools import combinations

import numpy as np
import pandas as pd

from src.eda.data import FEATURES

DAYS = ("Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật")
MISSING = "Thiếu"
MIN_LABELS = 100
MIN_LABEL_COVERAGE_PCT = 90
RULES = (
    ("A_timestamp", "late_a"),
    ("B_calendar", "late_b"),
)
BIN_RULES = {
    "seller_customer_distance_km": ((100, 500, 1000), ("0–100", ">100–500", ">500–1.000", ">1.000"), False),
    "freight_value": ((10, 20, 40), (">0–10", ">10–20", ">20–40", ">40"), True),
    "order_weight_g": ((500, 2000, 10000), (">0–500", ">500–2.000", ">2.000–10.000", ">10.000"), True),
    "order_volume_cm3": ((1000, 5000, 20000), (">0–1.000", ">1.000–5.000", ">5.000–20.000", ">20.000"), True),
}
RAW = ("actual_days", "estimated_days", "calendar_gap_days")


def pct(numerator, denominator):
    return numerator.div(denominator.where(denominator.ne(0))).mul(100)


def pct_one(numerator, denominator):
    return 100 * numerator / denominator if denominator else np.nan


def grouped_rates(frame, keys):
    rate = frame.groupby(keys, dropna=False, sort=False, observed=True).agg(
        total_orders=("eligible", "size"), labeled_orders=("eligible", "sum"),
        late_a=("late_a", "sum"), late_b=("late_b", "sum"),
        flips=("flip", "sum"), chronology_orders=("chronology", "sum"),
    ).reset_index()
    for col in ("late_a", "late_b"):
        rate[col] = rate[col].astype(int)
    n, eligible = rate["total_orders"], rate["labeled_orders"]
    rate["coverage_pct"] = pct(eligible, n)
    for rule in ("a", "b"):
        rate[f"on_time_{rule}"] = eligible - rate[f"late_{rule}"]
        rate[f"late_{rule}_pct"] = pct(rate[f"late_{rule}"], eligible)
    rate["a_minus_b_pp"] = rate["late_a_pct"] - rate["late_b_pct"]
    rate["small_labeled_group"] = eligible.lt(MIN_LABELS)
    rate["low_label_coverage"] = rate["coverage_pct"].lt(MIN_LABEL_COVERAGE_PCT)
    if not (rate["late_a"].le(eligible) & rate["late_b"].le(eligible) & eligible.le(n)).all():
        raise ValueError("An EDA group violated a rate denominator")
    return rate


def scalar_n(value):
    return int(value) if pd.notna(value) else 0


def raw_groups(frame):
    purchase = frame["purchase"]
    return {
        "year": purchase.dt.strftime("%Y").fillna(MISSING),
        "year_month": frame["year_month"].fillna(MISSING),
        "month_of_year": purchase.dt.strftime("%m").fillna(MISSING),
        "weekday": frame["weekday"].map(dict(enumerate(DAYS))).fillna(MISSING),
        "week_part": frame["is_weekend_order"].map({0: "Ngày thường", 1: "Cuối tuần"}).fillna(MISSING),
        "purchase_hour": purchase.dt.strftime("%H").fillna(MISSING),
        "customer_state": frame["customer_state"].fillna(MISSING),
        "route": frame["route"].map({
            "intra_state": "Nội bang", "inter_state": "Liên bang", "mixed": "Hỗn hợp", "unknown": "Chưa rõ",
        }),
    }


def features_groups(frame, groups):
    result = {}
    for feature in FEATURES:
        values = frame[feature]
        if feature == "purchase_hour":
            result[feature] = groups["purchase_hour"]
        elif feature == "is_weekend_order":
            result[feature] = groups["week_part"]
        elif feature == "item_count":
            result[feature] = values.map({1: "1", 2: "2"}).mask(values.ge(3), "≥3").fillna(MISSING)
        else:
            edges, labels, separate_zero = BIN_RULES[feature]
            result[feature] = pd.cut(values, [-1, *edges, np.inf], labels=labels).astype(object)
            if separate_zero:
                result[feature] = result[feature].mask(values.eq(0), "0")
            result[feature] = result[feature].mask(values.lt(0), "Âm").fillna(MISSING)
    return result


def feature_levels(feature):
    if feature == "purchase_hour":
        levels = [f"{i:02}" for i in range(24)]
    elif feature == "is_weekend_order":
        levels = ["Ngày thường", "Cuối tuần"]
    elif feature == "item_count":
        levels = ["1", "2", "≥3"]
    else:
        _, labels, separate_zero = BIN_RULES[feature]
        levels = (["0"] if separate_zero else []) + list(labels)
    return levels


def group_order(name):
    return {
        "weekday": list(DAYS), "week_part": ["Ngày thường", "Cuối tuần"],
        "route": ["Nội bang", "Liên bang", "Hỗn hợp", "Chưa rõ"],
    }.get(name, [])


def add_group_order(table, group_col, levels):
    order = {key: rank for rank, key in enumerate(levels)}
    table["group_order"] = table[group_col].map(order)
    if order:
        table["group_order"] = table["group_order"].fillna(len(order))
        return table.sort_values(["group_order", group_col], kind="stable").reset_index(drop=True)
    return table.sort_values(group_col, kind="stable").reset_index(drop=True)


def time_and_geography(frame, groups, feature_groups):
    results = []
    observed = sorted(frame["year_month"].dropna().unique())
    months = pd.period_range(observed[0], observed[-1], freq="M").astype(str).tolist() if observed else []
    edge_months = {months[0], months[-1]} if months else set()
    candidate = {**groups, "distance_group": feature_groups["seller_customer_distance_km"]}
    for name, group in candidate.items():
        table = grouped_rates(frame.assign(group=group), ["group"])
        if name == "year_month":
            gap = [
                {"group": month, "total_orders": 0, "labeled_orders": 0, "late_a": 0, "late_b": 0,
                 "flips": 0, "chronology_orders": 0, "on_time_a": 0, "on_time_b": 0,
                 "small_labeled_group": True, "low_label_coverage": False}
                for month in months if month not in observed
            ]
            if gap:
                table = pd.concat([table, pd.DataFrame(gap)], ignore_index=True)
        table.insert(0, "analysis", name)
        table["boundary_month"] = table["group"].isin(edge_months) if name == "year_month" else False
        levels = feature_levels("seller_customer_distance_km") if name == "distance_group" else group_order(name)
        results.append(add_group_order(table, "group", levels))
    return pd.concat(results, ignore_index=True)


def overview(frame):
    samples = {
        "all_orders": np.ones(len(frame), dtype=bool),
        "within_cohort_chronology_flag": frame["eligible"] & frame["chronology"],
        "excluding_any_chronology_flag": ~frame["chronology"],
        "within_cohort_same_calendar_day": frame["eligible"] & frame["same_day"],
    }
    result = []
    for name, mask in samples.items():
        subset = frame.loc[mask]
        total = len(subset)
        eligible = int(subset["eligible"].sum())
        for rule, field in RULES:
            late = int(subset[field].sum())
            on_time = eligible - late
            ratio = (max(late, on_time) / min(late, on_time)) if min(late, on_time) else np.nan
            result.append({
                "scope": name, "rule": rule, "total_orders": total, "labeled_orders": eligible, "late_orders": late,
                "on_time_orders": on_time, "unlabeled_orders": total - eligible, "coverage_pct": pct_one(eligible, total),
                "late_pct": pct_one(late, eligible), "minority_pct": pct_one(min(late, on_time), eligible),
                "majority_to_minority_ratio": ratio, "flips": int(subset["flip"].sum()),
            })
    return pd.DataFrame(result)


def label_transitions(frame, groups):
    rows = []
    eligible = frame.loc[frame["eligible"]]
    for dimension, series in {
        "all": pd.Series("Toàn bộ", index=frame.index), "year": groups["year"],
        "customer_state": groups["customer_state"], "route": groups["route"],
        "chronology": frame["chronology"].map({True: "Có cờ", False: "Không cờ"}),
    }.items():
        grouped = eligible.assign(group=series).groupby("group", sort=True)
        for value, sub in grouped:
            total = int(series.eq(value).sum())
            for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
                count = int((sub["late_a"].eq(a) & sub["late_b"].eq(b)).sum())
                rows.append({
                    "dimension": dimension, "group": value, "total_orders": total, "labeled_orders": len(sub),
                    "coverage_pct": pct_one(len(sub), total), "late_a_class": a, "late_b_class": b,
                    "transition_count": count, "share_labeled_pct": pct_one(count, len(sub)),
                    "small_labeled_group": len(sub) < MIN_LABELS,
                    "low_label_coverage": pct_one(len(sub), total) < MIN_LABEL_COVERAGE_PCT,
                })
    return pd.DataFrame(rows)


def timing_histograms(frame):
    bins = {
        "actual_days": ([-np.inf, 0, 3, 7, 14, 21, 30, 45, 60, np.inf],
                        ["≤0", ">0–3", ">3–7", ">7–14", ">14–21", ">21–30", ">30–45", ">45–60", ">60"]),
        "estimated_days": ([-np.inf, 0, 3, 7, 14, 21, 30, 45, 60, np.inf],
                           ["≤0", ">0–3", ">3–7", ">7–14", ">14–21", ">21–30", ">30–45", ">45–60", ">60"]),
        "calendar_gap_days": ([-np.inf, -30, -15, -7, -3, -1, 0, 3, 7, 15, 30, np.inf],
                              ["≤−30", "−29…−15", "−14…−7", "−6…−3", "−2…−1", "0", "1…3", "4…7", "8…15", "16…30", ">30"]),
    }
    result = []
    for metric, (edges, labels) in bins.items():
        values = frame[metric]
        valid = int(values.notna().sum())
        category = pd.cut(values, edges, labels=labels)
        counts = category.value_counts(sort=False)
        if int(counts.sum()) != valid:
            raise ValueError(f"Duration bins do not exhaust observations: {metric}")
        for order, label in enumerate(labels):
            count = int(counts[label])
            result.append({
                "metric": metric, "bin_order": order, "group": label, "count": count,
                "valid_duration_count": valid, "labeled_orders": int(frame["eligible"].sum()),
                "pct_valid": pct_one(count, valid),
            })
    return pd.DataFrame(result)


def numeric_summary(series, name, scope, total):
    valid = series.dropna()
    n = len(valid)
    levels = valid.quantile([.01, .05, .25, .5, .75, .95, .99])
    entry = {
        "metric": name, "scope": scope, "total_orders": total, "valid_count": n, "missing_count": total - n,
        "missing_pct": pct_one(total - n, total), "distinct": valid.nunique(),
        "mean": valid.mean(), "std": valid.std(), "min": valid.min(), "max": valid.max(),
        "skewness": valid.skew(), "zeros": int(valid.eq(0).sum()), "negatives": int(valid.lt(0).sum()),
    }
    entry.update({f"p{round(q*100):02}": value for q, value in levels.items()})
    if name in BIN_RULES or name == "item_count":
        iqr = levels[.75] - levels[.25]
        low, high = levels[.25] - 1.5 * iqr, levels[.75] + 1.5 * iqr
        entry.update({
            "tukey_low": low, "tukey_high": high,
            "below_tukey": int(valid.lt(low).sum()), "above_tukey": int(valid.gt(high).sum()),
        })
    return entry


def distributions(frame, feature_groups):
    scopes = {
        "all_orders": np.ones(len(frame), dtype=bool),
        "B_on_time": frame["late_b"].eq(0), "B_late": frame["late_b"].eq(1),
    }
    summaries, hist = [], []
    for name in (*FEATURES, *RAW):
        for scope, mask in scopes.items():
            if name in RAW and scope == "all_orders":
                scope = "eligible_BothRules"
                mask = frame["eligible"]
            data = frame.loc[mask, name]
            summaries.append(numeric_summary(data, name, scope, len(data)))
            if name in FEATURES:
                grouped = feature_groups[name].loc[mask]
                levels = feature_levels(name) + [MISSING]
                if grouped.eq("Âm").any():
                    levels.insert(0, "Âm")
                if grouped.isna().any() or not grouped.isin(levels).all():
                    raise ValueError(f"Missing or unexpected feature bins: {name}")
                counts = grouped.value_counts()
                for order, label in enumerate(levels):
                    count = int(counts.get(label, 0))
                    hist.append({
                        "feature": name, "scope": scope, "group": label, "group_order": order, "count": count,
                        "scope_orders": len(grouped), "pct_scope": pct_one(count, len(grouped)),
                    })
    return pd.DataFrame(summaries), pd.DataFrame(hist)


def univariate(frame, feature_groups, years):
    results = []
    for feature, group in feature_groups.items():
        for scope, order_scope in (("all_periods", pd.Series("Toàn bộ", index=frame.index)), ("by_year", years)):
            table = grouped_rates(frame.assign(group=group, period=order_scope), ["period", "group"])
            table.insert(0, "scope", scope)
            table.insert(0, "feature", feature)
            results.append(add_group_order(table, "group", feature_levels(feature)))
    return pd.concat(results, ignore_index=True)


COMBINATIONS = {
    "distance_freight": ("seller_customer_distance_km", "freight_value"),
    "distance_item_count": ("seller_customer_distance_km", "item_count"),
    "weekday_hour_band": ("weekday", "hour_band"),
}
HOUR_BANDS = ("00–05", "06–11", "12–17", "18–23")


def combined(frame, source_groups):
    groups = {
        **source_groups,
        "hour_band": pd.cut(frame["purchase_hour"], [-1, 5, 11, 17, 23], labels=HOUR_BANDS).astype(object).fillna(MISSING),
    }
    tables = []
    for name, (col_1, col_2) in COMBINATIONS.items():
        first, second = groups[col_1], groups[col_2]
        table = grouped_rates(frame.assign(group_1=first, group_2=second), ["group_1", "group_2"])
        paired = int((first.ne(MISSING) & second.ne(MISSING)).sum())
        table["scope_orders"] = len(frame)
        table["scope_with_both_inputs"] = paired
        table["scope_both_inputs_pct"] = pct_one(paired, len(frame))
        table["cell_both_inputs_present"] = table["group_1"].ne(MISSING) & table["group_2"].ne(MISSING)
        table.insert(0, "dimension_2", col_2)
        table.insert(0, "dimension_1", col_1)
        table.insert(0, "analysis", name)
        tables.append(table)
    return pd.concat(tables, ignore_index=True)


def spearman_pair(frame, key_1, key_2, scope):
    pair = frame[[key_1, key_2]].dropna()
    correlation = np.nan
    if len(pair) > 1 and pair[key_1].nunique() > 1 and pair[key_2].nunique() > 1:
        ranked = pair.rank(method="average")
        correlation = ranked[key_1].corr(ranked[key_2], method="pearson")
    return {"scope": scope, "x": key_1, "y": key_2, "n_complete_pairs": len(pair), "spearman_rho": correlation}


def correlations(frame, timing):
    rows = [spearman_pair(frame, x, y, "feature_pair") for x, y in combinations(FEATURES, 2)]
    rows.extend(spearman_pair(frame, feature, label, "feature_to_temporary_label")
                for feature in FEATURES for _, label in RULES)
    months = timing.loc[timing["analysis"].eq("year_month") & timing["group"].ne(MISSING)]
    usable = months.loc[~(months["small_labeled_group"] | months["low_label_coverage"] | months["boundary_month"])]
    for name, data in (("all_months", months), ("screened_months", usable)):
        for col in ("late_a_pct", "late_b_pct"):
            rows.append(spearman_pair(data, "total_orders", col, name))
    return pd.DataFrame(rows)


def quality_profiles(frame, groups, summary):
    event = {
        "unlabeled": ~frame["eligible"],
        "missing_actual": frame["actual"].isna(),
        "missing_estimate": frame["estimate"].isna(),
        "missing_purchase": frame["purchase"].isna(),
        "chronology_flag": frame["chronology"],
        "no_items": frame["item_count"].isna(),
        "multi_item": frame["item_count"].gt(1),
        "multi_seller": frame["seller_count"].gt(1),
        "any_zero_weight_item": frame["zero_weight_item"].eq(True),
        "any_missing_weight_item": frame["missing_weight_item"].eq(True),
        "any_missing_item_dimension": frame["missing_dimensions"].eq(True),
        "any_zero_freight_item": frame["zero_freight_item"].eq(True),
        "total_freight_zero": frame["freight_value"].eq(0),
        "distance_missing": frame["seller_customer_distance_km"].isna(),
        "distance_zero": frame["seller_customer_distance_km"].eq(0),
        "raw_customer_zip_unmatched": frame["customer_raw_zip_unmatched"],
        "raw_seller_zip_unmatched": frame["seller_raw_zip_unmatched"].eq(True),
        "zip_has_screened_geo_point": frame["customer_zip_with_screened_points"]
        | frame["seller_zip_with_screened_points"].eq(True),
        "any_candidate_missing": frame[list(FEATURES)].isna().any(axis=1),
        "labeled_complete_candidate_hypothetical": frame["eligible"] & frame[list(FEATURES)].notna().all(axis=1),
    }
    for key in (*BIN_RULES, "item_count"):
        thresholds = summary.loc[summary["metric"].eq(key) & summary["scope"].eq("all_orders")].iloc[0]
        event[f"tukey_candidate:{key}"] = (
            frame[key].lt(thresholds["tukey_low"]) | frame[key].gt(thresholds["tukey_high"])
        )
    scopes = {
        "all_orders": pd.Series("Toàn bộ", index=frame.index), "by_year": groups["year"],
        "by_status": frame["order_status"].fillna(MISSING),
        "label_availability": frame["eligible"].map({True: "Có nhãn tạm", False: "Thiếu nhãn tạm"}),
    }
    output = []
    for scope, series in scopes.items():
        for group, index in series.groupby(series, sort=True).groups.items():
            subset = frame.loc[index]
            n = len(subset)
            group_labeled = int(subset["eligible"].sum())
            for name, flags in event.items():
                affected = subset.loc[flags.loc[index].fillna(False)]
                count = len(affected)
                labeled = int(affected["eligible"].sum())
                late_a, late_b = (scalar_n(affected[label].sum()) for _, label in RULES)
                output.append({
                    "scope": scope, "group": group, "event": name, "total_orders": n, "group_labeled_orders": group_labeled,
                    "group_coverage_pct": pct_one(group_labeled, n),
                    "affected_orders": count, "affected_pct_group": pct_one(count, n),
                    "affected_labeled_orders": labeled, "affected_coverage_pct": pct_one(labeled, count),
                    "affected_late_a": late_a, "affected_late_b": late_b,
                    "affected_late_a_pct": pct_one(late_a, labeled), "affected_late_b_pct": pct_one(late_b, labeled),
                    "affected_small_labeled_group": labeled < MIN_LABELS,
                    "affected_low_label_coverage": count > 0 and pct_one(labeled, count) < MIN_LABEL_COVERAGE_PCT,
                })
    return pd.DataFrame(output)


def run_analysis(orders, seller_master):
    frame = orders.assign(flip=orders["eligible"] & orders["late_a"].ne(orders["late_b"]))
    if not (frame["late_a"].notna().eq(frame["eligible"]).all() and frame["late_b"].notna().eq(frame["eligible"]).all()):
        raise ValueError("Temporary labels do not exactly match the eligible cohort")
    if (frame["flip"] & ~frame["same_day"]).any() or (frame["late_b"] > frame["late_a"]).any():
        raise ValueError("Temporary rules disagree outside the same-calendar-day boundary")
    groups = raw_groups(frame)
    feature_groups = features_groups(frame, groups)
    timing = time_and_geography(frame, groups, feature_groups)
    summaries, hist = distributions(frame, feature_groups)
    combination_groups = {
        **feature_groups, "weekday": groups["weekday"],
    }
    status = grouped_rates(frame.assign(group=frame["order_status"].fillna(MISSING)), ["group"]).sort_values("group")
    sellers = seller_master["seller_state"].fillna(MISSING).value_counts().sort_index().rename("seller_count").reset_index(name="seller_count")
    return {
        "overview_rules": overview(frame),
        "order_status": status,
        "label_transitions": label_transitions(frame, groups),
        "duration_histograms": timing_histograms(frame),
        "time_geography_rates": timing,
        "seller_state_counts": sellers,
        "numeric_summary": summaries,
        "feature_histograms": hist,
        "feature_group_rates": univariate(frame, feature_groups, groups["year"]),
        "combined_rates": combined(frame, combination_groups),
        "spearman": correlations(frame, timing),
        "quality_by_group": quality_profiles(frame, groups, summaries),
    }
