"""EXP-06 and EXP-08 on the approved chronological development prefix."""

import argparse
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from src.data_processing.run_data_preparation import file_digest
from src.feature_engineering.features import CANDIDATES, CONFIRMED, ORDER_ID, TARGET
from src.training.default_models import artifact, read_json, write_json, write_table
from src.training.train_baseline import EXPECTED_COUNTS, _membership_sha256
from .diagnostic_access import RECEIPT
from .evaluation import evaluate, select_threshold
from .final_test_evaluation import CONFIG, LOCKED_HASH, LOG, MANIFEST, OUTPUT, POLICY, utc
from .preprocessing import build_model, positive_probability
from .run_diagnostic_analysis import ANALYSIS
from .selection_review import csv_frame
from .test_guard import Partition, sealed_development_analysis
from .what_if import ANCHOR_LIMIT, MIN_CHANGE, PRODUCT, RELATIVE_MATCH, SCENARIOS, TRANSPORT, scenarios

DESTINATION = Path("results/ablation")
APPROVAL = Path("docs/task_reports/task_12/approval.json")
GROUPS = {"time": CONFIRMED, "transport": TRANSPORT, "product": PRODUCT}
REMOVED = {"AB-01": (), "AB-02": ("time",), "AB-03": ("transport",), "AB-04": ("product",),
           "AB-05": ("transport", "product")}
REUSE = {"AB-01": ("LR-B", "LR-B-before"), "AB-05": ("LR-A", "LR-A-before")}
RESULT = OUTPUT / "result_manifest.json"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def locked_state(root):
    """Verify approval and seals using metadata only, without Test rows or the diagnostic snapshot."""
    close = read_json(root / APPROVAL)
    policy, selection, diagnostic, result = (read_json(root / name) for name in (POLICY, MANIFEST, RECEIPT, RESULT))
    _require(close["status"] == "APPROVED" and close["closure"] == "CLOSED_LOCAL"
             and policy["status"] == result["status"] == "EVALUATED_LOCKED"
             and selection["status"] == "LOCKED"
             and diagnostic["access"] == "CLOSED" and diagnostic["status"] == "VERIFIED"
             and close["diagnostic_snapshot_sha256"] == diagnostic["snapshot_sha256"]
             and result["access_log_sha256"] == file_digest(root / LOG)
             and len((root / LOG).read_text(encoding="utf-8").splitlines()) == 1,
             "TASK 12 approval or Test/diagnostic seal differs")
    refs = {key: file_digest(root / path) for key, path in {
        "selection_manifest_sha256": MANIFEST, "result_manifest_sha256": RESULT,
        "test_policy_sha256": POLICY, "analysis_manifest_sha256": ANALYSIS, "diagnostic_manifest_sha256": RECEIPT,
    }.items()}
    _require(all(close[key] == sha for key, sha in refs.items())
             and refs["selection_manifest_sha256"] == LOCKED_HASH, "Approved seals differ")
    return refs


def _context(root):
    config = read_json(root / CONFIG)
    config_sha = file_digest(root / CONFIG)
    selection = read_json(root / MANIFEST)
    dev, split = sealed_development_analysis(root)
    _require(config_sha == selection["config_sha256"] == split["config_sha256"] and config["status"] == "APPROVED",
             "Development protocol differs")
    train = Partition("train", dev["train"])
    validation = Partition("holdout_selection", dev["validation"])
    identity = {"config_sha256": config_sha, "split_manifest_sha256": selection["split_manifest_sha256"],
                "feature_dataset_sha256": split["feature_dataset_sha256"],
                "development_effective_membership_sha256":
                    split["artifacts"]["data/splits/development_effective_membership.csv"]}
    for stage, data in (("train", train), ("validation", validation)):
        ids = data.rows[ORDER_ID].tolist()
        _require(len(ids) == len(set(ids)) and data.rows.index.equals(pd.RangeIndex(len(ids)))
                 and np.bincount(data.rows[TARGET], minlength=2).tolist() == EXPECTED_COUNTS[data.purpose],
                 f"Invalid Effective {stage}")
        identity[f"effective_{stage}_membership_sha256"] = _membership_sha256(ids)
    _require(not set(train.rows[ORDER_ID]).intersection(validation.rows[ORDER_ID]),
             "Development partitions overlap")
    return config, selection, train, validation, identity


