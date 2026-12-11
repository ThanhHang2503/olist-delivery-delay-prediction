"""Complete EA-02 through EA-04 from the sealed DEC-066 snapshot and saved scores."""

import json
from pathlib import Path

import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import ORDER_ID, STATUS, TARGET
from src.training.default_models import artifact, read_json, write_table
from src.training.tuning_plan import atomic_json
from .diagnostic_access import (
    ACCESS, ATTEMPT, AUTHORIZATION, EXTENDED, RECEIPT, SNAPSHOT, load_verified_snapshot,
)
from .error_analysis import MODELS, MONTH, distributions, relationships, subgroup_scores, train_groups
from .final_test_evaluation import MANIFEST
from .run_post_test_analysis import ERRORS, protected, saved_test
from .selection_review import csv_frame
from .test_guard import sealed_development_analysis

ANALYSIS = ERRORS / "analysis_manifest.json"
PREVIOUS = ACCESS / "pre_dec066_analysis_manifest.json"
PREVIOUS_HASH = "a3cd4dbb27e7ea0e52219b90b4e23398d2a28a591b57243d0f121b30d3aca5bc"
AUGUST = "2018-08"


def join_snapshot(cohort, snapshot):
    ids = cohort[ORDER_ID]
    if ids.duplicated().any() or snapshot[ORDER_ID].duplicated().any() or set(ids) != set(snapshot[ORDER_ID]):
        raise ValueError("Diagnostic snapshot and EXP-10 membership differ")
    if set(cohort.columns).intersection(snapshot.columns) != {ORDER_ID}:
        raise ValueError("Diagnostic snapshot overlaps archived cohort or score fields")
    joined = cohort.merge(snapshot, on=ORDER_ID, how="left", sort=False, validate="one_to_one")
    if not joined[list(cohort.columns)].equals(cohort):
        raise ValueError("Diagnostic join changed the EXP-10 cohort, labels, or predictions")
    return joined


def _previous_evidence(root):
    current, archived = root / ANALYSIS, root / PREVIOUS
    if not archived.exists():
        if file_digest(current) != PREVIOUS_HASH:
            raise ValueError("Original TASK 12 analysis manifest differs")
        with archived.open("xb") as target:
            target.write(current.read_bytes())
    if file_digest(archived) != PREVIOUS_HASH:
        raise ValueError("Archived TASK 12 manifest differs")
    previous = read_json(archived)
    for ref in previous["artifacts"]:
        path = root / ref["file"]
        if path.stat().st_size != ref["bytes"] or file_digest(path) != ref["sha256"]:
            raise ValueError(f"Existing TASK 12 evidence differs: {ref['file']}")
    return previous


def _fixed_bins(root, train):
    records = csv_frame(root / ERRORS / "tables/train_bins.csv").set_index("feature")
    bins = {name: (records.at[name, "method"], json.loads(records.at[name, "cutoffs_or_levels"]))
            for name in EXTENDED}
    fresh = train_groups(train)
    if any(bins[name] != fresh[name] for name in EXTENDED):
        raise ValueError("Archived Effective Train bins differ")
    return bins


def verify_subgroup_totals(rows, cohorts):
    grouped = pd.DataFrame(rows).groupby(["stage", "dimension", "model_id"])
    fields = ["samples", "late", "tn", "fp", "fn", "tp"]
    expected = set()
    for stage, data in cohorts.items():
        y = data[TARGET].astype(bool)
        for model in MODELS:
            p = data[f"pred_{model}"].astype(bool)
            totals = [len(data), y.sum(), (~y & ~p).sum(), (~y & p).sum(), (y & ~p).sum(), (y & p).sum()]
            for feature in EXTENDED:
                key = (stage, feature, model)
                expected.add(key)
                if key not in grouped.groups or grouped.get_group(key)[fields].sum().tolist() != totals:
                    raise ValueError(f"Diagnostic subgroup totals disagree for {key}")
    if set(grouped.groups) != expected:
        raise ValueError("Unexpected diagnostic subgroup scope")


def _tables(dev, test, bins):
    month = {str(name): group for name, group in test.groupby(MONTH)}
    august = month[AUGUST]
    other = test.loc[test[MONTH].ne(AUGUST)]
    partitions = {**dev, "test": test, "test_pre_august": other, "test_august": august}
    pairs = (("train", "validation"), ("train", "test"), ("validation", "test"),
             ("train", "test_august"), ("validation", "test_pre_august"),
             ("validation", "test_august"), ("test_pre_august", "test_august"))
    profile, drift, distribution = distributions(partitions, bins, features=EXTENDED, pairs=pairs)
    by_bin, association = relationships(partitions, bins, features=EXTENDED)
    monthly_bin, monthly_association = relationships(month, bins, features=EXTENDED)
    cohorts = {"test": test, **month}
    subgroups = [row for stage, data in cohorts.items()
                 for row in subgroup_scores(data, bins, stage, include_time=False)]
    verify_subgroup_totals(subgroups, cohorts)
    for table, name in ((distribution, "counts"), (by_bin, "labels")):
        frame = pd.DataFrame(table)
        totals = frame.groupby(["stage", "feature"])["samples"].sum()
        if len(totals) != len(partitions) * len(EXTENDED) or any(
                count != len(partitions[stage]) for (stage, _), count in totals.items()):
            raise ValueError(f"Diagnostic bin {name} do not cover the full cohort")
    if len(drift) != len(pairs) * len(EXTENDED) or any(row["status"] != "OBSERVED" for row in drift):
        raise ValueError("Diagnostic drift comparison is incomplete")
    return {
        "feature_profile": profile, "feature_drift": drift, "feature_bin_distribution": distribution,
        "relationship_by_bin": by_bin, "relationship_direction": association,
        "monthly_relationship_by_bin": monthly_bin, "monthly_relationship_direction": monthly_association,
        "subgroups_test": subgroups,
        "availability_scope": [{"feature": feature, "availability_at_purchase": STATUS[feature],
                                "test_source": "DEC-066 retrospective extract", "analysis_status": "OBSERVED"}
                               for feature in EXTENDED],
    }


