"""Aggregate decision evidence without exporting order identifiers or coordinates."""

import pandas as pd

from src.eda.data import FEATURES

from .build_target import ACTUAL, APPROVAL, CARRIER, ESTIMATE, FATAL_CHRONOLOGY, PURCHASE
from .clean_data import DIMENSIONS, FREIGHT, ORDER_ID, WEIGHT, count


def rate(n, d):
    return 100 * n / d if d else None


def class_counts(scope, labeled, flags):
    selected = scope & labeled
    n, a, b = count(selected), count(selected & flags.a_timestamp), count(selected & flags.b_calendar)
    return {
        "total_orders": count(scope), "labeled_orders": n, "label_coverage_pct": rate(n, count(scope)),
        "late_a": a, "on_time_a": n - a, "late_a_pct": rate(a, n),
        "late_b": b, "on_time_b": n - b, "late_b_pct": rate(b, n),
        "a_late_to_b_on_time": count(selected & flags.a_timestamp & ~flags.b_calendar),
        "a_on_time_to_b_late": count(selected & ~flags.a_timestamp & flags.b_calendar),
    }


def funnel_summary(stages, eda, eligible, flags):
    previous = stages["all_orders"]
    reasons = ("none", "invalid_purchase_timestamp", "not_delivered", "missing_or_malformed_label_timestamp",
               "severe_label_chronology")
    rows = []
    for (stage, current), reason in zip(stages.items(), reasons, strict=True):
        prior, kept = count(previous), count(current)
        rows.append({
            "stage": stage, "exclusion_reason": reason, "orders_before": prior,
            "orders_excluded_at_step": prior - kept, "orders_kept": kept, "step_retention_pct": rate(kept, prior),
            "cumulative_retention_pct": rate(kept, len(eligible)),
            **class_counts(current, eligible if stage == "valid_label_chronology" else eda, flags),
        })
        previous = current
    return pd.DataFrame(rows)


def target_summary(orders, eda, eligible, flags, comparisons, target_rule):
    all_rows = pd.Series(True, index=orders.index)
    subsets = {
        "task03_eda_cohort": eda,
        "task04_candidate_cohort": eligible,
        "sensitivity_drop_any_chronology": eligible & ~comparisons.any(axis=1),
        "candidate_on_estimated_calendar_day": eligible & orders[ACTUAL].dt.normalize().eq(
            orders[ESTIMATE].dt.normalize()
        ),
    }
    result = []
    for name, scope in subsets.items():
        result.append({
            "scope": name, "target_rule_selected": target_rule, "estimated_at_midnight_scope": count(
                scope & orders[ESTIMATE].notna() & orders[ESTIMATE].eq(orders[ESTIMATE].dt.normalize())
            ),
            "retention_from_all_pct": rate(count(scope), len(orders)),
            **class_counts(all_rows, scope, flags),
        })
    return pd.DataFrame(result)


def chronology_summary(missing, malformed, comparisons, comparable, eda, eligible):
    rows = []
    tests = [
        (col, "invalidate_label" if col in FATAL_CHRONOLOGY else "flag_intermediate_keep_when_eligible",
         comparisons[col], count(comparable[col])) for col in comparisons
    ]
    for col in missing:
        action = "exclude_if_label_or_cutoff_unavailable" if col in (ACTUAL, ESTIMATE, PURCHASE) else "keep_with_missing"
        for check, mask in (("missing", missing[col]), ("nonparseable", malformed[col])):
            tests.append((f"{col}:{check}", action, mask, len(eda)))
    tests += [
        ("any_pairwise_chronology_flag", "exclusions_use_only_severe_rules", comparisons.any(axis=1), len(eda)),
        ("any_severe_label_chronology", "exclude", comparisons[list(FATAL_CHRONOLOGY)].any(axis=1), len(eda)),
    ]
    for name, action, mask, denominator in tests:
        rows.append({
            "check": name, "severity": "label_or_cutoff" if action in (
                "invalidate_label", "exclude_if_label_or_cutoff_unavailable", "exclude"
            ) else "intermediate_or_overlap",
            "action": action, "assessable_orders": denominator, "affected_all_orders": count(mask),
            "affected_with_eda_label": count(mask & eda), "affected_retained_candidate": count(mask & eligible),
            "eda_labeled_affected_not_retained": count(mask & eda & ~eligible),
        })
    return pd.DataFrame(rows)


