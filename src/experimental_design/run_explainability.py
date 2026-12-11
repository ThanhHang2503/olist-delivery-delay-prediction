"""EX-01–EX-04 on the already-fitted LR-B-before pipeline and sealed development prefix."""

from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import CANDIDATES, ORDER_ID, STATUS, TARGET
from src.training.default_models import artifact, read_json, write_json, write_table
from .logistic_explanation import explain_log_odds
from .run_ablation import DESTINATION as ABLATION, _context, _require, locked_state
from .selection_review import csv_frame

DESTINATION = Path("results/explainability")
APPROVAL = Path("docs/task_reports/task_13/approval.json")
REPEATS = 30
LABELS = dict(zip(CANDIDATES, ("Giờ đặt", "Cuối tuần", "Khoảng cách", "Phí vận chuyển",
                               "Số dòng hàng", "Trọng lượng", "Thể tích"), strict=True))


def verified_main(root, selection, identity):
    entry = selection["configurations"]["LR-B"]
    source = root / entry["source_manifest"]
    _require(selection["main_model_id"] == "LR-B" and entry["source_candidate_id"] == "LR-B-before"
             and tuple(entry["features"]) == CANDIDATES
             and file_digest(source) == entry["source_manifest_sha256"], "Locked main model differs")
    manifest = read_json(source)
    _require(all(manifest.get(key) == value for key, value in identity.items()), "LR-B development provenance differs")
    paths = {}
    for role in ("model", "preprocessing", "threshold", "predictions"):
        ref = manifest["artifacts"][role]
        path = source.parent / ref["file"]
        _require(file_digest(path) == ref["sha256"] and path.stat().st_size == ref["bytes"],
                 f"LR-B archived {role} hash differs")
        if role in entry["artifacts"]:
            _require((root / entry["artifacts"][role]["file"]) == path
                     and entry["artifacts"][role]["sha256"] == ref["sha256"], f"Locked {role} differs")
        paths[role] = path
    threshold = read_json(paths["threshold"])["threshold"]
    _require(0 < threshold < 1 and threshold == entry["official_threshold"], "Official threshold differs")
    model = joblib.load(paths["model"])
    prep = joblib.load(paths["preprocessing"])
    _require(model.get_params() == manifest["hyperparameters"]
             and prep.feature_names_in_.tolist() == list(CANDIDATES)
             and prep.get_feature_names_out().tolist() == manifest["transformed_features"], "LR-B pipeline differs")
    return Pipeline([("preprocess", prep), ("model", model)]), threshold, paths, source


def coefficient_table(pipeline, explanations):
    prep = pipeline.named_steps["preprocess"]
    model = pipeline.named_steps["model"]
    names = prep.get_feature_names_out().tolist()
    rows = {}
    for group, transformer, columns in prep.transformers_:
        if group == "numeric_scaled":
            intercepts = transformer.named_steps["scale"].mean_
            scales = transformer.named_steps["scale"].scale_
            medians = transformer.named_steps["impute"].statistics_
        elif group == "unscaled":
            intercepts, scales = np.zeros(len(columns)), np.ones(len(columns))
            medians = transformer.statistics_
        else:
            continue
        for field, center, scale, median in zip(columns, intercepts, scales, medians, strict=True):
            coefficient = model.coef_[0, names.index(field)]
            rows[field] = {"feature": field, "availability": STATUS[field], "coefficient": coefficient,
                           "abs_coefficient": abs(coefficient), "odds_multiplier_per_transform_unit": np.exp(coefficient),
                           "train_median_imputation": median, "train_center_used": center, "train_scale_used": scale,
                           "scaled": group == "numeric_scaled", "raw_unit_coefficient": coefficient / scale}
    frame = pd.DataFrame([rows[name] for name in names])
    frame["rank_abs_coefficient"] = frame["abs_coefficient"].rank(method="min", ascending=False).astype(int)
    coefficient_ranks = frame.set_index("feature")["rank_abs_coefficient"]
    global_rows = []
    for stage, result in explanations.items():
        absolute = result.contributions.abs().mean(axis=0)
        ranks = absolute.rank(method="min", ascending=False).astype(int)
        for feature in names:
            global_rows.append({"stage": stage, "feature": feature, "samples": len(result.score),
                                "mean_abs_log_odds_contribution": absolute[feature],
                                "mean_signed_log_odds_contribution": result.contributions[feature].mean(),
                                "rank_mean_abs_contribution": ranks[feature],
                                "rank_abs_coefficient": coefficient_ranks[feature]})
    return frame, pd.DataFrame(global_rows)


