"""Source key, numeric and static ZIP preparation for the candidate dataset."""

import numpy as np
import pandas as pd

from src.data_processing.profile_raw_data import CUSTOMER, GEO, ITEM, ORDER, PRODUCT, SELLER, TABLES

ORDER_ID = "order_id"
ZIP = "zip_prefix"
DIMENSIONS = ("product_length_cm", "product_height_cm", "product_width_cm")
WEIGHT = "product_weight_g"
FREIGHT = "freight_value"
LAT = "latitude"
LON = "longitude"
KEYS = {
    ORDER: [ORDER_ID], ITEM: [ORDER_ID, "order_item_id"], PRODUCT: ["product_id"],
    CUSTOMER: ["customer_id"], SELLER: ["seller_id"],
}
GEO_COLUMNS = {
    "geolocation_zip_code_prefix": ZIP, "geolocation_state": "reference_state",
    "geolocation_lat": LAT, "geolocation_lng": LON,
}


def count(mask):
    return int(mask.sum())


def load_table(raw, table):
    frame = pd.read_csv(raw / TABLES[table][0], dtype="string", keep_default_na=False, na_values=[""])
    if table == ITEM:
        sequence = frame["order_item_id"]
        if not sequence.str.fullmatch(r"[1-9][0-9]*", na=False).all():
            raise ValueError("Order Items: order_item_id must be a positive canonical integer")
    return frame


def audit_duplicates(frame, keys, table, nonunique=False):
    key_ok = frame[keys].notna().all(axis=1) & frame[keys].ne("").fillna(False).all(axis=1)
    original_keys = frame.loc[key_ok, keys]
    distinct_rows = frame.drop_duplicates()
    distinct_keys = distinct_rows.loc[key_ok.loc[distinct_rows.index], keys]
    result = {
        "table": table, "key": "+".join(keys), "rows": len(frame),
        "distinct_keys": len(original_keys.drop_duplicates()),
        "missing_key_rows": count(~key_ok),
        "exact_duplicate_surplus": len(frame) - len(distinct_rows),
        "repeated_keys": len(original_keys.loc[original_keys.duplicated(keep=False)].drop_duplicates()),
        "key_surplus": count(original_keys.duplicated()),
        "same_key_different_content_keys": len(
            distinct_keys.loc[distinct_keys.duplicated(keep=False)].drop_duplicates()
        ),
        "action": "allow_repeated_lookup_keys" if nonunique else "deduplicate_exact_reject_conflicts",
    }
    if not nonunique and (not key_ok.all() or distinct_keys.duplicated().any()):
        raise ValueError(f"{table}: missing primary key or same key with conflicting contents")
    return distinct_rows.reset_index(drop=True), result


def normalize_zip(values):
    valid = values.str.fullmatch(r"[0-9]{1,5}", na=False)
    return values.where(valid).str.zfill(5)


def clean_measure(values, positive):
    """Preserve source missingness and separate nonphysical values from legitimate zero freight."""
    number = pd.to_numeric(values, errors="coerce").astype(float)
    invalid = (values.notna() & ~np.isfinite(number)) | number.lt(0) | (number.eq(0) & positive)
    return number.mask(invalid), invalid


def geographic_reference(raw_geo, distinct_geo, geo_policy):
    geo = distinct_geo[list(GEO_COLUMNS)].rename(columns=GEO_COLUMNS).copy()
    geo[ZIP] = normalize_zip(geo[ZIP])
    geo["reference_state"] = geo["reference_state"].str.upper()
    geo[[LAT, LON]] = geo[[LAT, LON]].apply(pd.to_numeric, errors="coerce").astype(float)
    mathematical = geo[LAT].between(-90, 90) & geo[LON].between(-180, 180)
    box = geo[LAT].between(*geo_policy["latitude_bounds"]) & geo[LON].between(*geo_policy["longitude_bounds"])
    state_ok = geo["reference_state"].str.fullmatch(r"[A-Z]{2}", na=False)
    has_zip = geo[ZIP].notna()
    valid = has_zip & mathematical & box
    state_counts = geo.loc[has_zip & state_ok].groupby(ZIP)["reference_state"].nunique()
    ambiguous = state_counts.index[state_counts.gt(1)]
    raw_zips = pd.Index(geo[ZIP].dropna().unique())
    # Use distinct coordinate pairs, so repeated submissions do not create implicit weights.
    pairs = geo.loc[valid, [ZIP, LAT, LON]].drop_duplicates()
    groups = pairs.groupby(ZIP, sort=True)[[LAT, LON]]
    baseline, mean = groups.median(), groups.mean()
    selected = geo.loc[valid & state_ok, [ZIP, LAT, LON, "reference_state"]].drop_duplicates()
    if geo_policy["withhold_conflicting_zip_state"]:
        selected = selected.loc[~selected[ZIP].isin(ambiguous)]
    states = selected.groupby(ZIP)["reference_state"].agg("min")
    points = selected[[ZIP, LAT, LON]].drop_duplicates().groupby(ZIP)[[LAT, LON]]
    candidate = getattr(points, geo_policy["representative"])().join(states).reset_index()
    baseline_delta = (baseline - mean).abs()
    raw_lat = pd.to_numeric(raw_geo["geolocation_lat"], errors="coerce").astype(float)
    raw_lon = pd.to_numeric(raw_geo["geolocation_lng"], errors="coerce").astype(float)
    raw_math = raw_lat.between(-90, 90) & raw_lon.between(-180, 180)
    raw_box = raw_lat.between(*geo_policy["latitude_bounds"]) & raw_lon.between(*geo_policy["longitude_bounds"])
    raw_match_zip = normalize_zip(raw_geo["geolocation_zip_code_prefix"])
    math_pair_counts = geo.loc[has_zip & mathematical, [ZIP, LAT, LON]].drop_duplicates().groupby(ZIP).size()
    audit = {
        "raw_rows": len(raw_geo), "raw_normalized_zips": len(raw_zips),
        "raw_zip_missing_or_invalid": count(raw_match_zip.isna()),
        "raw_mathematical_invalid_coordinates": count(~raw_math), "raw_zero_zero": count(raw_lat.eq(0) & raw_lon.eq(0)),
        "raw_outside_box_within_math": count(raw_math & ~raw_box),
        "exact_duplicates_removed": len(raw_geo) - len(distinct_geo),
        "distinct_rows_outside_box_within_math": count(mathematical & ~box),
        "distinct_screened_coordinate_pairs": len(pairs),
        "zips_with_multiple_mathematical_pairs": count(math_pair_counts.gt(1)),
        "zips_with_multiple_states": len(ambiguous),
        "distinct_screened_rows_at_ambiguous_zips": count(valid & geo[ZIP].isin(ambiguous)),
        "distinct_valid_location_rows_missing_or_invalid_state": count(valid & ~state_ok),
        "median_all_zip_count": len(baseline), "mean_all_zip_count": len(mean),
        "candidate_zip_count": len(candidate), "candidate_unresolved_zip_count": len(raw_zips) - len(candidate),
        "mean_vs_median_shifted_zips_gt_1e_8_deg": count(baseline_delta.max(axis=1).gt(1e-8)),
        "mean_vs_median_max_lat_delta_deg": baseline_delta[LAT].max(),
        "mean_vs_median_max_lon_delta_deg": baseline_delta[LON].max(),
    }
    return candidate, baseline, mean, raw_zips, audit

