"""Generate proposed split and CV membership, structured audits and Test Lock."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.data_processing.run_data_preparation import ROOT, file_digest
from src.feature_engineering.features import ORDER_ID, PURCHASE, TARGET
from .preprocessing import columns_for
from .selection_contract import FINAL_CONFIGURATIONS, selection_contract
from .split_audit import date_bounds, development_audits, draw_development, labels
from .temporal_split import effective_development, expanding_folds, nominal_split, ordered_keys, read_development

CONFIG = ROOT / "configs/experimental_protocol.json"
FEATURE = ROOT / "data/processed/feature_dataset.csv"
MANIFEST = ROOT / "results/feature_engineering/tables/feature_dataset_manifest.csv"
APPROVED_SHA = "8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4"
LOCAL = Path("data/splits")
RESULTS = Path("results/experimental_design")
TABLES = RESULTS / "tables"


def plan():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    columns_for(config, "A")
    columns_for(config, "B")
    approved = pd.read_csv(MANIFEST)
    digest = file_digest(FEATURE)
    if digest != APPROVED_SHA or len(approved) != 1 or approved.status.iloc[0] != "APPROVED":
        raise ValueError("Feature Dataset hash or approval does not match TASK 05")
    if approved.sha256.iloc[0] != digest or config["status"] != "APPROVED":
        raise ValueError("Expected approved Feature Dataset and approved protocol")
    keys = ordered_keys(FEATURE)
    if len(keys) != 96470:
        raise ValueError("Approved cohort size changed")
    nominal, audit = nominal_split(keys, config["split"]["percent"])
    dev = read_development(FEATURE, nominal)
    boundaries = audit.timestamp.tolist()
    delay = config["label_availability"]["primary_delay_days"]
    if (not config["label_availability"]["strict_before"] or delay != 0 or
            config["test_lock"]["status"] != "LOCKED"
            or config["test_lock"]["configuration_ids"] != list(FINAL_CONFIGURATIONS)
            or config["evaluation"]["refit_after_selection"] is not False
            or config["evaluation"]["calibration_after_selection"] is not False):
        raise ValueError("TASK 06 requires inclusive timestamp groups, strict purging, and locked Test")
    effective = effective_development(dev, boundaries, delay)
    train = effective.loc[effective.partition.eq("train") & effective.eligible]
    cv = config["cv"]
    summaries, membership, search, leakage = [], [], [], []
    for count in cv["alternatives"]:
        for ordinal, boundary, fit, val in expanding_folds(train, count, cv["initial_train_percent"], boundaries[0], delay):
            x, y = fit.loc[fit.eligible], val.loc[val.eligible]
            trained, scored = labels(x), labels(y)
            overlap = len(set(fit[ORDER_ID]) & set(val[ORDER_ID]))
            order_ok = fit[PURCHASE].max() < val[PURCHASE].min()
            maturity_ok = (x.order_delivered_customer_date.lt(boundary).all()
                           and y.order_delivered_customer_date.lt(boundaries[0]).all())
            classes_ok = all(row["late"] > 0 and row["on_time"] > 0 for row in (trained, scored))
            item = {
                "scheme_folds": count, "fold": ordinal, "validation_boundary": boundary,
                "tuning_freeze": boundaries[0], "nominal_train": len(fit), "effective_train": len(x),
                "purged_train": len(fit)-len(x), "nominal_validation": len(val), "effective_validation": len(y),
                "purged_validation": len(val)-len(y), "train_late": trained["late"],
                "train_on_time": trained["on_time"], "train_late_rate": trained["late_rate"],
                "validation_late": scored["late"], "validation_on_time": scored["on_time"],
                "validation_late_rate": scored["late_rate"], "train_from": x[PURCHASE].min(),
                "train_to": x[PURCHASE].max(), "validation_from": y[PURCHASE].min(),
                "validation_to": y[PURCHASE].max(), "overlap": overlap, "chronological": order_ok,
                "mature_labels": maturity_ok, "both_classes": classes_ok,
                "positive_floor_for_selection": scored["late"] >= cv["minimum_validation_positives"],
            }
            search.append(item)
            if count == cv["folds"]:
                if (overlap or not order_ok or not maturity_ok or not classes_ok or
                        not item["positive_floor_for_selection"]):
                    raise ValueError(f"Chosen CV fold {ordinal} did not pass design requirements")
                summaries.append(item)
                for name, chunk in (("train", fit), ("validation", val)):
                    membership.append(chunk[[ORDER_ID, PURCHASE, "eligible"]].assign(fold=ordinal, role=name))
                leakage.append({"fold": ordinal, "overlap": overlap, "outer_train_only": True,
                                "validation_before_holdout": bool(val[PURCHASE].max() < boundaries[0]),
                                "mature_train_before_fold_boundary": maturity_ok,
                                "mature_validation_before_tuning_freeze": bool(y.order_delivered_customer_date.lt(boundaries[0]).all()),
                                "both_classes_after_purging": classes_ok})
    if len(summaries) != cv["folds"]:
        raise ValueError("Chosen CV scheme was not evaluated")
    splits = pd.DataFrame([
        {"partition": name, "nominal_orders": len(frame), "nominal_share": len(frame)/len(nominal),
         **date_bounds(frame), "structural_unique_ids": frame[ORDER_ID].nunique()}
        for name in ("train", "validation", "test") for frame in [nominal.loc[nominal.partition.eq(name)]]
    ])
    distribution, coverage, months, sensitivity = development_audits(dev, effective, boundaries,
                                                                      config["label_availability"]["development_sensitivity_days"])
    if coverage.invalid.fillna(0).sum():
        raise ValueError("Invalid approved feature in a development partition")
    sets = [
        {"set": name, "role": config["model_input"][f"set_{name}"], "position": i,
         "feature": col, "common_split_purge_cv": True, "test_selection": False}
        for name, cols in config["feature_sets"].items() for i, col in enumerate(cols, 1)
    ]
    model_policy = {
        "status": config["status"], "test_lock": config["test_lock"],
        "preprocessing": config["preprocessing"], "models": config["models"], "tuning": config["tuning"],
        "class_weight": config["class_weight"], "evaluation": config["evaluation"],
    }
    files = {
        LOCAL / "nominal_membership.csv": nominal,
        LOCAL / "development_effective_membership.csv": effective[[ORDER_ID, PURCHASE, "partition", "eligible", "decision_boundary"]],
        LOCAL / "development_purged_membership.csv": effective.loc[~effective.eligible,
                                                                  [ORDER_ID, PURCHASE, "partition", "decision_boundary"]],
        LOCAL / "cv_membership.csv": pd.concat(membership, ignore_index=True),
        TABLES / "split_summary.csv": splits, TABLES / "split_boundary_audit.csv": audit,
        TABLES / "development_label_purge_summary.csv": distribution,
        TABLES / "development_feature_coverage.csv": coverage, TABLES / "development_monthly_audit.csv": months,
        TABLES / "label_delay_sensitivity.csv": sensitivity, TABLES / "cv_fold_summary.csv": pd.DataFrame(summaries),
        TABLES / "cv_alternatives.csv": pd.DataFrame(search), TABLES / "cv_leakage_audit.csv": pd.DataFrame(leakage),
        TABLES / "feature_set_protocol.csv": pd.DataFrame(sets),
        TABLES / "model_and_evaluation_protocol.json": model_policy,
        TABLES / "selection_manifest_schema.json": selection_contract(),
    }
    return config, digest, boundaries, files, splits, pd.DataFrame(summaries), distribution, sensitivity


def write_plan(output):
    config, digest, boundaries, files, splits, folds, distribution, sensitivity = plan()
    # Publish membership first and the manifest last. Never replace an existing release or access log.
    lock_path = output / LOCAL / "test_access_policy.json"
    if (output / LOCAL / "test_access_log.jsonl").exists() or (
        lock_path.exists() and json.loads(lock_path.read_text(encoding="utf-8")).get("status") != "LOCKED"
    ):
        raise ValueError("A Test release/access exists; regeneration must use a separate verification directory")
    if file_digest(FEATURE) != digest:
        raise ValueError("Feature Dataset changed during planning")
    for path, obj in files.items():
        dest = output / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.resolve() != dest:
            raise ValueError(f"Output cannot traverse links: {path}")
        if isinstance(obj, pd.DataFrame):
            obj.to_csv(dest, index=False, lineterminator="\n", date_format="%Y-%m-%d %H:%M:%S", float_format="%.12g")
        else:
            dest.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n", encoding="utf-8", newline="\n")
    figure = output / RESULTS / "figures/temporal_design.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    if figure.resolve() != figure:
        raise ValueError("Figure output cannot traverse links")
    previous_cache = os.environ.get("MPLCONFIGDIR")
    try:
        with TemporaryDirectory(prefix=".mpl-config-", dir=figure.parent) as cache:
            os.environ["MPLCONFIGDIR"] = cache
            draw_development(figure, splits, folds, distribution, sensitivity)
    finally:
        if previous_cache is None:
            os.environ.pop("MPLCONFIGDIR", None)
        else:
            os.environ["MPLCONFIGDIR"] = previous_cache
    config_hash = file_digest(CONFIG)
    nominal = files[LOCAL / "nominal_membership.csv"]
    test_bytes = nominal.loc[nominal.partition.eq("test")].to_csv(
        index=False, lineterminator="\n", date_format="%Y-%m-%d %H:%M:%S"
    ).encode("utf-8")
    manifest = {
        "status": "APPROVED", "feature_dataset_sha256": digest, "config_sha256": config_hash,
        "nominal_membership_sha256": file_digest(output / LOCAL / "nominal_membership.csv"),
        "test_membership_sha256": hashlib.sha256(test_bytes).hexdigest(),
        "test_start": str(boundaries[1]), "validation_start": str(boundaries[0]),
        "artifacts": {p.as_posix(): file_digest(output / p) for p in [*files, figure.relative_to(output)]},
    }
    manifest_json = json.dumps(manifest, indent=2)+"\n"
    for path, content in (
        (LOCAL / "split_manifest.json", manifest),
        (LOCAL / "test_access_policy.json", {
            "status": "LOCKED", "approval": None, "task10_approval": None, "scope_exception_approval": None,
            "selection_manifest_sha256": None, "configuration_ids": config["test_lock"]["configuration_ids"],
            "nominal_membership_sha256": manifest["nominal_membership_sha256"],
            "split_manifest_sha256": hashlib.sha256(manifest_json.encode("utf-8")).hexdigest(),
            "test_membership_sha256": manifest["test_membership_sha256"],
            "test_start": manifest["test_start"], "scope": "one_final_evaluation_after_approved_release",
        }),
    ):
        dest = output / path
        if dest.resolve() != dest:
            raise ValueError(f"Output cannot traverse links: {path}")
        dest.write_text(json.dumps(content, indent=2)+"\n", encoding="utf-8", newline="\n")
    print(json.dumps({"nominal": dict(zip(splits.partition, splits.nominal_orders, strict=True)),
                      "validation_start": str(boundaries[0]), "test_start": str(boundaries[1]),
                      "cv_folds": len(folds), "test": "LOCKED"}, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=ROOT)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output != ROOT and (output.parent != ROOT or not output.name.startswith(".task06-check-")):
        parser.error("Use repository root or a top-level .task06-check-* verification directory")
    try:
        write_plan(output)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        print(f"TASK 06 planning failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