def _permutation(pipeline, x, y, baseline, seed):
    with threadpool_limits(limits=1, user_api="blas"):
        result = permutation_importance(pipeline, x, y, scoring="average_precision", n_repeats=REPEATS,
                                        random_state=seed, n_jobs=1)
    summary = pd.DataFrame({"feature": x.columns, "n": len(x), "repeats": REPEATS, "seed": seed,
                            "baseline_ap": baseline, "mean_ap_decrease": result.importances_mean,
                            "std_ap_decrease_ddof_0": result.importances_std})
    summary["rank_mean_ap_decrease"] = summary["mean_ap_decrease"].rank(method="min", ascending=False).astype(int)
    detail = pd.DataFrame(result.importances.T, columns=x.columns).rename_axis("zero_based_repeat")
    detail = detail.reset_index().melt(id_vars="zero_based_repeat", var_name="feature", value_name="ap_decrease")
    detail["permuted_ap"] = baseline - detail["ap_decrease"]
    return summary.sort_values("rank_mean_ap_decrease"), detail


def _cases(frame, explanation, threshold):
    y = frame[TARGET].eq(1)
    p = explanation.score.ge(threshold)
    gap = explanation.score.sub(threshold).abs()
    selected = {}
    for category, mask in (("TP", y & p), ("TN", ~y & ~p), ("FP", ~y & p), ("FN", y & ~p)):
        selected[category] = gap.loc[mask].idxmin()
    missing = frame[list(CANDIDATES)].isna().any(axis=1) & ~frame.index.isin(selected.values())
    if missing.any():
        selected["IMPUTED"] = gap.loc[missing].idxmin()
    summaries, details = [], []
    for case, i in selected.items():
        contribution = explanation.contributions.loc[i]
        top = contribution.abs().idxmax()
        summaries.append({"case": case, "observed_delayed": int(y[i]), "flagged_at_official_threshold": bool(p[i]),
                          "score": explanation.score[i], "threshold": threshold,
                          "intercept": explanation.intercept, "sum_contributions": contribution.sum(),
                          "log_odds": explanation.log_odds[i], "dominant_feature": top,
                          "dominant_contribution": contribution[top]})
        for feature, value in contribution.items():
            raw = frame.loc[i, feature]
            details.append({"case": case, ORDER_ID: frame.loc[i, ORDER_ID], "feature": feature,
                            "raw_value": raw, "was_imputed": pd.isna(raw),
                            "transformed_value": explanation.transformed.at[i, feature], "contribution_log_odds": value})
    return pd.DataFrame(summaries), pd.DataFrame(details)


