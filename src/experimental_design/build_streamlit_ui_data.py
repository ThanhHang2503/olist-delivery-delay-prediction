"""Build aggregate UI inputs and a feature-only Random pool from development."""

import io
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import CANDIDATES, HOUR, ORDER_ID, STATUS, TARGET, WEEKEND, feature_invalid_masks
from src.streamlit_core.model import MODEL_ID, load_predictor, verified_bytes
from src.streamlit_core.ui_data import GROUPS, MANIFEST, POOL, TABLES
from src.training.default_models import artifact, read_json, write_table
from src.training.tuning_plan import atomic_json
from .error_analysis import apply_groups, train_groups
from .run_ablation import _context, locked_state

APPROVAL = Path("docs/task_reports/task_15/approval.json")
CORE = Path("results/streamlit_core/manifest.json")
SOURCE_MANIFESTS = (
    "results/final_test/result_manifest.json", "results/error_analysis/analysis_manifest.json",
    "results/ablation/manifest.json", "results/explainability/manifest.json",
)
BINS = "results/error_analysis/tables/train_bins.csv"
# Display cutoffs only. The archived training quartiles remain the source for all other features.
UI_CUTOFFS = {
    "seller_customer_distance_km": [200, 450, 800],
    "freight_value": [14, 17, 24],
    "order_weight_g": [300, 800, 2100],
    "order_volume_cm3": [3000, 7700, 20000],
}


def _display_group(feature, label):
    if label == "missing":
        return "Thiếu"
    if feature == HOUR:
        return f"{int(label):02d}:00"
    if feature == WEEKEND:
        return "Cuối tuần" if label == "1" else "Ngày thường"
    return label.replace("(-inf, ", "≤ ").rstrip("]") if label.startswith("(-inf, ") else label


def validation_results(root, selection, validation, identity):
    record = selection["configurations"]["LR-B"]
    path = Path(record["source_manifest"])
    source = json.loads(verified_bytes(root, path, record["source_manifest_sha256"]))
    if (record["source_candidate_id"] != MODEL_ID or source["validation_partition"] != "effective_validation"
            or source["fit_partition"] != "effective_train"
            or any(source.get(key) != value for key, value in identity.items())):
        raise ValueError("Archived prediction provenance differs from the locked Validation cohort")
    model = load_predictor(root)
    threshold = model.threshold
    ref = source["artifacts"]["predictions"]
    predictions_path = path.parent / ref["file"]
    raw = validation[list(CANDIDATES)]
    if (root / predictions_path).exists():
        saved = pd.read_csv(io.BytesIO(verified_bytes(root, predictions_path, ref["sha256"], ref["bytes"])),
                            float_precision="round_trip")
        if not (np.array_equal(saved[ORDER_ID], validation[ORDER_ID])
                and np.array_equal(saved[TARGET], validation[TARGET])):
            raise ValueError("Archived Validation prediction membership or labels differ")
        scores = saved["positive_probability"].to_numpy()
        flags = saved["predicted_at_max_f1"].to_numpy()
        evidence = {"kind": "archived_validation_predictions", "file": predictions_path.as_posix(),
                    "sha256": ref["sha256"], "source_manifest_sha256": record["source_manifest_sha256"]}
    else:
        scores = model.pipeline.predict_proba(raw)[:, 1]
        flags = scores >= threshold
        evidence = {"kind": "locked_pipeline_inference", "source_manifest_sha256": record["source_manifest_sha256"]}
    if not (np.isfinite(scores).all() and ((0 <= scores) & (scores <= 1)).all()
            and np.array_equal(flags, scores >= threshold)):
        raise ValueError("Validation scores or locked flags are inconsistent")
    # Apply only each fitted imputer for binning. This preserves km, BRL, grams and cm³.
    prep = model.pipeline.named_steps["preprocess"]
    filled = pd.DataFrame(index=raw.index)
    for name, transformer, columns in prep.transformers_:
        if name == "numeric_scaled":
            filled[columns] = transformer.named_steps["impute"].transform(raw[columns])
        elif name == "unscaled":
            filled[columns] = transformer.transform(raw[columns])
    filled = filled[list(CANDIDATES)]
    if filled.isna().any().any() or feature_invalid_masks(filled).any().any():
        raise ValueError("Fitted imputation produced invalid original-unit features")
    tp = int(np.count_nonzero(flags & validation[TARGET].eq(1)))
    return filled, raw.isna(), pd.DataFrame({TARGET: validation[TARGET], "flagged": flags, "score": scores}), {
        **evidence, "candidate": MODEL_ID, "threshold": threshold, "flagged": int(flags.sum()), "true_positive": tp,
        "mean_score": float(scores.mean()), "group_input": "fitted_imputation_in_original_units",
        "model_sha256": record["artifacts"]["model"]["sha256"],
        "preprocessing_sha256": record["artifacts"]["preprocessing"]["sha256"],
    }


