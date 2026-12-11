"""Build and validate a local TASK 04 candidate from the locked Olist CSVs."""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.eda.data import approved_hashes, haversine_km, unique_on

from .build_target import ACTUAL, ESTIMATE, PURCHASE, RULES, cohort_and_labels, inspect_times
from .clean_data import (
    CUSTOMER, FREIGHT, GEO, ITEM, KEYS, LAT, LON, ORDER, ORDER_ID, PRODUCT, SELLER, ZIP,
    audit_duplicates, count, geographic_reference, load_table,
)
from .integrate_data import SUPPORT_COLUMNS, integrate
from .preparation_audit import (
    chronology_summary, distribution_comparison, funnel_summary, missing_and_feature_coverage,
    quality_comparison, target_summary,
)
from .preparation_schema import GEO_SCHEMA, ITEM_SCHEMA, ORDER_SCHEMA, record_column_roles

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw_data"
SOURCE_MANIFEST = ROOT / "results/data_profile/dataset_manifest.csv"
SOURCE_MANIFEST_SHA256 = "8b258c8b190cbed5002a54556f6c2be31a62389d83dcec027fa173911215e2a0"
DEFAULT_CONFIG = ROOT / "configs/data_preparation.json"
TABLES_DIR = Path("results/data_preparation/tables")
ORDER_PATH = Path("data/processed/clean_orders.csv")
ITEM_PATH = Path("data/interim/order_item_support.csv")
GEO_PATH = Path("data/interim/zip_reference.csv")
MANIFEST_PATH = TABLES_DIR / "clean_dataset_manifest.csv"


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def configuration(file):
    config = json.loads(file.read_text(encoding="utf-8"))
    if (config["status"], config["prediction_cutoff"], config["timezone"]) != (
        "PROPOSED", PURCHASE, "as_recorded_without_conversion"
    ) or config["target_rule"] not in RULES:
        raise ValueError("Expected a candidate configuration using the locked prediction cutoff and time convention")
    geo = config["geo"]
    if geo["representative"] not in ("mean", "median"):
        raise ValueError("ZIP representative must be mean or median")
    for key, limit in (("latitude_bounds", 90), ("longitude_bounds", 180)):
        low, high = geo[key]
        if not -limit <= low < high <= limit:
            raise ValueError(f"Invalid {key}")
    if any(type(geo[key]) is not bool for key in ("withhold_conflicting_zip_state", "require_owner_state_match")):
        raise ValueError("ZIP screening switches must be JSON booleans")
    if not geo["withhold_conflicting_zip_state"] and geo["require_owner_state_match"]:
        raise ValueError("State matching requires a single state for each reference ZIP")
    return config


def check_locked_sources():
    if file_digest(SOURCE_MANIFEST) != SOURCE_MANIFEST_SHA256:
        raise ValueError("The approved TASK 02 Data Manifest does not match its locked SHA-256")
    return approved_hashes(RAW, SOURCE_MANIFEST)


def outlier_summary(orders, items, eligibility, measure_audit, geo_metrics):
    eligible_items = items[ORDER_ID].isin(orders.loc[eligibility, ORDER_ID])
    rows = [{
        "field": name, "check": check, "grain": "item", "denominator": len(items), "affected": count(mask),
        "affected_orders": items.loc[mask, ORDER_ID].nunique(), "affected_candidate_items": count(mask & eligible_items),
        "classification_or_action": action,
    } for name, check, mask, action in measure_audit]
    for field in ("item_count", FREIGHT, "order_weight_g", "order_volume_cm3"):
        values = orders[field]
        q1, q3 = values.quantile([0.25, 0.75])
        upper = q3 + 1.5 * (q3 - q1)
        large = values.gt(upper).fillna(False)
        rows.append({
            "field": field, "check": "above_eda_style_upper_iqr_fence_on_clean_values", "grain": "order",
            "denominator": count(values.notna()), "affected": count(large), "affected_orders": count(large),
            "affected_candidate_orders": count(eligibility & large),
            "upper_fence": upper, "maximum_observed": values.max(),
            "classification_or_action": "rare_keep_for_audit_only_no_fit_or_clipping",
        })
    for check, action in (
        ("raw_mathematical_invalid_coordinates", "exclude_reference_physical_domain_error"),
        ("raw_zero_zero", "exclude_reference_if_outside_geographic_screen"),
        ("raw_outside_box_within_math", "flag_implausible_for_Brazil_exclude_reference_only"),
    ):
        rows.append({
            "field": "coordinate_pair", "check": check, "grain": "raw_geolocation",
            "denominator": geo_metrics["raw_rows"], "affected": geo_metrics[check], "classification_or_action": action,
        })
    rows.append({
        "field": "seller_customer_distance_km", "check": "task03_descriptive_only_no_distance_exported",
        "grain": "order", "denominator": len(orders), "affected": None,
        "classification_or_action": "distance_and_multi_seller_rule_deferred_to_task05",
    })
    return pd.DataFrame(rows)


