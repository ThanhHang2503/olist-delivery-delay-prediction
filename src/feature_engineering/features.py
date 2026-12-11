"""Deterministic order feature calculations from TASK 04-approved inputs."""

import numpy as np
import pandas as pd

from src.data_processing.build_target import ACTUAL, PURCHASE
from src.data_processing.clean_data import FREIGHT, LAT, LON, ORDER_ID, ZIP
from src.eda.data import EARTH_RADIUS_KM, haversine_km, unique_on

HOUR = "purchase_hour"
WEEKEND = "is_weekend_order"
DISTANCE = "seller_customer_distance_km"
ITEM_COUNT = "item_count"
WEIGHT = "order_weight_g"
VOLUME = "order_volume_cm3"
TARGET = "is_delayed"
CANDIDATES = (HOUR, WEEKEND, DISTANCE, FREIGHT, ITEM_COUNT, WEIGHT, VOLUME)
METADATA = (ORDER_ID, PURCHASE, ACTUAL, TARGET)
CONFIRMED = (HOUR, WEEKEND)
METHODS = ("maximum", "mean", "item_weighted_mean")
AGGREGATE_COLUMNS = (FREIGHT, ITEM_COUNT, WEIGHT, VOLUME)
STATUS = dict(zip(CANDIDATES, ("CONFIRMED", "CONFIRMED", "UNKNOWN", "UNKNOWN", "ASSUMED", "ASSUMED", "ASSUMED"), strict=True))
CANDIDATE_TYPES = {
    HOUR: "Int8", WEEKEND: "Int8", DISTANCE: "float64", FREIGHT: "float64",
    ITEM_COUNT: "Int64", WEIGHT: "float64", VOLUME: "float64",
}
FORBIDDEN = frozenset({
    *METADATA, "customer_id", "seller_id", "product_id", "order_status", "order_approved_at",
    "order_delivered_carrier_date", "intermediate_chronology_flag", "candidate_geo_inputs_complete",
    "actual_days", "calendar_gap_days", "seller_count",
})


def temporal_features(purchase):
    observed = pd.to_datetime(purchase, format="%Y-%m-%d %H:%M:%S", errors="raise")
    if isinstance(observed.dtype, pd.DatetimeTZDtype) or observed.isna().any():
        raise ValueError("Purchase timestamps must be complete and naive as recorded in the source")
    return pd.DataFrame({
        HOUR: observed.dt.hour.astype("Int8"),
        WEEKEND: observed.dt.dayofweek.ge(5).astype("Int8"),
    }, index=purchase.index)


def checked_haversine(lat1, lon1, lat2, lon2):
    """Mask every pair without two valid endpoints, including out-of-domain coordinates."""
    lat1, lon1, lat2, lon2 = (np.asarray(a, dtype=float) for a in (lat1, lon1, lat2, lon2))
    valid = (np.abs(lat1) <= 90) & (np.abs(lat2) <= 90) & (np.abs(lon1) <= 180) & (np.abs(lon2) <= 180)
    safe = [np.where(valid, x, np.nan) for x in (lat1, lon1, lat2, lon2)]
    return haversine_km(*safe)


def _with_endpoint(frame, reference, role):
    prefix, state, flag = (f"{role}_{suffix}" for suffix in ("zip_code_prefix", "state", "geo_available"))
    lookup = reference.rename(columns={ZIP: prefix, "reference_state": f"{role}_reference_state",
                                       LAT: f"{role}_lat", LON: f"{role}_lon"})
    out = frame.merge(lookup, how="left", on=prefix, validate="many_to_one")
    allowed = (
        out[state].eq(out[f"{role}_reference_state"]).fillna(False)
        & out[f"{role}_lat"].between(-90, 90) & out[f"{role}_lon"].between(-180, 180)
    ).astype(bool)
    if out[flag].isna().any() or not np.array_equal(out[flag].to_numpy(dtype=bool), allowed.to_numpy()):
        raise ValueError(f"{role}: ZIP/state coordinates do not reconcile with the approved TASK 04 flag")
    for column in (f"{role}_lat", f"{role}_lon"):
        out[column] = out[column].where(allowed)
    return out