def _figures(output, coefficients, global_importance, permutation, cases):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.7), layout="constrained")
    for ax, table, field, xlabel, title in (
        (axes[0], coefficients, "coefficient", "Hệ số trên thang sau preprocessing", "Hệ số có dấu"),
        (axes[1], global_importance.query("stage == 'effective_validation'"), "mean_abs_log_odds_contribution",
         "Trung bình |đóng góp log-odds|", "Effective Validation"),
    ):
        rows = table.assign(order=table[field].abs()).sort_values("order")
        ax.barh(rows["feature"].map(LABELS), rows[field], color=np.where(rows[field].ge(0), "#256b94", "#ae583f"))
        ax.axvline(0, color="#666", linewidth=.7)
        ax.set(xlabel=xlabel, title=title)
    fig.savefig(output / "coefficients_and_contributions.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.2, 4.6), layout="constrained")
    rows = permutation.iloc[::-1]
    ax.errorbar(rows["mean_ap_decrease"], rows["feature"].map(LABELS),
                xerr=rows["std_ap_decrease_ddof_0"], fmt="o", color="#256b94", capsize=3)
    ax.axvline(0, color="#666", linewidth=.7)
    ax.set(xlabel="Mức giảm AP trung bình ± 1 độ lệch chuẩn",
           title="Permutation importance · Effective Validation · 30 lượt mỗi biến")
    fig.savefig(output / "permutation_importance.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.4), sharex=True, layout="constrained")
    for ax, name in zip(axes, ("FP", "FN"), strict=True):
        rows = cases.loc[cases["case"].eq(name)]
        values = rows["contribution_log_odds"]
        ax.barh(rows["feature"].map(LABELS), values, color=np.where(values.ge(0), "#256b94", "#ae583f"))
        ax.axvline(0, color="#666", linewidth=.7)
        ax.set(xlabel="Đóng góp vào log-odds", title=f"Ví dụ {name} gần ngưỡng trên Validation")
    fig.savefig(output / "local_contributions.png", dpi=160)
    plt.close(fig)


def run(root):
    state = locked_state(root)
    approval = read_json(root / APPROVAL)
    _require(approval["status"] == "APPROVED" and approval["closure"] == "CLOSED_LOCAL"
             and all(approval[key] == value for key, value in state.items())
             and approval["ablation_manifest_sha256"] == file_digest(root / ABLATION / "manifest.json"),
             "TASK 13 approval or seals differ")
    destination = root / DESTINATION
    if destination.exists():
        raise FileExistsError("TASK 14 calculations already published")
    config, selection, train, validation, identity = _context(root)
    pipeline, threshold, archived, source = verified_main(root, selection, identity)
    x = validation.rows[list(CANDIDATES)]
    y = validation.rows[TARGET]
    explanations = {"effective_train": explain_log_odds(pipeline, train.rows[list(CANDIDATES)]),
                    "effective_validation": explain_log_odds(pipeline, x)}
    explanation = explanations["effective_validation"]
    evidence = csv_frame(archived["predictions"])
    _require(np.array_equal(validation.rows[ORDER_ID], evidence[ORDER_ID])
             and np.array_equal(y, evidence[TARGET])
             and np.allclose(explanation.score, evidence["positive_probability"], rtol=0, atol=1e-14),
             "Validation explanation differs from archived LR-B predictions")
    coefficients, global_importance = coefficient_table(pipeline, explanations)
    baseline = float(average_precision_score(y, pipeline.predict_proba(x)[:, 1]))
    permutation, repeats = _permutation(pipeline, x, y, baseline, config["seed"])
    summary, details = _cases(validation.rows, explanation, threshold)
    with TemporaryDirectory(prefix=".task14-", dir=destination.parent) as scratch:
        stage = Path(scratch) / "explainability"
        for directory in ("tables", "private", "figures"):
            (stage / directory).mkdir(parents=True)
        for name, data in {"coefficients": coefficients, "global_importance": global_importance,
                           "permutation_importance": permutation, "permutation_repeats": repeats,
                           "local_cases": summary}.items():
            write_table(stage / "tables" / f"{name}.csv", data)
        write_table(stage / "private" / "case_contributions.csv", details)
        _figures(stage / "figures", coefficients, global_importance, permutation, details)
        _require(locked_state(root) == state, "Locked provenance differs after explanation")
        refs = [{**artifact(path, "local" if path.parent.name == "private" else "aggregate"),
                 "file": (DESTINATION / path.relative_to(stage)).as_posix()} for path in sorted(stage.rglob("*")) if path.is_file()]
        source_files = [source, *archived.values(), root / APPROVAL,
                        root / "src/experimental_design/logistic_explanation.py", Path(__file__).resolve()]
        write_json(stage / "manifest.json", {
            **state, **identity, "task": "TASK 14", "decision": "DEC-068", "status": "CALCULATIONS_VERIFIED",
            "analyses": ["EX-01", "EX-02", "EX-03", "EX-04"], "candidate": "LR-B-before",
            "approved_threshold": threshold, "seed": config["seed"], "permutation_repeats_per_feature": REPEATS,
            "permutation_metric": "average_precision", "validation_ap": baseline, "intercept": explanation.intercept,
            "intercept_score_at_zero_transformed_features": float(expit(explanation.intercept)),
            "train_rows": len(train.rows), "validation_rows": len(validation.rows),
            "max_abs_score_reconstruction_error": float(np.max(np.abs(explanation.score - pipeline.predict_proba(x)[:, 1]))),
            "source_files": [{**artifact(p, "local" if p.suffix == ".joblib" or p == archived["predictions"] else "aggregate"),
                              "file": p.relative_to(root).as_posix()} for p in source_files],
            "ablation_manifest_sha256": approval["ablation_manifest_sha256"], "artifacts": refs,
        })
        publication = destination.parent / f"{stage.parent.name}-publish"
        copytree(stage, publication)
        publication.rename(destination)
    print(f"Published EX-01–EX-04, {len(summary)} local cases and {len(repeats)} permutations.")


if __name__ == "__main__":
    run(Path.cwd())
