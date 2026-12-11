"""Load approved Olist source tables and construct a temporary one-order EDA frame."""

import csv
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_processing.profile_raw_data import (
    BRAZIL_LAT_RANGE,
    BRAZIL_LON_RANGE,
    CUSTOMER,
    GEO,
    ITEM,
    ORDER,
    PRODUCT,
    SELLER,
    TABLES,
)

EARTH_RADIUS_KM = 6371.0088
ORDER_ID = "order_id"
TIMESTAMPS = {
    "order_purchase_timestamp": "purchase",
    "order_approved_at": "approval",
    "order_delivered_carrier_date": "carrier",
    "order_delivered_customer_date": "actual",
    "order_estimated_delivery_date": "estimate",
}
FEATURES = {
    "purchase_hour": ("Giờ tạo đơn", "giờ"),
    "is_weekend_order": ("Cuối tuần", "0/1"),
    "seller_customer_distance_km": ("Khoảng cách lớn nhất", "km"),
    "freight_value": ("Phí vận chuyển", "đơn vị tiền nguồn"),
    "item_count": ("Số dòng mặt hàng", "dòng"),
    "order_weight_g": ("Khối lượng hàng", "g"),
    "order_volume_cm3": ("Thể tích hàng", "cm³"),
}
ITEM_METRICS = ("freight_value", "order_weight_g", "order_volume_cm3", "seller_customer_distance_km")
DIMENSIONS = ("product_length_cm", "product_height_cm", "product_width_cm")


def approved_hashes(raw_dir, manifest):
    """Reject source changes, missing files or a different version before reading any row."""
    with manifest.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected = {details[0] for details in TABLES.values()}
    if {row["file"] for row in rows} != expected or len(rows) != len(expected):
        raise ValueError("Data Manifest must contain exactly the nine approved Olist CSVs")
    if {path.name for path in raw_dir.glob("*.csv")} != expected:
        raise ValueError("Raw directory must contain exactly the approved nine CSVs")
    hashes = {}
    for row in rows:
        path = raw_dir / row["file"]
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if row["source_version"] != "2" or actual != row["sha256"] or path.stat().st_size != int(row["bytes"]):
            raise ValueError(f"DEC-033 limit: version, size or SHA-256 does not match: {path.name}")
        hashes[path.name] = actual
    return hashes


def load(raw_dir, table, columns):
    string_columns = [name for name in columns if name.endswith(("_id", "_prefix", "_state")) or name == "order_status"]
    return pd.read_csv(raw_dir / TABLES[table][0], usecols=columns, dtype=dict.fromkeys(string_columns, "string"))


def unique_on(frame, keys, name):
    if frame[keys].isna().any().any() or frame.duplicated(keys).any():
        raise ValueError(f"{name}: missing or non-unique key {keys}")


def left_join(left, right, key, contract, stage, audit, unit="order"):
    before = left[ORDER_ID].nunique()
    joined = left.merge(right, on=key, how="left", validate=contract, indicator=True)
    after = joined[ORDER_ID].nunique()
    if len(joined) != len(left) or after != before:
        raise ValueError(f"{stage}: unexpected cardinality change")
    audit.append({
        "stage": stage, "unit": unit,
        "key": key, "contract": contract, "rows_before": len(left), "rows_right": len(right),
        "rows_after": len(joined), "orders_before": before, "orders_after": after,
        "unmatched_left_rows": int(joined["_merge"].eq("left_only").sum()),
    })
    return joined.drop(columns="_merge")


def geographic_reference(raw_dir, audit):
    zip_key, lat, lon = "geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"
    geo = load(raw_dir, GEO, [zip_key, lat, lon])
    geo[[lat, lon]] = geo[[lat, lon]].apply(pd.to_numeric, errors="coerce")
    within = geo[lat].between(*BRAZIL_LAT_RANGE) & geo[lon].between(*BRAZIL_LON_RANGE)
    zip_valid = geo[zip_key].str.fullmatch(r"[0-9]{1,5}", na=False)
    screened = geo.loc[~within & zip_valid, zip_key].drop_duplicates()
    unique_pairs = geo.loc[within & zip_valid, [zip_key, lat, lon]].drop_duplicates()
    reference = unique_pairs.groupby(zip_key, sort=False)[[lat, lon]].median()
    audit.append({
        "stage": "geolocation_screen_deduplicate_and_median", "unit": "ZIP_reference", "key": zip_key,
        "contract": "temporary distinct pair median", "rows_before": len(geo), "rows_right": pd.NA,
        "rows_after": len(reference), "orders_before": pd.NA, "orders_after": pd.NA,
        "unmatched_left_rows": pd.NA, "geo_rows_screened_out": len(geo) - int((within & zip_valid).sum()),
        "geo_duplicate_pairs_removed": int((within & zip_valid).sum()) - len(unique_pairs),
        "zip_with_any_screened_point": len(screened),
    })
    return reference, geo[zip_key].dropna().unique(), screened