def build_groups(filled, missing, outcomes, bins):
    labeled = pd.DataFrame({name: apply_groups(filled[name], bins[name]) for name in CANDIDATES})
    output = []
    for names in [*((name,) for name in CANDIDATES), *combinations(CANDIDATES, 2)]:
        stats = outcomes.assign(imputed=missing[list(names)].any(axis=1), tp=outcomes["flagged"] & outcomes[TARGET].eq(1))
        groups = stats.groupby([labeled[name] for name in names], sort=True).agg(
            n=(TARGET, "size"), late=(TARGET, "sum"), flagged=("flagged", "sum"),
            tp=("tp", "sum"), score_sum=("score", "sum"), imputed=("imputed", "sum"),
        )
        if (groups["n"].sum() != len(outcomes) or groups["late"].sum() != outcomes[TARGET].sum()
                or groups["flagged"].sum() != outcomes["flagged"].sum()
                or groups["tp"].sum() != stats["tp"].sum() or groups["imputed"].sum() != stats["imputed"].sum()
                or not np.isclose(groups["score_sum"].sum(), outcomes["score"].sum(), rtol=0, atol=1e-10)):
            raise ValueError("Grouped Validation totals differ from the cohort")
        for index, (group, row) in enumerate(groups.sort_index().iterrows()):
            labels = (group,) if len(names) == 1 else group
            label_x = _display_group(names[0], labels[0])
            label_y = _display_group(names[1], labels[1]) if len(names) == 2 else ""
            output.append({"feature_x": names[0], "feature_y": names[1] if len(names) == 2 else "",
                           "group_key": str(index), "group_x": label_x, "group_y": label_y,
                           **{key: int(row[key]) for key in ("n", "late", "flagged", "tp", "imputed")},
                           "late_rate": row.late / row.n, "prediction_rate": row.flagged / row.n,
                           "score_sum": row.score_sum, "mean_score": row.score_sum / row.n})
    return pd.DataFrame(output)


def run(root):
    approval, state = read_json(root / APPROVAL), locked_state(root)
    if (approval["closure"] != "CLOSED_LOCAL" or approval["streamlit_core_manifest_sha256"] != file_digest(root / CORE)
            or any(approval[key] != val for key, val in state.items())):
        raise ValueError("TASK 15 approval or locked state differs")
    records = {row["file"]: row for path in SOURCE_MANIFESTS for row in read_json(root / path)["artifacts"]}
    refs = {file: records[file] for file in (*TABLES.values(), BINS)}
    for file, row in refs.items():
        if row["visibility"] != "aggregate" or file_digest(root / file) != row["sha256"]:
            raise ValueError(f"Archived aggregate failed verification: {file}")
    _, selection, train, validation, identity = _context(root)
    prior = pd.read_csv(root / BINS)
    bins = {r.feature: (r.method, json.loads(r.cutoffs_or_levels)) for r in prior.itertuples()}
    if bins != train_groups(train.rows):
        raise ValueError("Train bins differ from the approved bins")
    display_bins = {**bins, **{name: ("quartiles", cutoffs) for name, cutoffs in UI_CUTOFFS.items()}}
    filled, missing, outcomes, evidence = validation_results(root, selection, validation.rows, identity)
    sensitivity = pd.read_csv(root / TABLES["sensitivity"], float_precision="round_trip")
    official = sensitivity.loc[sensitivity.model_id.eq("LR-B") & sensitivity.scenario.eq("locked")].iloc[0]
    if ((len(outcomes), int(outcomes[TARGET].sum()), evidence["flagged"], evidence["true_positive"], evidence["threshold"])
            != (official.samples, official.late, official.tp + official.fp, official.tp, official.threshold)):
        raise ValueError("Validation predictions differ from the archived official confusion counts")
    groups = build_groups(filled, missing, outcomes, display_bins)
    pool = train.rows[list(CANDIDATES)].dropna()
    if pool.empty or feature_invalid_masks(pool).any().any():
        raise ValueError("Random pool contains invalid complete cases")
    for name in (GROUPS, POOL):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
    write_table(root / GROUPS, groups)
    write_table(root / POOL, pool)
    refs[GROUPS.as_posix()] = {**artifact(root / GROUPS), "file": GROUPS.as_posix()}
    refs[POOL.as_posix()] = {**artifact(root / POOL, "local"), "file": POOL.as_posix()}
    split = pd.read_csv(root / "results/experimental_design/tables/split_summary.csv")
    orders = int(split["nominal_orders"].sum())
    # Cohort positives are available from the approved data-preparation summary.
    label_table = pd.read_csv(root / "results/data_preparation/tables/target_summary.csv")
    cohort = label_table.loc[label_table["scope"].eq("task04_candidate_cohort")].iloc[0]
    if cohort["target_rule_selected"] != "calendar_date" or int(cohort["labeled_orders"]) != orders:
        raise ValueError("UI cohort differs from the locked target summary")
    positives = int(cohort["late_b"])
    atomic_json(root / MANIFEST, {
        "cohort": {"orders": orders, "late": positives, "features": len(CANDIDATES),
                   "algorithms": 4, "feature_status": STATUS},
        "development": {"train_rows": len(train.rows), "validation_rows": len(validation.rows),
                        "validation_late": int(validation.rows[TARGET].sum()), "random_pool_rows": len(pool),
                        "group_combinations": 28, "group_rows": len(groups)},
        "tables": refs, "locks": state, "identity": identity, "validation_predictions": evidence,
        "group_bins": {"source": BINS, "overrides": UI_CUTOFFS, "closed": "right"},
    })
    print(f"Verified {len(groups)} aggregate bins and {len(pool)} complete Effective Train feature tuples.")


if __name__ == "__main__":
    run(Path.cwd())