def missing_and_feature_coverage(orders, items, missing, eda, eligible, flags):
    checks = [
        ("keys", "order_id", orders[ORDER_ID].isna(), "fail_on_invalid_primary_key"),
        ("keys", "customer_id", orders.customer_id.isna(), "audit_lookup_keep_valid_label"),
        ("keys", "item_product_id", orders[ORDER_ID].isin(items.loc[items.product_id.isna(), ORDER_ID]), "keep_missing"),
        ("keys", "item_seller_id", orders[ORDER_ID].isin(items.loc[items.seller_id.isna(), ORDER_ID]), "keep_missing"),
        ("label", PURCHASE, missing[PURCHASE], "exclude_when_unavailable"),
        ("label", ACTUAL, missing[ACTUAL], "exclude_when_unavailable"),
        ("label", ESTIMATE, missing[ESTIMATE], "exclude_when_unavailable"),
        ("label", "no_candidate_target", ~eligible, "exclude_from_supervised_csv"),
        ("items", "item_count", orders.item_count.isna(), "keep_missing"),
        ("product", "unmatched_item_product", orders.has_unmatched_product, "keep_missing"),
        ("product", "any_item_weight_unavailable", orders[ORDER_ID].isin(items.loc[items[WEIGHT].isna(), ORDER_ID]), "keep_missing"),
        ("product", "any_item_dimensions_unavailable", orders[ORDER_ID].isin(
            items.loc[items[list(DIMENSIONS)].isna().any(axis=1), ORDER_ID]
        ), "keep_missing"),
        ("shipping", FREIGHT, orders[FREIGHT].isna(), "keep_missing"),
        ("shipping", CARRIER, missing[CARRIER], "keep_audit_only"),
        ("shipping", APPROVAL, missing[APPROVAL], "keep_audit_only"),
        ("location", "customer_geolocation", ~orders.customer_geo_available.eq(True).fillna(False), "keep_missing"),
        ("location", "one_or_more_route_inputs", ~orders.candidate_geo_inputs_complete, "keep_missing_no_distance"),
    ]
    before = {
        "purchase_hour": orders[PURCHASE].notna(), "is_weekend_order": orders[PURCHASE].notna(),
        "seller_customer_distance_km": orders.eda_geo_inputs_complete,
        FREIGHT: orders[FREIGHT].notna(),
        "item_count": orders.item_count.notna(),
        "order_weight_g": orders.order_weight_g.notna(),
        "order_volume_cm3": orders.order_volume_cm3.notna(),
    }
    for name, part in (("order_weight_g", "weight"), ("order_volume_cm3", "dimensions"), (FREIGHT, "freight")):
        # Compare raw/EDA-style numeric completeness, counting observed zeros as available.
        before[name] = orders.item_count.notna() & ~orders[ORDER_ID].isin(
            items.loc[~items[f"raw_{part}_complete"], ORDER_ID]
        )
    after = {**before, "seller_customer_distance_km": orders.candidate_geo_inputs_complete}
    for name in (FREIGHT, "order_weight_g", "order_volume_cm3"):
        after[name] = orders[name].notna()
    statuses = dict(zip(FEATURES, ("CONFIRMED", "CONFIRMED", "UNKNOWN", "UNKNOWN", "ASSUMED", "ASSUMED", "ASSUMED"), strict=True))
    coverage = []
    for name in FEATURES:
        scope_note = "coverage_of_inputs_only" if name == "seller_customer_distance_km" else "source_or_aggregate_coverage"
        checks.append(("feature_candidate", name, ~after[name], "keep_missing"))
        for stage, subset, available in (
            ("eda_all_orders", pd.Series(True, index=orders.index), before[name]),
            ("eda_label_cohort", eda, before[name]), ("cleaning_all_orders", pd.Series(True, index=orders.index), after[name]),
            ("candidate_cohort", eligible, after[name]),
        ):
            n, found = count(subset), count(subset & available)
            coverage.append({
                "stage": stage, "candidate": name, "availability_at_cutoff": statuses[name], "coverage_basis": scope_note,
                "orders": n, "available": found, "missing": n - found, "coverage_pct": rate(found, n),
            })
    rows = []
    geography = orders.customer_state.fillna("(missing)")
    month = orders[PURCHASE].dt.strftime("%Y-%m").fillna("(missing)")
    for kind, name, mask, action in checks:
        rows.append({
            "missing_group": kind, "check": name, "action": action, "total_orders": len(orders),
            "affected_orders": count(mask), "affected_eda_labeled": count(mask & eda),
            "affected_candidate": count(mask & eligible), "affected_candidate_late_b": count(mask & eligible & flags.b_calendar),
            "affected_candidate_on_time_b": count(mask & eligible & ~flags.b_calendar),
            "affected_order_months": month.loc[mask].nunique(), "affected_customer_states": geography.loc[mask].nunique(),
        })
    return pd.DataFrame(rows), pd.DataFrame(coverage)


