"""Reproduce the approved TASK 05 dataset from the three approved TASK 04 tables."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.data_processing.clean_data import LAT, LON, ORDER_ID, ZIP, normalize_zip
from src.data_processing.preparation_schema import GEO_SCHEMA, ITEM_SCHEMA, ORDER_SCHEMA
from src.data_processing.run_data_preparation import GEO_PATH, ITEM_PATH, MANIFEST_PATH, ORDER_PATH, ROOT, file_digest

from .feature_audit import make_audits
from .features import (
    EARTH_RADIUS_KM, PURCHASE, TARGET, make_feature_dataset, order_distances, validate_feature_policy,
)

DEFAULT_CONFIG = ROOT / "configs/feature_engineering.json"
TABLES = Path("results/feature_engineering/tables")
FEATURE_PATH = Path("data/processed/feature_dataset.csv")
FEATURE_MANIFEST = TABLES / "feature_dataset_manifest.csv"
APPROVED_MANIFEST_SHA256 = "70d832779e6c52bd165a5c3100cc3a30706cf0bae0e8c2b9455738b183a5e902"
EXPECTED_INPUTS = {
    ORDER_PATH: (96470, ORDER_SCHEMA, "400a654ba8a384530a7c48708f38c297eff7694fa3814dbdd4b796995daa29de"),
    ITEM_PATH: (110189, ITEM_SCHEMA, "d5eee1855d8599013806011a894c1d5f8193d29e4a23a5d653421247ede5fd42"),
    GEO_PATH: (19003, GEO_SCHEMA, "a45e76fe2589ef8447145066ac4ce09e92410c1555c8ec755161a589d4eea8bc"),
}


def config_for_run(file):
    config = json.loads(file.read_text(encoding="utf-8"))
    if (config["status"], config["prediction_cutoff"], config["earth_radius_km"],
        config["require_all_seller_distances"]) != ("APPROVED", PURCHASE, EARTH_RADIUS_KM, True):
        raise ValueError("Invalid approval status, prediction cutoff, Haversine radius or coordinate completeness policy")
    if config["distance_method"] != "maximum":
        raise ValueError("DEC-042 requires maximum Haversine for the approved feature")
    validate_feature_policy(config)
    return config


def approved_inputs():
    manifest = ROOT / MANIFEST_PATH
    if file_digest(manifest) != APPROVED_MANIFEST_SHA256:
        raise ValueError("TASK 04 approved manifest SHA-256 does not match")
    rows = pd.read_csv(manifest)
    if len(rows) != len(EXPECTED_INPUTS) or set(rows.file) != {path.as_posix() for path in EXPECTED_INPUTS}:
        raise ValueError("TASK 04 approved manifest must describe the three expected input tables")
    info = rows.set_index("file")
    verified = {}
    for path, (count, schema, digest) in EXPECTED_INPUTS.items():
        row = info.loc[path.as_posix()]
        source = ROOT / path
        actual_hash = file_digest(source)
        if (row.status != "APPROVED" or row.target_rule != "calendar_date" or row.rows != count
                or row.columns != len(schema) or row.bytes != source.stat().st_size
                or row.sha256 != digest or actual_hash != digest):
            raise ValueError(f"TASK 04 input failed approval/schema/SHA-256 checks: {path.as_posix()}")
        verified[path.as_posix()] = digest
    return verified


def read_approved(name):
    count, schema, _ = EXPECTED_INPUTS[name]
    dtypes = {c: d[0] for c, d in schema.items() if d[0] != "datetime64[ns]"}
    df = pd.read_csv(ROOT / name, dtype=dtypes, keep_default_na=False, na_values=[""])
    if len(df) != count or tuple(df.columns) != tuple(schema):
        raise ValueError(f"Approved CSV schema/row count mismatch in {name.as_posix()}")
    return df


def build(config):
    orders, items, reference = (read_approved(name) for name in (ORDER_PATH, ITEM_PATH, GEO_PATH))
    if not orders[TARGET].isin([0, 1]).all() or orders[TARGET].sum() != 6534:
        raise ValueError("The approved binary target count changed")
    if (reference[ZIP].isna().any() or not normalize_zip(reference[ZIP]).equals(reference[ZIP])
            or not reference[LAT].between(-90, 90).all() or not reference[LON].between(-180, 180).all()):
        raise ValueError("Approved ZIP reference contains invalid keys or coordinates")
    distances = order_distances(orders, items, reference)
    dataset = make_feature_dataset(orders, distances, config["distance_method"])
    if dataset[ORDER_ID].tolist() != orders[ORDER_ID].tolist() or dataset[TARGET].sum() != 6534:
        raise ValueError("The feature dataset did not preserve the approved cohort or target")
    return dataset, make_audits(dataset, orders, items, distances, config)


def write_results(output, dataset, audits, config, config_file, config_hash, inputs):
    files = {FEATURE_PATH: dataset, **{TABLES / f"{name}.csv": table for name, table in audits.items()}}
    for relative in [*files, FEATURE_MANIFEST]:
        dest = output / relative
        if dest.resolve() != dest:
            raise ValueError(f"Output cannot pass through an alias or symlink: {relative}")
    with TemporaryDirectory(prefix=".feature-build-", dir=output) as work:
        temp = Path(work)
        for relative, table in files.items():
            path = temp / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            table.to_csv(path, index=False, encoding="utf-8", lineterminator="\n", float_format="%.15g")
        feature_csv = temp / FEATURE_PATH
        content = {
            "file": FEATURE_PATH.as_posix(), "rows": len(dataset), "columns": len(dataset.columns),
            "bytes": feature_csv.stat().st_size, "sha256": file_digest(feature_csv),
            "pipeline_version": "task05-feature-pipeline-1", "configuration_version": config["version"],
            "config_sha256": config_hash, "status": config["status"], "distance_method": config["distance_method"],
            "prediction_cutoff": config["prediction_cutoff"], "task04_manifest_sha256": APPROVED_MANIFEST_SHA256,
            "clean_orders_sha256": inputs[ORDER_PATH.as_posix()], "order_item_support_sha256": inputs[ITEM_PATH.as_posix()],
            "zip_reference_sha256": inputs[GEO_PATH.as_posix()],
        }
        pd.DataFrame([content]).to_csv(temp / FEATURE_MANIFEST, index=False, lineterminator="\n")
        if approved_inputs() != inputs or file_digest(config_file) != config_hash:
            raise ValueError("An approved input or the configuration changed before publishing")
        for path in [*files, FEATURE_MANIFEST]:
            dest = output / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            (temp / path).replace(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-root", type=Path, default=ROOT)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output != ROOT and (output.parent != ROOT or not output.name.startswith(".task05-check-")):
        parser.error("use the repository root or a top-level .task05-check-* validation directory")
    try:
        config_hash = file_digest(args.config)
        config = config_for_run(args.config)
        inputs = approved_inputs()
        dataset, audits = build(config)
        output.mkdir(exist_ok=True)
        write_results(output, dataset, audits, config, args.config, config_hash, inputs)
        print(json.dumps({
            "status": config["status"], "orders": len(dataset), "late": int(dataset[TARGET].sum()),
            "candidate_features": len(config["feature_sets"]["extended"]),
            "confirmed_features": len(config["feature_sets"]["confirmed"]), "audit_tables": len(audits),
        }, sort_keys=True))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        print(f"Feature engineering failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