def build(config):
    raw_geo = load_table(RAW, GEO)
    distinct_geo, audit_geo = audit_duplicates(raw_geo, ["geolocation_zip_code_prefix"], GEO, nonunique=True)
    ref, baseline, mean, raw_zips, geo_metrics = geographic_reference(raw_geo, distinct_geo, config["geo"])
    del raw_geo, distinct_geo
    unique_on(ref, [ZIP], "Normalized Geolocation")
    shift = pd.Series(haversine_km(baseline[LAT], baseline[LON], mean[LAT], mean[LON]))
    geo_metrics.update({
        "mean_vs_median_haversine_median_km": shift.median(),
        "mean_vs_median_haversine_p95_km": shift.quantile(.95),
        "mean_vs_median_haversine_max_km": shift.max(),
    })
    sources, dup = {}, {}
    for table, key in KEYS.items():
        sources[table], dup[table] = audit_duplicates(load_table(RAW, table), key, table)
    customer = sources[CUSTOMER]["customer_unique_id"].dropna()
    repeated_customers = customer.value_counts().gt(1)
    special = [{
        "table": CUSTOMER, "key": "customer_unique_id", "rows": len(sources[CUSTOMER]),
        "distinct_keys": len(repeated_customers), "repeated_keys": count(repeated_customers),
        "missing_key_rows": len(sources[CUSTOMER]) - len(customer),
        "key_surplus": len(customer) - len(repeated_customers), "action": "allow_repeat_customers",
    }, {
        "table": ITEM, "key": ORDER_ID, "rows": len(sources[ITEM]),
        "distinct_keys": sources[ITEM][ORDER_ID].nunique(),
        "repeated_keys": int(sources[ITEM][ORDER_ID].value_counts().gt(1).sum()),
        "key_surplus": len(sources[ITEM]) - sources[ITEM][ORDER_ID].nunique(),
        "action": "allow_multiple_keyed_item_rows_per_order",
    }]
    orders, missing, malformed, comps, comparable = inspect_times(sources[ORDER])
    data = integrate(orders, sources[ITEM], sources[PRODUCT], sources[CUSTOMER], sources[SELLER],
                     ref, baseline, raw_zips, config["geo"])
    orders, items, joins, owner_geo, measure_audit = data
    orders, stages, label_flags, eda = cohort_and_labels(orders, comps, config["target_rule"])
    eligibility = stages["valid_label_chronology"]
    geo_metrics.update(owner_geo)
    geo_metrics.update({
        "all_orders_task03_style_complete_geo_inputs": count(orders.eda_geo_inputs_complete),
        "all_orders_candidate_complete_geo_inputs": count(orders.candidate_geo_inputs_complete),
        "candidate_label_orders_task03_style_complete_geo_inputs": count(eligibility & orders.eda_geo_inputs_complete),
        "candidate_label_orders_candidate_complete_geo_inputs": count(eligibility & orders.candidate_geo_inputs_complete),
        "orders_candidate_geo_lost_vs_task03_style": count(orders.eda_geo_inputs_complete &
                                                           ~orders.candidate_geo_inputs_complete),
    })
    clean = orders.loc[eligibility, list(ORDER_SCHEMA)].sort_values([PURCHASE, ORDER_ID])
    support = items.loc[items[ORDER_ID].isin(clean[ORDER_ID]), SUPPORT_COLUMNS].copy()
    support["order_item_id"] = support["order_item_id"].astype("int64")
    support = support.sort_values([ORDER_ID, "order_item_id"])
    ref = ref[list(GEO_SCHEMA)].sort_values(ZIP)
    unique_on(clean, [ORDER_ID], "Candidate clean orders")
    unique_on(support, [ORDER_ID, "order_item_id"], "Candidate supporting item rows")
    labels = clean["is_delayed"]
    if not labels.isin([0, 1]).all() or not orders.loc[~eligibility, "is_delayed"].isna().all() or clean.empty:
        raise ValueError("Candidate supervised cohort has invalid labels, or labels exist outside the candidate cohort")
    if not clean[[PURCHASE, ACTUAL, ESTIMATE]].notna().all().all():
        raise ValueError("Candidate supervised cohort has missing required timestamps")
    if clean["item_count"].notna().sum() != support[ORDER_ID].nunique():
        raise ValueError("Item coverage does not reconcile with supporting item keys")
    if not clean[FREIGHT].dropna().ge(0).all() or not clean[["order_weight_g", "order_volume_cm3"]].stack().gt(0).all():
        raise ValueError("Invalid shipping or physical measures remain in candidate exports")
    output = {ORDER_PATH: clean, ITEM_PATH: support, GEO_PATH: ref}
    roles = []
    for path, schema in ((ORDER_PATH, ORDER_SCHEMA), (ITEM_PATH, ITEM_SCHEMA), (GEO_PATH, GEO_SCHEMA)):
        roles.extend(record_column_roles(path.as_posix(), output[path], schema))
    missing_audit, coverage = missing_and_feature_coverage(orders, items, missing, eda, eligibility, label_flags)
    evidence = {
        "duplicate_audit": pd.DataFrame([*dup.values(), audit_geo, *special]),
        "missing_value_audit": missing_audit,
        "chronology_audit": chronology_summary(missing, malformed, comps, comparable, eda, eligibility),
        "outlier_audit": outlier_summary(orders, items, eligibility, measure_audit, geo_metrics),
        "geolocation_audit": pd.DataFrame(geo_metrics.items(), columns=["check", "value"]),
        "join_audit": joins, "cohort_funnel": funnel_summary(stages, eda, eligibility, label_flags),
        "target_summary": target_summary(orders, eda, eligibility, label_flags, comps, config["target_rule"]),
        "before_after_quality": quality_comparison(orders, eda, eligibility, label_flags, comps, dup[ORDER], coverage),
        "feature_coverage": coverage, "column_roles": pd.DataFrame(roles),
        "selection_bias_by_group": distribution_comparison(orders, eda, eligibility, label_flags, comps),
    }
    return output, {TABLES_DIR / f"{name}.csv": table for name, table in evidence.items()}