def _features(removed):
    return tuple(f for f in CANDIDATES if all(f not in GROUPS[group] for group in removed))


def _assess(validation, scores):
    return {"fixed_0_5": evaluate(validation.rows[TARGET], scores, .5),
            "max_f1_development": select_threshold(validation, scores)}


def _reusable(root, selection, config, identity, train, validation, model_id, expected_id, features):
    record = selection["configurations"][model_id]
    source = root / record["source_manifest"]
    base = source.parent
    _require(record["source_candidate_id"] == expected_id
             and file_digest(source) == record["source_manifest_sha256"], f"{model_id} manifest differs")
    manifest = read_json(source)
    _require(manifest["algorithm"] == "logistic" and manifest["fit_partition"] == "effective_train"
             and manifest["validation_partition"] == "effective_validation" and manifest["fit_count"] == 1
             and manifest["features"] == list(features) and manifest["seed"] == config["seed"]
             and manifest["fit_rows"] == len(train.rows) and manifest["validation_rows"] == len(validation.rows)
             and manifest["preprocessing_contract"] == config["preprocessing"]["logistic"]
             and all(manifest.get(k) == v for k, v in identity.items()), f"{model_id} training contract differs")
    local = {}
    for role in ("model", "preprocessing", "threshold", "predictions", "metrics"):
        ref = manifest["artifacts"][role]
        path = base / ref["file"]
        _require(file_digest(path) == ref["sha256"] and path.stat().st_size == ref["bytes"],
                 f"{model_id} {role} archived hash differs")
        if role in ("model", "preprocessing", "threshold"):
            _require(record["artifacts"][role]["sha256"] == ref["sha256"]
                     and root / record["artifacts"][role]["file"] == path, f"{model_id} locked {role} differs")
        local[role] = path
    model = joblib.load(local["model"])
    preprocess = joblib.load(local["preprocessing"])
    declared = build_model(config, "logistic", record["feature_set"])
    _require(model.get_params() == manifest["hyperparameters"] == declared.named_steps["model"].get_params()
             and model.class_weight == manifest["class_weight"] == record["class_weight"]
             and joblib.hash(clone(preprocess)) == joblib.hash(declared.named_steps["preprocess"])
             and preprocess.feature_names_in_.tolist() == list(features)
             and preprocess.get_feature_names_out().tolist() == manifest["transformed_features"],
             f"{model_id} loaded preprocessing, model, or hyperparameters differ")
    pipeline = Pipeline([("preprocess", preprocess), ("model", model)])
    saved = csv_frame(local["predictions"])
    scores = saved["positive_probability"].to_numpy()
    computed = positive_probability(pipeline, validation.rows[list(features)])
    _require(np.array_equal(saved[ORDER_ID], validation.rows[ORDER_ID])
             and np.array_equal(saved[TARGET], validation.rows[TARGET])
             and np.allclose(scores, computed, rtol=0, atol=1e-14), f"{model_id} archived predictions differ")
    assessments = _assess(validation, scores)
    _require(assessments["max_f1_development"]["threshold"] == record["official_threshold"]
             and read_json(local["threshold"])["threshold"] == record["official_threshold"]
             and np.array_equal(scores >= .5, saved["predicted_at_0_5"])
             and np.array_equal(scores >= record["official_threshold"], saved["predicted_at_max_f1"]),
             f"{model_id} saved threshold evidence differs")
    return pipeline, scores, assessments, {**manifest["artifacts"], "source_manifest": record["source_manifest"]}


def _fit_subset(main, train, validation, features, workers):
    _require(train.purpose == "train" and validation.purpose == "holdout_selection"
             and all(name in main.named_steps["preprocess"].feature_names_in_ for name in features),
             "Ablation can fit only an approved feature subset on Effective Train")
    new = clone(main)
    prep = new.named_steps["preprocess"]
    transformers = []
    for label, transformer, columns in prep.transformers:
        kept = [column for column in columns if column in features]
        if kept:
            transformers.append((label, transformer, kept))
    prep.set_params(transformers=transformers)
    x, y = train.rows[list(features)], train.rows[TARGET]
    _require(y.nunique() == 2 and not x.isna().all().any(), "Effective Train inputs are incomplete")
    started = perf_counter()
    with threadpool_limits(limits=workers, user_api="blas"):
        new.fit(x, y)
    elapsed = perf_counter() - started
    _require(set(prep.get_feature_names_out()) == set(features)
             and new.named_steps["model"].get_params() == main.named_steps["model"].get_params(),
             "Ablation altered preprocessing scope or locked hyperparameters")
    return new, positive_probability(new, validation.rows[list(features)]), elapsed


