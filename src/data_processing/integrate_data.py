"""Integrate verified tables with explicit join contracts and item-grain lineage."""

import pandas as pd

from src.eda.data import unique_on

from .clean_data import DIMENSIONS, FREIGHT, LAT, LON, ORDER_ID, WEIGHT, ZIP, clean_measure, count, normalize_zip

SUPPORT_COLUMNS = [
    ORDER_ID, "order_item_id", "product_id", "seller_id", "seller_zip_code_prefix", "seller_state",
    "seller_geo_available", FREIGHT, WEIGHT, *DIMENSIONS,
]
MEASURES = (FREIGHT, WEIGHT, *DIMENSIONS)


def checked_left(left, right, key, contract, stage, audit, grain, grain_key):
    if right[key].isna().any():
        raise ValueError(f"{stage}: null lookup key")
    matched_keys = left[key].isin(right[key])
    try:
        joined = left.merge(right, on=key, how="left", validate=contract, indicator=True)
    except pd.errors.MergeError as exc:
        raise ValueError(f"{stage}: {contract} violated: {exc}") from exc
    unique_before = len(left[grain_key].drop_duplicates())
    unique_after = len(joined[grain_key].drop_duplicates())
    orders_before = left[ORDER_ID].nunique() if ORDER_ID in left else None
    orders_after = joined[ORDER_ID].nunique() if ORDER_ID in joined else None
    if len(joined) != len(left) or unique_before != unique_after or orders_before != orders_after:
        raise ValueError(f"{stage}: LEFT JOIN changed {grain} grain")
    unmatched = joined["_merge"].eq("left_only")
    audit.append({
        "stage": stage, "grain": grain, "join_key": key, "expected_contract": contract,
        "observed_contract": "many_to_one" if left.loc[matched_keys, key].duplicated().any() else "one_to_one",
        "left_rows": len(left), "right_rows": len(right), "output_rows": len(joined),
        "unique_left_grain": unique_before, "unique_output_grain": unique_after,
        "distinct_left_join_keys": left[key].nunique(), "distinct_right_join_keys": right[key].nunique(),
        "unmatched_left_rows": count(unmatched), "unmatched_nonnull_keys": joined.loc[unmatched, key].nunique(),
        "unmatched_right_keys": count(~right[key].isin(left[key])),
        "orders_before": orders_before, "orders_after": orders_after,
        "order_rows_lost": 0 if orders_before is not None else None,
        "extra_order_rows_from_join": 0 if orders_before is not None else None,
        "join_success_pct": 100 * count(~unmatched) / len(left) if len(left) else None,
    })
    return joined.rename(columns={"_merge": "__match"})


def locate_owner(owners, role, reference, baseline, raw_zips, policy, audit):
    zip_column, state = (f"{role}_{suffix}" for suffix in ("zip_code_prefix", "state"))
    key = f"{role}_id"
    owners = owners[[key, zip_column, state]].copy()
    owners[zip_column] = normalize_zip(owners[zip_column])
    owners[state] = owners[state].str.upper()
    tested = checked_left(
        owners, reference[[ZIP, "reference_state", LAT, LON]].rename(columns={ZIP: zip_column}),
        zip_column, "many_to_one", f"{role}_to_zip_reference", audit, role, [key],
    )
    has_ref = tested["__match"].eq("both")
    matches_state = tested[state].eq(tested["reference_state"]).fillna(False)
    geo_col = f"{role}_geo_available"
    tested[geo_col] = has_ref & (matches_state | (not policy["require_owner_state_match"]))
    tested[f"{role}_eda_geo_available"] = tested[zip_column].isin(baseline.index)
    details = {
        f"{role}_total_rows": len(tested),
        f"{role}_missing_or_invalid_zip": count(tested[zip_column].isna()),
        f"{role}_unmatched_raw_zip": count(tested[zip_column].notna() & ~tested[zip_column].isin(raw_zips)),
        f"{role}_median_or_mean_all_matches": count(tested[f"{role}_eda_geo_available"]),
        f"{role}_candidate_zip_matches_before_owner_state_check": count(has_ref),
        f"{role}_candidate_owner_state_mismatch_or_missing": count(has_ref & ~matches_state),
        f"{role}_candidate_geo_available": count(tested[geo_col]),
    }
    return tested[[key, zip_column, state, geo_col, f"{role}_eda_geo_available"]], details


def summarize_items(items):
    grouped = items.groupby(ORDER_ID, sort=False)
    result = grouped.agg(
        item_count=("order_item_id", "size"), seller_count=("seller_id", "nunique"),
        freight_value=(FREIGHT, "sum"), order_weight_g=(WEIGHT, "sum"), order_volume_cm3=("item_volume_cm3", "sum"),
        all_seller_geo_available=("seller_geo_available", "all"),
        all_seller_eda_geo_available=("seller_eda_geo_available", "all"),
        has_unmatched_product=("product_found", lambda values: not values.all()),
        has_invalid_measure=("invalid_measure", "any"),
    )
    for target, source in ((FREIGHT, FREIGHT), ("order_weight_g", WEIGHT), ("order_volume_cm3", "item_volume_cm3")):
        result[target] = result[target].where(grouped[source].count().eq(result["item_count"]))
    return result.reset_index()


