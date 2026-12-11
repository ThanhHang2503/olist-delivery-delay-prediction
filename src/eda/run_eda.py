"""Run TASK 03 descriptive EDA without exporting orders or official labels."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.eda.analysis import run_analysis
from src.eda.data import approved_hashes, build_order_frame

ROOT = Path(__file__).resolve().parents[2]


def validate_totals(frame, tables, profile_dir):
    observed = pd.read_csv(profile_dir / "target_availability.csv", dtype=str).set_index("check")["count"]
    for key, value in (
        ("status:delivered", frame["order_status"].eq("delivered").sum()),
        ("both_target_timestamps_parseable", frame["both_parsed"].sum()),
        ("both_target_timestamps_parseable_in_delivered", frame["eligible"].sum()),
        ("at_least_one_chronology_flag", frame["chronology"].sum()),
    ):
        if int(observed[key]) != int(value):
            raise ValueError(f"Runtime result disagrees with accepted TASK 02 evidence for {key}")
    overview = tables["overview_rules"].query("scope == 'all_orders'").set_index("rule")
    goal = [
        len(frame), int(frame["eligible"].sum()),
        int(overview.at["A_timestamp", "late_orders"]), int(overview.at["B_calendar", "late_orders"]),
    ]
    fields = ["total_orders", "labeled_orders", "late_a", "late_b"]
    parts = [
        tables["time_geography_rates"].groupby("analysis")[fields].sum(),
        tables["feature_group_rates"].query("scope == 'all_periods'").groupby("feature")[fields].sum(),
        tables["combined_rates"].groupby("analysis")[fields].sum(),
        tables["order_status"][fields].sum().to_frame().T,
    ]
    for part in parts:
        if not part.eq(goal, axis="columns").all().all():
            raise ValueError("An EDA partition does not reconcile with unique orders and neither label rule")
    switches = int(overview.iloc[0]["flips"])
    if switches != (goal[2] - goal[3]):
        raise ValueError("Label switch count does not reconcile with the difference between rules")
    return goal, switches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data/raw_data")
    parser.add_argument("--manifest", type=Path, default=ROOT / "results/data_profile/dataset_manifest.csv")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "results/eda")
    args = parser.parse_args()
    raw, manifest, output = args.raw_dir.resolve(), args.manifest.resolve(), args.out_dir.resolve()
    try:
        if output.is_relative_to(raw) or output.is_relative_to(manifest.parent):
            raise ValueError("EDA output directory must be outside raw data and approved TASK 02 profile outputs")
        before = approved_hashes(raw, manifest)
        frame, audit, sellers = build_order_frame(raw)
        tables = run_analysis(frame, sellers)
        overview, switches = validate_totals(frame, tables, manifest.parent)
        tables = {"join_audit": audit, **tables}
        directory = output / "tables"
        directory.mkdir(parents=True, exist_ok=True)
        for name, data in tables.items():
            data.to_csv(directory / f"{name}.csv", index=False, encoding="utf-8",
                        lineterminator="\n", float_format="%.8g")
        with TemporaryDirectory(prefix=".mpl-config-", dir=output) as config:
            os.environ["MPLCONFIGDIR"] = config
            from src.eda.plots import FIGURES, plot_all

            plot_all(tables, output / "figures")
        if approved_hashes(raw, manifest) != before:
            raise ValueError("Raw data changed while running TASK 03")
        print(json.dumps({
            "orders": overview[0], "labeled_orders": overview[1], "late_a": overview[2],
            "late_b": overview[3], "label_switches": switches, "tables": len(tables),
            "figures": len(FIGURES), "raw_sha256_unchanged": len(before),
        }, sort_keys=True))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"TASK 03 EDA failed: {error}\n")


if __name__ == "__main__":
    main()