def _figures(stage, ap, whatif):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, ax = plt.subplots(figsize=(8.2, 4.8), layout="constrained")
    colors = np.where(ap["delta_ap_vs_full"].ge(0), "#256b94", "#b85432")
    bars = ax.barh(ap["ablation"], ap["delta_ap_vs_full"], color=colors)
    ax.bar_label(bars, fmt="%+.4f", padding=4)
    ax.axvline(0, color="#555", linewidth=1)
    ax.margins(x=.23)
    ax.invert_yaxis()
    ax.set(xlabel="Δ AP so với AB-01", title="Ablation trên Effective Validation")
    fig.savefig(stage / "figures/delta_ap.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9.5, 6.0), layout="constrained")
    labels = {"distance": "Khoảng cách", "freight": "Phí vận chuyển", "transport": "Khoảng cách + phí",
              "basket_and_freight": "Giỏ hàng + phí", "hour": "Giờ đặt", "weekday_weekend": "Ngày trong tuần"}
    for position, (scenario, rows) in enumerate(whatif.groupby("scenario", sort=False)):
        for item in rows.itertuples():
            value = item.median_delta * 100
            low, high = item.p10_delta * 100, item.p90_delta * 100
            ax.errorbar(value, position + .13 * item.direction, xerr=[[value-low], [high-value]], fmt="o",
                        color="#256b94" if item.direction > 0 else "#b85432", capsize=3,
                        label=("Tăng" if item.direction > 0 else "Giảm") if position == 0 else None)
    ax.set_yticks(range(len(labels)), [labels[name] for name in whatif["scenario"].unique()])
    ax.invert_yaxis()
    ax.axvline(0, color="#555", linewidth=1)
    ax.legend()
    ax.set(xlabel="Thay đổi score (điểm phần trăm) · median và P10–P90",
           title="What-if với LR-B-before trên Effective Validation")
    fig.savefig(stage / "figures/what_if_score_changes.png", dpi=160)
    plt.close(fig)


def run(root, verify_only=False):
    state = locked_state(root)
    config, selection, train, validation, identity = _context(root)
    existing = {ab: _reusable(root, selection, config, identity, train, validation, *info, _features(REMOVED[ab]))
                for ab, info in REUSE.items()}
    main = existing["AB-01"][0]
    _require(main.named_steps["model"].get_params() == existing["AB-05"][0].named_steps["model"].get_params(),
             "AB-05 cannot reuse different hyperparameters")
    if verify_only:
        print(f"AB-01 and AB-05 equivalent; {len(train.rows)} Train and {len(validation.rows)} Validation verified.")
        return
    destination = root / DESTINATION
    if destination.exists():
        raise FileExistsError("EXP-06/08 already published")
    with TemporaryDirectory(prefix=".task13-", dir=destination.parent) as temp:
        stage = Path(temp) / "ablation"
        for path in ("tables", "figures", "private", "artifacts"):
            (stage / path).mkdir(parents=True)
        protocol = {"approval": "2026-12-10 TASK 13 student instruction", "decisions": ["DEC-058", "DEC-067"],
                    "phase": "development_only", "train_rows": len(train.rows), "validation_rows": len(validation.rows),
                    "groups": GROUPS, "configurations": {ab: _features(removed) for ab, removed in REMOVED.items()},
                    "hyperparameters": main.named_steps["model"].get_params(),
                    "preprocessing": config["preprocessing"]["logistic"], "seed": config["seed"],
                    "threshold_policies": ["0.5", "max_f1_development"], "what_if": {
                        "scenarios": SCENARIOS, "validation_anchor_limit": ANCHOR_LIMIT, "min_change": MIN_CHANGE,
                        "bounds": "Train complete cases P01–P99", "relative_distance_match": RELATIVE_MATCH,
                        "single_distance_match": "exact observed freight plus same item count and weight/volume quartiles",
                        "transport_context": "same item count and weight/volume quartiles",
                        "single_freight_match": "observed distance within max(5 km, 10%); same cart context",
                        "basket_match": "observed item count/weight/volume/freight tuple; distance within max(5 km, 10%)",
                        "calendar": "9h/19h same date or Monday/Saturday in same week; observed hour/weekend pairs",
                    }, **identity, **state}
        write_json(stage / "protocol.json", protocol)
        whatif_started = utc()
        detail, whatif, changes, bounds = scenarios(train, validation, main, config["seed"], existing["AB-01"][1])
        whatif_finished = utc()
        log, rows = [], []
        for ab, removed in REMOVED.items():
            started = utc()
            features = _features(removed)
            details = {"features": features, "removed_groups": removed, "started_utc": started}
            if ab in existing:
                _, scores, assessments, source = existing[ab]
                details.update({"source": "reused_verified", "candidate": REUSE[ab][1], "fit_count": 0,
                                "fit_seconds": 0., "source_artifacts": source})
            else:
                pipeline, scores, elapsed = _fit_subset(main, train, validation, features,
                                                        config["tuning"]["worker_threads_max"])
                assessments = _assess(validation, scores)
                joblib.dump(pipeline, stage / f"artifacts/{ab}.joblib", compress=3, protocol=5)
                details.update({"source": "fit_effective_train", "fit_count": 1, "fit_seconds": elapsed,
                                "pipeline": f"artifacts/{ab}.joblib",
                                "transformed_features": pipeline.named_steps["preprocess"].get_feature_names_out().tolist()})
            for mode, metrics in assessments.items():
                rows.append({"ablation": ab, "mode": mode, "features": len(features), "samples": len(scores),
                             "source": details["source"], **metrics})
            write_table(stage / f"private/{ab}_validation_scores.csv",
                        {ORDER_ID: validation.rows[ORDER_ID], TARGET: validation.rows[TARGET], "score": scores})
            log.append({"experiment": "EXP-06", "configuration": ab, "finished_utc": utc(), **details})
        metrics = pd.DataFrame(rows)
        selected = metrics.loc[metrics["mode"].eq("max_f1_development")].copy()
        selected["delta_ap_vs_full"] = selected["ap"] - selected.loc[selected["ablation"].eq("AB-01"), "ap"].iloc[0]
        ap = selected[["ablation", "features", "ap", "delta_ap_vs_full"]]
        write_table(stage / "tables/metrics.csv", metrics)
        write_table(stage / "tables/delta_ap.csv", ap)
        write_table(stage / "private/what_if_cases.csv", detail)
        write_table(stage / "tables/what_if_summary.csv", whatif)
        write_table(stage / "tables/what_if_input_changes.csv", changes)
        write_table(stage / "tables/what_if_train_bounds.csv", bounds.rename_axis("quantile").reset_index())
        log.append({"experiment": "EXP-08", "candidate": "LR-B-before", "fit_count": 0,
                    "scored_cases": len(detail), "started_utc": whatif_started, "finished_utc": whatif_finished})
        write_json(stage / "experiment_log.json", log)
        _figures(stage, ap, whatif)
        _require(locked_state(root) == state, "A locked manifest or access state changed")
        refs = []
        for path in sorted(stage.rglob("*")):
            if path.is_file():
                local = path.suffix == ".joblib" or path.relative_to(stage).parts[0] == "private"
                refs.append({**artifact(path, "local" if local else "aggregate"),
                             "file": (DESTINATION / path.relative_to(stage)).as_posix()})
        write_json(stage / "manifest.json", {"status": "PASS_PENDING_APPROVAL", "experiments": ["EXP-06", "EXP-08"],
                  "train_rows": len(train.rows), "validation_rows": len(validation.rows), "new_fits": 3,
                  "test_status": "EVALUATED_LOCKED", "diagnostic_access": "CLOSED", "selection": "LOCKED",
                  "what_if_cases": len(detail), **state, **identity, "artifacts": refs})
        # Copy into a normal workspace folder so publication inherits workspace access on Windows.
        publication = destination.parent / f"{stage.parent.name}-publish"
        copytree(stage, publication)
        publication.rename(destination)
    print(f"Published EXP-06 and EXP-08, including {len(detail)} What-if pairs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    run(Path.cwd(), parser.parse_args().verify_only)