def _figures(output, tables):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    labels = ("Khoảng cách", "Phí vận chuyển", "Số dòng hàng", "Trọng lượng", "Thể tích")
    filenames = ("dec066_drift.png", "dec066_relationship_shift.png", "dec066_august_recall.png")
    drift = pd.DataFrame(tables["feature_drift"])
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5), sharex=True, layout="constrained")
    for ax, scope, title in zip(axes, ("test", "test_august"), ("Toàn Test", "Tháng 8/2018"), strict=True):
        rows = drift.loc[drift["reference"].eq("validation") & drift["compared"].eq(scope)].set_index("feature")
        ax.barh(labels, rows.loc[list(EXTENDED), "psi"], color="#256b94")
        ax.invert_yaxis()
        ax.set(title=f"Effective Validation → {title}", xlabel="PSI theo bin Effective Train")
    fig.savefig(output / filenames[0], dpi=150)
    plt.close(fig)

    associations = pd.DataFrame(tables["relationship_direction"])
    fig, ax = plt.subplots(figsize=(9, 4.8), layout="constrained")
    stages = ["train", "validation", "test_pre_august", "test_august"]
    for feature, label in zip(EXTENDED, labels, strict=True):
        rows = associations.loc[associations["feature"].eq(feature)].set_index("stage")
        ax.plot(rows.loc[stages, "spearman_nonmissing"].to_numpy(), "o-", label=label)
    ax.axhline(0, color="#6d7781", linestyle="--", linewidth=1)
    ax.set_xticks(range(len(stages)), ["Eff. Train", "Eff. Validation", "Test trước tháng 8", "Test tháng 8"])
    ax.set(ylabel="Spearman với nhãn trễ", title="Liên hệ đơn biến trên các mẫu có giá trị")
    ax.legend(ncols=2)
    fig.savefig(output / filenames[1], dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(13, 7.5), sharey=True, layout="constrained")
    subgroup = pd.DataFrame(tables["subgroups_test"])
    august = subgroup.loc[subgroup["stage"].eq(AUGUST) & subgroup["late"].gt(0)]
    for ax, feature, label in zip(axes.flat, EXTENDED, labels):
        rows = august.loc[august["dimension"].eq(feature)]
        wide = rows.pivot(index="bin", columns="model_id", values="recall")
        bin_order = sorted(wide.index, key=lambda name: float(name[1:].split(",", 1)[0]) if name != "missing" else float("inf"))
        wide = wide.loc[bin_order]
        wide[list(MODELS)].plot.bar(ax=ax, width=.75, color=["#b85432", "#256b94"], legend=False)
        late = rows.drop_duplicates("bin").set_index("bin")["late"]
        ax.set_xticks(range(len(wide)), [f"{name}\n({late[name]} trễ)" for name in wide.index],
                      rotation=27, ha="right", fontsize=8)
        ax.set(title=label, xlabel="", ylim=(0, 1), ylabel="Recall")
    axes.flat[0].legend()
    axes.flat[-1].set_axis_off()
    fig.suptitle("Recall tháng 8/2018 · ngưỡng chính thức · số đơn trễ theo bin")
    fig.savefig(output / filenames[2], dpi=150)
    plt.close(fig)
    return [output / name for name in filenames]


def main():
    root = Path.cwd()
    previous = _previous_evidence(root)
    protected_before = protected(root)
    snapshot = load_verified_snapshot(root)
    test = join_snapshot(saved_test(root, read_json(root / MANIFEST)), snapshot)
    dev, _ = sealed_development_analysis(root)
    bins = _fixed_bins(root, dev["train"])
    tables = _tables(dev, test, bins)
    paths = []
    for name, rows in tables.items():
        path = root / ERRORS / "tables" / f"dec066_{name}.csv"
        write_table(path, rows)
        paths.append(path)
    paths.extend(_figures(root / ERRORS / "figures", tables))
    paths.extend(root / path for path in (PREVIOUS, AUTHORIZATION, ATTEMPT, RECEIPT, SNAPSHOT))
    added = [{**artifact(path, "local" if path == root / SNAPSHOT else "aggregate"),
              "file": path.relative_to(root).as_posix()} for path in paths]
    if protected(root) != protected_before:
        raise ValueError("Official EXP-10 evidence changed during diagnostic analysis")
    atomic_json(root / ANALYSIS, {
        **previous, "status": "PASS_PENDING_APPROVAL", "blocked": {},
        "test_sources": "Archived EXP-10 cohort and predictions plus closed DEC-066 feature snapshot",
        "completed_under_dec066": ["EA-02", "EA-03", "EA-04"],
        "prior_analysis_manifest_sha256": PREVIOUS_HASH,
        "diagnostic_access": {"decision": "DEC-066", "state": "CLOSED", "option": read_json(root / RECEIPT)["option"],
                              "receipt": RECEIPT.as_posix(), "snapshot_visibility": "local"},
        "artifacts": previous["artifacts"] + added,
    })
    print(f"Completed 3 diagnostic analyses; {len(added)} references verified; Test remains EVALUATED_LOCKED.")


if __name__ == "__main__":
    main()