def write_candidate(output_root, config_file, config, config_sha256, source_hashes, datasets, evidence):
    paths = [*datasets, *evidence, MANIFEST_PATH]
    for relative in paths:
        destination = output_root / relative
        if destination.resolve() != destination:
            raise ValueError(f"Output must not pass through an alias or link: {relative}")
    with TemporaryDirectory(prefix=".data-preparation-", dir=output_root) as temp:
        staged = Path(temp)
        rows = []
        for path, frame in {**datasets, **evidence}.items():
            file = staged / path
            file.parent.mkdir(parents=True, exist_ok=True)
            frame.to_csv(file, index=False, encoding="utf-8", lineterminator="\n", float_format="%.15g",
                         date_format="%Y-%m-%d %H:%M:%S")
            if path in datasets:
                rows.append({
                    "file": path.as_posix(), "rows": len(frame), "columns": len(frame.columns),
                    "bytes": file.stat().st_size, "sha256": file_digest(file),
                    "pipeline_version": config["pipeline_version"], "status": config["status"],
                    "target_rule": config["target_rule"], "raw_source_version": 2,
                    "raw_manifest_sha256": SOURCE_MANIFEST_SHA256, "config_sha256": config_sha256,
                })
        pd.DataFrame(rows).to_csv(staged / MANIFEST_PATH, index=False, lineterminator="\n")
        if source_hashes != check_locked_sources():
            raise ValueError("Locked Olist input hashes changed before publication")
        if file_digest(config_file) != config_sha256:
            raise ValueError("Candidate configuration changed before publication")
        for path in paths:
            destination = output_root / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            (staged / path).replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-root", type=Path, default=ROOT,
                        help="Repository root or a separate validation directory under the repository")
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output != ROOT and (output.parent != ROOT or not output.name.startswith(".task04-check-")):
        parser.error("use the repository root or a top-level .task04-check-* validation directory")
    try:
        config_sha256 = file_digest(args.config)
        config = configuration(args.config)
        before = check_locked_sources()
        datasets, evidence = build(config)
        output.mkdir(exist_ok=True)
        write_candidate(output, args.config, config, config_sha256, before, datasets, evidence)
        clean = datasets[ORDER_PATH]
        print(json.dumps({
            "status": config["status"], "orders": len(clean), "late": int(clean.is_delayed.sum()),
            "item_rows": len(datasets[ITEM_PATH]), "zip_rows": len(datasets[GEO_PATH]),
            "audits": len(evidence), "raw_sha256_verified": len(before),
        }, sort_keys=True))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        print(f"Data preparation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