def haversine_km(lat_1, lon_1, lat_2, lon_2):
    lat_1, lon_1, lat_2, lon_2 = [np.deg2rad(value) for value in (lat_1, lon_1, lat_2, lon_2)]
    a = np.sin((lat_2 - lat_1) / 2) ** 2 + np.cos(lat_1) * np.cos(lat_2) * np.sin((lon_2 - lon_1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def item_aggregates(raw_dir, items, audit):
    products = load(raw_dir, PRODUCT, ["product_id", "product_weight_g", *DIMENSIONS])
    sellers = load(raw_dir, SELLER, ["seller_id", "seller_zip_code_prefix", "seller_state"])
    unique_on(products, ["product_id"], "Products")
    unique_on(sellers, ["seller_id"], "Sellers")
    items = left_join(items, products, "product_id", "many_to_one", "items_to_products", audit, unit="item_row")
    items = left_join(items, sellers, "seller_id", "many_to_one", "items_to_sellers", audit, unit="item_row")
    items[["freight_value", "product_weight_g", *DIMENSIONS]] = (
        items[["freight_value", "product_weight_g", *DIMENSIONS]].apply(pd.to_numeric, errors="coerce")
    )
    items["item_volume"] = items[list(DIMENSIONS)].prod(axis=1, min_count=len(DIMENSIONS))
    items["missing_dimensions"] = items[list(DIMENSIONS)].isna().any(axis=1)
    items["zero_weight_item"] = items["product_weight_g"].eq(0)
    items["zero_freight_item"] = items["freight_value"].eq(0)
    items["missing_weight_item"] = items["product_weight_g"].isna()
    by_order = items.groupby(ORDER_ID, sort=False)
    grouped = by_order.agg(
        item_count=("order_item_id", "size"), seller_count=("seller_id", "nunique"),
        order_weight_g=("product_weight_g", "sum"), order_volume_cm3=("item_volume", "sum"),
        freight_value=("freight_value", "sum"), zero_weight_item=("zero_weight_item", "any"),
        zero_freight_item=("zero_freight_item", "any"), missing_weight_item=("missing_weight_item", "any"),
        missing_dimensions=("missing_dimensions", "any"),
    )
    for target, source in (("order_weight_g", "product_weight_g"), ("order_volume_cm3", "item_volume"),
                           ("freight_value", "freight_value")):
        grouped[target] = grouped[target].where(by_order[source].count().eq(grouped["item_count"]))
    unique_on(grouped.reset_index(), [ORDER_ID], "Item aggregates")
    audit.append({
        "stage": "items_to_order_aggregates", "unit": "item_to_order", "key": ORDER_ID,
        "contract": "group to one order", "rows_before": len(items), "rows_right": pd.NA,
        "rows_after": len(grouped), "orders_before": items[ORDER_ID].nunique(),
        "orders_after": len(grouped), "unmatched_left_rows": 0,
    })
    return grouped.reset_index(), sellers, items[[ORDER_ID, "seller_id", "seller_state", "seller_zip_code_prefix"]]


def route_aggregates(items, orders, reference, raw_zips, flagged, audit):
    pairs = items.drop_duplicates([ORDER_ID, "seller_id"]).copy()
    customers = orders[[ORDER_ID, "customer_state", "customer_zip_code_prefix"]].copy()
    pairs = left_join(pairs, customers, ORDER_ID, "many_to_one", "order_seller_to_customers", audit, unit="order_seller")
    for role in ("seller", "customer"):
        zip_key = f"{role}_zip_code_prefix"
        positions = pairs[zip_key].map(reference["geolocation_lat"])
        pairs[f"{role}_lat"] = positions
        pairs[f"{role}_lon"] = pairs[zip_key].map(reference["geolocation_lng"])
        pairs[f"{role}_raw_zip_unmatched"] = pairs[zip_key].notna() & ~pairs[zip_key].isin(raw_zips)
        pairs[f"{role}_zip_with_screened_points"] = pairs[zip_key].isin(flagged)
    pairs["distance"] = haversine_km(pairs["seller_lat"], pairs["seller_lon"],
                                    pairs["customer_lat"], pairs["customer_lon"])
    known_states = pairs["seller_state"].notna() & pairs["customer_state"].notna()
    pairs["unknown_state"] = ~known_states
    equal = pairs["seller_state"].eq(pairs["customer_state"]).fillna(False)
    pairs["same_state"] = known_states & equal
    pairs["different_state"] = known_states & ~equal
    grouped = pairs.groupby(ORDER_ID, sort=False)
    result = grouped.agg(
        seller_customer_distance_km=("distance", "max"), has_same=("same_state", "any"),
        has_other=("different_state", "any"), has_unknown=("unknown_state", "any"),
        seller_raw_zip_unmatched=("seller_raw_zip_unmatched", "any"),
        seller_zip_with_screened_points=("seller_zip_with_screened_points", "any"),
    )
    result["seller_customer_distance_km"] = result["seller_customer_distance_km"].where(
        grouped["distance"].count().eq(grouped.size())
    )
    result["route"] = np.select(
        [result["has_unknown"], result["has_same"] & result["has_other"], result["has_same"], result["has_other"]],
        ["unknown", "mixed", "intra_state", "inter_state"], default="unknown",
    )
    result = result.drop(columns=["has_same", "has_other", "has_unknown"]).reset_index()
    audit.append({
        "stage": "order_seller_routes_to_order", "unit": "order_seller_to_order", "key": ORDER_ID,
        "contract": "group to one order", "rows_before": len(pairs), "rows_right": len(reference),
        "rows_after": len(result), "orders_before": pairs[ORDER_ID].nunique(),
        "orders_after": len(result), "unmatched_left_rows": int(pairs["distance"].isna().sum()),
    })
    return result


def add_temporary_labels(orders):
    for incoming, name in TIMESTAMPS.items():
        orders[name] = pd.to_datetime(orders.pop(incoming), format="%Y-%m-%d %H:%M:%S", errors="coerce")
    actual = orders["actual"]
    estimate = orders["estimate"]
    orders["both_parsed"] = actual.notna() & estimate.notna()
    orders["eligible"] = orders["order_status"].eq("delivered").fillna(False) & orders["both_parsed"]
    orders["chronology"] = (
        orders["purchase"].gt(orders["approval"]) | orders["purchase"].gt(orders["carrier"])
        | orders["purchase"].gt(actual) | orders["approval"].gt(orders["carrier"])
        | orders["approval"].gt(actual) | orders["carrier"].gt(actual)
        | orders["purchase"].dt.normalize().gt(estimate.dt.normalize())
    )
    orders["same_day"] = actual.dt.normalize().eq(estimate.dt.normalize())
    orders["late_a"] = actual.gt(estimate).where(orders["eligible"]).astype(float)
    orders["late_b"] = actual.dt.normalize().gt(estimate.dt.normalize()).where(orders["eligible"]).astype(float)
    orders["actual_days"] = (actual - orders["purchase"]).dt.total_seconds().div(86400).where(orders["eligible"])
    orders["estimated_days"] = (estimate - orders["purchase"]).dt.total_seconds().div(86400).where(orders["eligible"])
    orders["calendar_gap_days"] = (actual.dt.normalize() - estimate.dt.normalize()).dt.days.where(orders["eligible"])
    purchase = orders["purchase"].dt
    orders["year"] = purchase.year
    orders["year_month"] = purchase.strftime("%Y-%m")
    orders["month_of_year"] = purchase.month
    orders["weekday"] = purchase.weekday
    orders["purchase_hour"] = purchase.hour
    orders["is_weekend_order"] = purchase.weekday.ge(5).where(orders["purchase"].notna()).astype(float)


def build_order_frame(raw_dir):
    audit = []
    orders = load(raw_dir, ORDER, [ORDER_ID, "customer_id", "order_status", *TIMESTAMPS])
    customers = load(raw_dir, CUSTOMER, ["customer_id", "customer_zip_code_prefix", "customer_state"])
    items = load(raw_dir, ITEM, [ORDER_ID, "order_item_id", "product_id", "seller_id", "freight_value"])
    unique_on(orders, [ORDER_ID], "Orders")
    unique_on(customers, ["customer_id"], "Customers")
    unique_on(items, [ORDER_ID, "order_item_id"], "Order items")
    orders = left_join(orders, customers, "customer_id", "one_to_one", "orders_to_customers", audit)
    aggregates, seller_master, item_routes = item_aggregates(raw_dir, items, audit)
    reference, raw_zips, flagged = geographic_reference(raw_dir, audit)
    routes = route_aggregates(item_routes, orders, reference, raw_zips, flagged, audit)
    orders = left_join(orders, aggregates, ORDER_ID, "one_to_one", "orders_to_item_aggregates", audit)
    orders = left_join(orders, routes, ORDER_ID, "one_to_one", "orders_to_route_aggregates", audit)
    orders["route"] = orders["route"].fillna("unknown")
    orders["customer_raw_zip_unmatched"] = orders["customer_zip_code_prefix"].notna() & ~orders["customer_zip_code_prefix"].isin(raw_zips)
    orders["customer_zip_with_screened_points"] = orders["customer_zip_code_prefix"].isin(flagged)
    add_temporary_labels(orders)
    unique_on(orders, [ORDER_ID], "Final exploratory order frame")
    return orders, pd.DataFrame(audit), seller_master