def aggregate_seller_distances(pairs):
    """Accept exactly one row per distinct seller per order with its validated item count."""
    unique_on(pairs, [ORDER_ID, "seller_id"], "seller routes")
    distance = pairs["distance_km"]
    if not distance.dropna().between(0, np.pi * EARTH_RADIUS_KM).all():
        raise ValueError("Seller distance is outside the Haversine domain")
    if not pairs["seller_items"].ge(1).all():
        raise ValueError("Every seller route must represent at least one item")
    values = pairs.assign(weighted_distance=distance * pairs["seller_items"])
    groups = values.groupby(ORDER_ID, sort=False)
    result = groups.agg(
        sellers=("seller_id", "size"), usable_seller_pairs=("distance_km", "count"),
        sellers_with_location=("seller_geo_available", "sum"),
        customer_geo_available=("customer_geo_available", "first"),
        maximum=("distance_km", "max"), mean=("distance_km", "mean"),
        weighted_sum=("weighted_distance", "sum"), item_rows=("seller_items", "sum"),
    )
    result["item_weighted_mean"] = result.pop("weighted_sum").div(result["item_rows"])
    complete = result["usable_seller_pairs"].eq(result["sellers"])
    for method in METHODS:
        result[method] = result[method].where(complete)
    return result


def order_distances(orders, items, reference):
    unique_on(orders, [ORDER_ID], "orders")
    unique_on(items, [ORDER_ID, "order_item_id"], "order items")
    unique_on(reference, [ZIP], "ZIP reference")
    if not items[ORDER_ID].isin(orders[ORDER_ID]).all():
        raise ValueError("Order item outside the approved cohort")
    seller_columns = ["seller_id", "seller_zip_code_prefix", "seller_state", "seller_geo_available"]
    sellers = items[seller_columns].drop_duplicates()
    unique_on(sellers, ["seller_id"], "seller locations")
    sellers = _with_endpoint(sellers, reference, "seller")
    customer_columns = [ORDER_ID, "customer_zip_code_prefix", "customer_state", "customer_geo_available"]
    customers = _with_endpoint(orders[customer_columns], reference, "customer")
    pairs = items.groupby([ORDER_ID, "seller_id"], sort=False).size().rename("seller_items").reset_index()
    pairs = pairs.merge(sellers, on="seller_id", how="left", validate="many_to_one")
    pairs = pairs.merge(customers, on=ORDER_ID, how="left", validate="many_to_one")
    pairs["distance_km"] = checked_haversine(pairs.customer_lat, pairs.customer_lon, pairs.seller_lat, pairs.seller_lon)
    result = aggregate_seller_distances(pairs).reindex(orders[ORDER_ID])
    result["customer_geo_available"] = customers.set_index(ORDER_ID)["customer_geo_available"].astype(bool)
    for column in ("sellers", "usable_seller_pairs", "sellers_with_location", "item_rows"):
        result[column] = result[column].fillna(0).astype("int64")
    if not np.array_equal(result["maximum"].notna().to_numpy(), orders["candidate_geo_inputs_complete"].to_numpy(dtype=bool)):
        raise ValueError("Order distance coverage disagrees with the approved TASK 04 flag")
    return result


def make_feature_dataset(orders, distances, method):
    """Use approved item aggregates and attach the timestamp and distance derivations."""
    if method not in METHODS:
        raise ValueError(f"Unknown distance method: {method}")
    dataset = orders[[*METADATA, *AGGREGATE_COLUMNS]].copy()
    dataset[[HOUR, WEEKEND]] = temporal_features(orders[PURCHASE])
    dataset[DISTANCE] = orders[ORDER_ID].map(distances[method]).astype(float)
    dataset = dataset[[*METADATA, *CANDIDATES]]
    if not dataset[list(METADATA)].equals(orders[list(METADATA)]):
        raise ValueError("Feature construction changed source metadata or target")
    validate_dataset(dataset)
    return dataset