def distribution_comparison(orders, eda, eligible, flags, comparisons):
    dims = {
        "purchase_month": orders[PURCHASE].dt.strftime("%Y-%m"),
        "customer_state": orders.customer_state,
        "order_status": orders.order_status,
        "has_item": orders.item_count.notna(),
        "has_candidate_geo_inputs": orders.candidate_geo_inputs_complete,
        "has_intermediate_chronology_flag": orders.intermediate_chronology_flag,
    }
    complete_sources = (
        orders.candidate_geo_inputs_complete
        & orders[["item_count", FREIGHT, "order_weight_g", "order_volume_cm3"]].notna().all(axis=1)
    )
    any_chronology = comparisons.any(axis=1)
    out = []
    for dimension, values in dims.items():
        values = values.astype("string").fillna("(missing)")
        for group in sorted(values.unique()):
            mask = values.eq(group)
            candidate = eligible & mask
            complete = candidate & complete_sources
            retained = count(candidate)
            out.append({
                "dimension": dimension, "group": group, "retained_orders": retained,
                "retention_pct": rate(retained, count(mask)), "raw_share_pct": rate(count(mask), len(orders)),
                "cohort_share_pct": rate(retained, count(eligible)),
                "excluded_orders": count(mask & ~eligible), "chronology_flags_all": count(mask & any_chronology),
                "candidate_late_b": count(candidate & flags.b_calendar),
                "candidate_late_b_pct": rate(count(candidate & flags.b_calendar), retained),
                "candidate_missing_item": count(candidate & orders.item_count.isna()),
                "candidate_missing_weight": count(candidate & orders.order_weight_g.isna()),
                "candidate_missing_volume": count(candidate & orders.order_volume_cm3.isna()),
                "candidate_missing_freight": count(candidate & orders[FREIGHT].isna()),
                "candidate_missing_geo_inputs": count(candidate & ~orders.candidate_geo_inputs_complete),
                "hypothetical_complete_sources_orders": count(complete),
                "hypothetical_complete_sources_late_b": count(complete & flags.b_calendar),
                "hypothetical_complete_sources_late_b_pct": rate(count(complete & flags.b_calendar), count(complete)),
                **class_counts(mask, eda, flags),
            })
    return pd.DataFrame(out)


def quality_comparison(orders, eda, eligible, flags, comparisons, duplicate_orders, coverage):
    rows = []
    for stage, subset, label, original in (
        ("raw_with_eda_labels", pd.Series(True, index=orders.index), eda, True),
        ("candidate_clean_orders", eligible, eligible, False),
    ):
        paired_geo = orders.eda_geo_inputs_complete if original else orders.candidate_geo_inputs_complete
        n = count(subset)
        rows.append({
            "stage": stage, "retention_pct": rate(n, len(orders)),
            "duplicate_order_keys": duplicate_orders["repeated_keys"] if original else 0,
            "missing_order_keys": duplicate_orders["missing_key_rows"] if original else 0,
            "any_chronology_flags": count(subset & comparisons.any(axis=1)),
            "severe_label_chronology": count(subset & comparisons[list(FATAL_CHRONOLOGY)].any(axis=1)),
            "orders_without_items": count(subset & orders.item_count.isna()),
            "orders_with_unmatched_product": count(subset & orders.has_unmatched_product),
            "orders_without_usable_geo_inputs": count(subset & ~paired_geo),
            "orders_with_invalid_item_value_in_source": count(subset & orders.has_invalid_measure),
            "orders_with_invalid_item_values_retained": count(subset & orders.has_invalid_measure) if original else 0,
            "missing_weight_orders": n - int(coverage.loc[
                coverage.stage.eq("eda_all_orders" if original else "candidate_cohort") & coverage.candidate.eq("order_weight_g"),
                "available",
            ].item()),
            **class_counts(subset, label, flags),
        })
    return pd.DataFrame(rows)