def integrate(orders, items, products, customers, sellers, reference, baseline, raw_zips, policy):
    audit = []
    customers, customer_geo = locate_owner(customers, "customer", reference, baseline, raw_zips, policy, audit)
    sellers, seller_geo = locate_owner(sellers, "seller", reference, baseline, raw_zips, policy, audit)
    orders = checked_left(orders, customers, "customer_id", "one_to_one",
                          "orders_to_customers", audit, "order", [ORDER_ID]).drop(columns="__match")

    item_key = [ORDER_ID, "order_item_id"]
    if not items[ORDER_ID].isin(orders[ORDER_ID]).all():
        raise ValueError("Order Items contain order_id absent from Orders")
    fields = item_key + ["product_id", "seller_id", FREIGHT]
    items = checked_left(items[fields], products[["product_id", WEIGHT, *DIMENSIONS]], "product_id",
                         "many_to_one", "items_to_products", audit, "item", item_key)
    items["product_found"] = items.pop("__match").eq("both")
    items = checked_left(items, sellers, "seller_id", "many_to_one", "items_to_sellers", audit, "item", item_key)
    items["seller_geo_available"] = items["seller_geo_available"].eq(True).fillna(False).astype(bool)
    items["seller_eda_geo_available"] = items["seller_eda_geo_available"].eq(True).fillna(False).astype(bool)
    items = items.drop(columns="__match")
    measure_audit = []
    issues = {}
    raw_completeness = {}
    for measure in MEASURES:
        raw_values = items[measure]
        clean, invalid = clean_measure(raw_values, positive=measure != FREIGHT)
        original = pd.to_numeric(raw_values, errors="coerce").astype(float)
        raw_completeness[measure] = original.abs().lt(float("inf"))
        items[measure] = clean
        issues[measure] = invalid
        for check, mask, action in (
            ("source_missing", raw_values.isna(), "keep_missing"),
            ("zero", original.eq(0), "preserve_zero" if measure == FREIGHT else "set_missing"),
            ("negative", original.lt(0), "set_missing"),
            ("not_finite_or_not_numeric", raw_values.notna() & ~raw_completeness[measure],
             "set_missing"),
            ("invalid_total", invalid, "set_missing"),
        ):
            measure_audit.append((measure, check, mask.fillna(False), action))
    items["raw_freight_complete"] = raw_completeness[FREIGHT]
    items["raw_weight_complete"] = raw_completeness[WEIGHT]
    items["raw_dimensions_complete"] = pd.DataFrame({col: raw_completeness[col] for col in DIMENSIONS}).all(axis=1)
    items["item_volume_cm3"] = items[list(DIMENSIONS)].prod(axis=1, min_count=len(DIMENSIONS))
    items["invalid_measure"] = pd.DataFrame(issues).any(axis=1)
    measure_audit.append(("item_volume_cm3", "unavailable_after_cleaning", items["item_volume_cm3"].isna(), "keep_missing"))
    grouped = summarize_items(items)
    unique_on(grouped, [ORDER_ID], "Item aggregates")
    audit.append({
        "stage": "aggregate_items_to_order", "grain": "item_to_order", "join_key": ORDER_ID,
        "expected_contract": "multiple_items_to_one_order", "observed_contract": "multiple_items_to_one_order",
        "left_rows": len(items), "output_rows": len(grouped), "unique_left_grain": len(items),
        "unique_output_grain": len(grouped), "orders_before": items[ORDER_ID].nunique(), "orders_after": len(grouped),
        "order_rows_lost": 0, "extra_order_rows_from_join": 0,
    })
    orders = checked_left(orders, grouped, ORDER_ID, "one_to_one", "order_to_item_aggregates", audit, "order",
                          [ORDER_ID]).drop(columns="__match")
    for flag in ("customer_geo_available", "customer_eda_geo_available", "all_seller_geo_available",
                 "all_seller_eda_geo_available", "has_unmatched_product", "has_invalid_measure"):
        orders[flag] = orders[flag].eq(True).fillna(False).astype(bool)
    for name in ("item_count", "seller_count"):
        orders[name] = orders[name].astype("Int64")
    orders["candidate_geo_inputs_complete"] = orders["customer_geo_available"] & orders["all_seller_geo_available"]
    orders["eda_geo_inputs_complete"] = orders["customer_eda_geo_available"] & orders["all_seller_eda_geo_available"]
    return orders, items, pd.DataFrame(audit), {**customer_geo, **seller_geo}, measure_audit