def validate_feature_sets(proposals):
    expected = {"confirmed": CONFIRMED, "extended": CANDIDATES}
    if set(proposals) != set(expected):
        raise ValueError("Exactly confirmed and extended feature proposals are required")
    for scope, columns in proposals.items():
        if tuple(columns) != expected[scope] or any(c in FORBIDDEN or c not in STATUS for c in columns):
            raise ValueError(f"Feature set {scope} contains a forbidden or unexpected column")
        if scope == "confirmed" and any(STATUS[c] != "CONFIRMED" for c in columns):
            raise ValueError("The confirmed list may contain only confirmed inputs")


def feature_invalid_masks(frame):
    values = frame[list(CANDIDATES)]
    lower_bounds = pd.Series({HOUR: 0, WEEKEND: 0, DISTANCE: 0, FREIGHT: 0, ITEM_COUNT: 1, WEIGHT: 0, VOLUME: 0})
    invalid = (values.lt(lower_bounds, axis=1) | ~np.isfinite(values)).fillna(False) & values.notna()
    invalid[HOUR] |= values[HOUR].notna() & ~values[HOUR].between(0, 23)
    invalid[WEEKEND] |= values[WEEKEND].notna() & ~values[WEEKEND].isin([0, 1])
    invalid[DISTANCE] |= values[DISTANCE].gt(np.pi * EARTH_RADIUS_KM)
    for name in (WEIGHT, VOLUME):
        invalid[name] |= values[name].eq(0)
    return invalid.fillna(False)


def validate_dataset(frame):
    if tuple(frame.columns) != (*METADATA, *CANDIDATES):
        raise ValueError("Feature dataset contains a missing, unexpected or forbidden column")
    unique_on(frame, [ORDER_ID], "feature dataset")
    if frame[list(METADATA)].isna().any().any() or not frame[TARGET].isin([0, 1]).all():
        raise ValueError("Feature dataset has an incomplete metadata column or invalid target")
    for column, dtype in CANDIDATE_TYPES.items():
        if not pd.api.types.is_dtype_equal(frame[column].dtype, dtype):
            raise ValueError(f"{column}: expected {dtype}, got {frame[column].dtype}")
    if frame[list(CONFIRMED)].isna().any().any() or feature_invalid_masks(frame).any().any():
        raise ValueError("Feature dataset has invalid feature values or missing confirmed features")


def validate_feature_policy(config):
    """Validate the approved research roles and the boundary on using Set B live."""
    validate_feature_sets(config["feature_sets"])
    policy = config["feature_set_policy"]
    confirmed, extended = policy["confirmed"], policy["extended"]
    if (confirmed["label"], confirmed["research_role"], confirmed["use_condition"]) != (
        "A", "control", "confirmed_inputs_as_of_order_purchase_timestamp",
    ):
        raise ValueError("DEC-044 requires Set A as the confirmed control")
    if (extended["label"], extended["research_role"], extended["use_condition"]) != (
        "B", "conditional_main_research", "snapshot_research_until_all_inputs_are_verified_as_of_cutoff",
    ) or extended["automatic_live_inference"] is not False:
        raise ValueError("DEC-044 requires conditional Set B without automatic live inference")
    comparison = config["comparison_policy"]
    shared = ("same_cohort", "same_temporal_split", "same_label_availability_rules", "same_evaluation_protocol")
    prohibited = ("drop_orders_for_missing_extended_features", "select_using_test_or_full_period_eda")
    if (comparison["design_task"] != "TASK 06" or any(comparison[key] is not True for key in shared)
            or any(comparison[key] is not False for key in prohibited)):
        raise ValueError("DEC-044 requires a shared TASK 06 protocol without selection on Test or per-set deletion")

