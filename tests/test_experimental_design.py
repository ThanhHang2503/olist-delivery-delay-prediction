"""TASK 06 fixtures only. Never fit on the Olist Feature Dataset."""

import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.evaluation import evaluate, select_threshold
from src.experimental_design.model_selection import select_models
from src.experimental_design.selection_contract import FINAL_CONFIGURATIONS, IDENTITY_HASHES
from src.experimental_design.preprocessing import (build_model, columns_for, fit_training, positive_probability,
                                                    trial_schedule, xy)
from src.experimental_design.test_guard import Partition, development_partition, final_test_partition
from src.experimental_design.temporal_split import available, expanding_folds, nominal_split, ordered_keys
from src.feature_engineering.features import ACTUAL, CANDIDATES, METADATA, ORDER_ID, PURCHASE, TARGET


def fixture():
    frame = pd.DataFrame({
        ORDER_ID: [f"o{i:02d}" for i in range(40)], PURCHASE: pd.date_range("2020-01-01", periods=40),
        TARGET: [0, 1] * 20,
    })
    frame[ACTUAL] = frame[PURCHASE] + pd.Timedelta(days=1)
    for i, name in enumerate(CANDIDATES):
        frame[name] = (np.arange(40) % (2 if i == 1 else 20)) + (0 if i < 3 else 1)
    return frame[[*METADATA, *CANDIDATES]]


class TemporalTests(unittest.TestCase):
    def test_ratio_and_no_timestamp_split(self):
        frame = fixture()
        keys, _ = nominal_split(frame[[ORDER_ID, PURCHASE]], [70, 15, 15])
        self.assertEqual(keys.partition.value_counts().to_dict(), {"train": 28, "validation": 6, "test": 6})
        frame.loc[27, PURCHASE] = frame.loc[28, PURCHASE]
        keys, audit = nominal_split(frame[[ORDER_ID, PURCHASE]], [70, 15, 15])
        self.assertEqual(keys.partition.iloc[27:29].tolist(), ["validation", "validation"])
        self.assertEqual(audit.iloc[0].move_to_later_partition, 1)
        self.assertTrue(keys.groupby(PURCHASE).partition.nunique().eq(1).all())
        self.assertEqual(keys[ORDER_ID].nunique(), 40)
        with self.assertRaisesRegex(ValueError, "70/15/15"):
            nominal_split(frame[[ORDER_ID, PURCHASE]], [60, 20, 20])

    def test_duplicate_ids_are_rejected(self):
        with TemporaryDirectory() as folder:
            file = Path(folder) / "duplicate.csv"
            frame = fixture()
            frame.loc[1, ORDER_ID] = frame.loc[0, ORDER_ID]
            frame.to_csv(file, index=False)
            with self.assertRaisesRegex(ValueError, "unique"):
                ordered_keys(file)

    def test_strict_label_boundary_and_delay(self):
        frame = fixture().iloc[:4].copy()
        time = frame[PURCHASE].iloc[3]
        self.assertEqual(available(frame, time).tolist(), [True, True, False, False])
        self.assertEqual(available(frame, time, 1).tolist(), [True, False, False, False])

    def test_cv_is_expanding_purged_limited_to_outer_train(self):
        data = fixture()
        outer = data.iloc[:28]
        seen = set()
        for _, boundary, fit, val in expanding_folds(outer, 4, 40, data[PURCHASE].iloc[28]):
            self.assertTrue(seen.issubset(set(fit[ORDER_ID])))
            seen = set(fit[ORDER_ID])
            self.assertFalse(seen & set(val[ORDER_ID]))
            self.assertTrue(set(val[ORDER_ID]).issubset(set(outer[ORDER_ID])))
            self.assertLess(fit[PURCHASE].max(), val[PURCHASE].min())
            self.assertTrue(fit.loc[fit.eligible, ACTUAL].lt(boundary).all())
            self.assertFalse(fit.iloc[-1].eligible)
            self.assertTrue(val.loc[val.eligible, ACTUAL].lt(data[PURCHASE].iloc[28]).all())


class FactoryTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path("configs/experimental_protocol.json").read_text(encoding="utf-8"))

    def test_allowlists_and_metadata_rejection(self):
        p = Partition("train", fixture())
        for name, expected in (("A", CANDIDATES[:2]), ("B", CANDIDATES)):
            self.assertEqual(columns_for(self.config, name), tuple(expected))
            self.assertEqual(xy(p, self.config, name)[0].columns.tolist(), list(expected))
        self.config["feature_sets"]["A"].append(ACTUAL)
        with self.assertRaises(ValueError):
            columns_for(self.config, "A")

    def test_median_scaler_only_use_training_and_binary_stays_binary(self):
        train = fixture().iloc[:24].copy()
        train.loc[0, "freight_value"] = np.nan
        validation = fixture().iloc[24:].copy()
        validation["freight_value"] = 10000.
        val = Partition("holdout_selection", validation)
        estimator = fit_training(build_model(self.config, "logistic", "B"), Partition("train", train), self.config, "B")
        processor = estimator.named_steps["preprocess"]
        median = processor.named_transformers_["numeric_scaled"].named_steps["impute"]
        columns = dict((name, cols) for name, _, cols in processor.transformers_)
        self.assertAlmostEqual(median.statistics_[columns["numeric_scaled"].index("freight_value")],
                               train.freight_value.median())
        transformed = processor.transform(xy(val, self.config, "B")[0])
        self.assertEqual(set(transformed[:, -1]), {0., 1.})
        for role in ("holdout_selection", "cv_score", "final_evaluation"):
            with self.assertRaises(PermissionError):
                fit_training(estimator, Partition(role, validation), self.config, "B")

    def test_all_factories_weight_modes_and_baseline_on_fixture(self):
        data = fixture().copy()
        data.loc[3, TARGET] = 0
        train = Partition("cv_train", data)
        for alg in self.config["models"]:
            for set_name in ("A", "B"):
                if alg == "baseline" and set_name == "B":
                    continue
                mode = "none" if alg == "baseline" else "balanced"
                model = build_model(self.config, alg, set_name, weight_mode=mode)
                fitted = fit_training(model, train, self.config, set_name)
                probs = positive_probability(fitted, xy(train, self.config, set_name)[0])
                self.assertTrue(np.isfinite(probs).all())
                if alg == "baseline":
                    self.assertAlmostEqual(probs[0], data[TARGET].mean())
                else:
                    self.assertEqual(fitted.named_steps["model"].class_weight, "balanced")
        with self.assertRaises(ValueError):
            build_model(self.config, "baseline", "A", weight_mode="balanced")

    def test_lightgbm_missing_choice_and_search_reproducibility(self):
        data = fixture()
        data.loc[1, "freight_value"] = np.nan
        p = Partition("train", data)
        for mode in (False, True):
            model = fit_training(build_model(self.config, "lightgbm", "B", lightgbm_median=mode), p, self.config, "B")
            x = model.named_steps["preprocess"].transform(xy(p, self.config, "B")[0])
            self.assertEqual(bool(np.isnan(np.asarray(x)).any()), not mode)
        for alg in self.config["tuning"]["trials_per_set"]:
            options = trial_schedule(self.config, alg)
            self.assertEqual(options, trial_schedule(self.config, alg))
            self.assertEqual(len(options), self.config["tuning"]["trials_per_set"][alg])
            for option in options:
                build_model(self.config, alg, "A", overrides=option)
        with self.assertRaises(ValueError):
            build_model(self.config, "lightgbm", "B", overrides={"max_depth": 2, "num_leaves": 15})


class EvaluationTests(unittest.TestCase):
    def test_hand_computed_ap_confusion_brier_and_roc(self):
        values = evaluate([1, 0, 1, 0], [.9, .8, .7, .1], .75)
        self.assertAlmostEqual(values["ap"], (1 + 2/3)/2)
        self.assertNotAlmostEqual(values["pr_auc_trapezoidal"], values["ap"])
        self.assertEqual([values[x] for x in ("tn", "fp", "fn", "tp")], [1, 1, 1, 1])
        self.assertAlmostEqual(values["brier"], (.01 + .64 + .09 + .01)/4)
        self.assertAlmostEqual(values["roc_auc"], .75)
        self.assertFalse(evaluate([0, 1], [.2, .3])["precision_defined"])
        for y, p in (([1, 1], [.2, .3]), ([0, 1], [.1, np.nan]), ([0, 1], [1.01, .9])):
            with self.assertRaises(ValueError):
                evaluate(y, p)

    def test_threshold_effective_validation_only_and_ap_unchanged(self):
        p = Partition("holdout_selection", pd.DataFrame({TARGET: [1, 0, 1, 0]}))
        prob = [.4, .3, .2, .1]
        selected = select_threshold(p, prob)
        self.assertEqual(selected["threshold"], .2)
        self.assertEqual(selected["ap"], evaluate([1, 0, 1, 0], prob)["ap"])
        with self.assertRaises(PermissionError):
            select_threshold(Partition("final_evaluation", p.rows), prob)

    def test_threshold_f1_tie_prefers_precision(self):
        p = Partition("holdout_selection", pd.DataFrame({TARGET: [1, 0, 0, 1]}))
        self.assertEqual(select_threshold(p, [.9, .8, .7, .6])["threshold"], .9)


class GuardTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.dir = Path(scratch.name).resolve()
        self.features = self.dir / "features.csv"
        self.config = self.dir / "config.json"
        self.config.write_bytes(Path("configs/experimental_protocol.json").read_bytes())
        frame = fixture()
        frame.to_csv(self.features, index=False, date_format="%Y-%m-%d %H:%M:%S")
        keys, audit = nominal_split(frame[[ORDER_ID, PURCHASE]], [70, 15, 15])
        nominal = self.dir / "nominal_membership.csv"
        keys.to_csv(nominal, index=False, lineterminator="\n", date_format="%Y-%m-%d %H:%M:%S")
        test_bytes = keys.loc[keys.partition.eq("test")].to_csv(
            index=False, lineterminator="\n", date_format="%Y-%m-%d %H:%M:%S").encode()
        devfile = self.dir / "development_effective_membership.csv"
        keys.loc[keys.partition.ne("test")].assign(eligible=True).to_csv(
            devfile, index=False, date_format="%Y-%m-%d %H:%M:%S")
        self.manifest = {"feature_dataset_sha256": file_digest(self.features), "config_sha256": file_digest(self.config),
                         "nominal_membership_sha256": file_digest(nominal), "test_start": str(audit.timestamp.iloc[1]),
                         "validation_start": str(audit.timestamp.iloc[0]),
                         "test_membership_sha256": hashlib.sha256(test_bytes).hexdigest(),
                         "artifacts": {f"data/splits/{p.name}": file_digest(p) for p in (nominal, devfile)}}
        self.write_json("split_manifest.json", self.manifest)
        self.write_json("test_access_policy.json", {"status": "LOCKED"})

    def write_json(self, name, payload):
        path = self.dir / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def final(self, purpose="final_evaluation"):
        return final_test_partition(self.dir, self.features, self.config, self.dir, purpose=purpose)

    def test_training_and_tuning_cannot_read_test(self):
        with self.assertRaises(PermissionError):
            self.final("tuning")
        with self.assertRaisesRegex(PermissionError, "LOCKED"):
            self.final()
        with self.assertRaises(PermissionError):
            development_partition(self.dir, self.features, "test")
        self.assertEqual(len(development_partition(self.dir, self.features, "train").rows), 28)
        self.assertEqual(len(development_partition(self.dir, self.features, "holdout_selection").rows), 6)
        self.assertFalse((self.dir / "test_access_log.jsonl").exists())

    def write_release(self, *, missing=None, exception_approved=False, main="LR-B"):
        config = json.loads(self.config.read_text(encoding="utf-8"))
        records = {}
        for name, (algorithm, feature_set) in FINAL_CONFIGURATIONS.items():
            if name == missing:
                continue
            model = self.write_json(f"{name}-model.json", {"fixture": name})
            prep = None if feature_set == "shared" else self.write_json(f"{name}-prep.json", {"fixture": name})
            threshold = self.write_json(f"{name}-threshold.json", {
                "threshold": .5, "model_sha256": file_digest(model),
                "preprocessing_sha256": file_digest(prep) if prep else None,
                "selection_partition": "effective_validation" if prep else "locked_baseline_default",
            })
            artifacts = {key: {"file": path.name, "sha256": file_digest(path)} for key, path in
                         (("model", model), ("preprocessing", prep), ("threshold", threshold)) if path is not None}
            if prep is None:
                artifacts["preprocessing"] = {"status": "not_applicable"}
            records[name] = {
                "status": "LOCKED", "algorithm": algorithm, "feature_set": feature_set,
                "features": config["feature_sets"].get(feature_set, []), "seed": 42,
                "hyperparameters": config["models"][algorithm], "class_weight": None, "artifacts": artifacts,
                "interpretation": "conditional_snapshot_research" if feature_set == "B" else "confirmed_control",
            }
        release = {"status": "LOCKED", "approval": "synthetic TASK 11", "task10_approval": "synthetic TASK 10",
                   "main_model_id": main, "control_model_id": "LR-A", "configurations": records,
                   "split_manifest_sha256": file_digest(self.dir / "split_manifest.json"),
                   **{key: self.manifest[key] for key in IDENTITY_HASHES if key != "split_manifest_sha256"}}
        if missing and exception_approved:
            release["scope_exception"] = {"failed_configurations": {missing: "synthetic development failure"},
                                          "approval": "synthetic scope approval"}
        self.save_release(release)
        return release

    def save_release(self, release):
        selection = self.write_json("model_selection_manifest.json", release)
        self.write_json("test_access_policy.json", {
            "status": "OPEN_FOR_FINAL", "scope": "one_final_evaluation_after_approved_release",
            "approval": release["approval"], "task10_approval": release["task10_approval"],
            "configuration_ids": list(FINAL_CONFIGURATIONS),
            "scope_exception_approval": release.get("scope_exception", {}).get("approval"),
            "selection_manifest_sha256": file_digest(selection), "split_manifest_sha256": release["split_manifest_sha256"],
            **{key: self.manifest[key] for key in ("nominal_membership_sha256", "test_membership_sha256", "test_start")},
        })

    def test_one_time_hash_verified_final_release(self):
        self.write_release()
        model = self.dir / "LR-B-model.json"
        contents = model.read_bytes()
        model.write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(PermissionError, "artifact hash"):
            self.final()
        self.assertFalse((self.dir / "test_access_log.jsonl").exists())
        model.write_bytes(contents)
        session = self.final()
        self.assertEqual(len(session.partition_for("LR-B").rows), 6)
        self.assertEqual(len(session.configuration_ids), 9)
        self.assertEqual(session.main_model_id, "LR-B")
        ids = session.partition_for("BASELINE").rows[ORDER_ID].tolist()
        for configuration_id in session.configuration_ids:
            frame = session.partition_for(configuration_id).rows
            self.assertEqual(frame[ORDER_ID].tolist(), ids)
            self.assertTrue(frame[TARGET].isin([0, 1]).all())
        self.assertEqual(list(session.partition_for("BASELINE").rows.columns), list(METADATA))
        self.assertEqual(list(session.partition_for("LR-A").rows.columns), [*METADATA, *CANDIDATES[:2]])
        with self.assertRaisesRegex(PermissionError, "already claimed"):
            self.final()

    def test_missing_configuration_requires_explicit_failure_exception(self):
        self.write_release(missing="RF-A")
        with self.assertRaisesRegex(PermissionError, "all nine"):
            self.final()
        self.assertFalse((self.dir / "test_access_log.jsonl").exists())
        self.write_release(missing="RF-A", exception_approved=True)
        self.assertEqual(len(self.final().configuration_ids), 8)

    def test_threshold_must_match_its_model_even_if_release_hashes_match(self):
        release = self.write_release()
        record = release["configurations"]["DT-B"]["artifacts"]["threshold"]
        threshold = self.dir / record["file"]
        data = json.loads(threshold.read_text(encoding="utf-8"))
        data["model_sha256"] = release["configurations"]["LR-A"]["artifacts"]["model"]["sha256"]
        self.write_json(threshold.name, data)
        record["sha256"] = file_digest(threshold)
        self.save_release(release)
        with self.assertRaisesRegex(PermissionError, "not bound"):
            self.final()
        self.assertFalse((self.dir / "test_access_log.jsonl").exists())

    def test_main_cannot_be_from_a_and_config_changes_are_rejected(self):
        self.write_release(main="LR-A")
        with self.assertRaisesRegex(PermissionError, "main model in Set B"):
            self.final()
        self.write_release()
        self.config.write_bytes(self.config.read_bytes() + b" ")
        with self.assertRaisesRegex(PermissionError, "configuration hash"):
            self.final()

    def test_session_denies_a_post_lock_artifact_change(self):
        self.write_release()
        session = self.final()
        (self.dir / "RF-B-model.json").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(PermissionError, "artifact hash"):
            session.partition_for("RF-B")
        with self.assertRaisesRegex(PermissionError, "not released"):
            session.partition_for("UNKNOWN")


class LockedSelectionTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path("configs/experimental_protocol.json").read_text(encoding="utf-8"))

    def row(self, trial_id, feature_set, ap, cv_std=.02, **extra):
        return {"trial_id": trial_id, "feature_set": feature_set, "algorithm": "logistic", "status": "SUCCESS",
                "contract_valid": True, "ap": ap, "cv_ap_std": cv_std, "f1": .3, "recall": .4, "precision": .24,
                "brier": .08, "training_time": .3, "model_size_bytes": 400, **extra}

    def select(self, candidates):
        return select_models(candidates, .1, partition="effective_validation", config=self.config)

    def test_a_can_outscore_b_without_becoming_main(self):
        result = self.select([self.row("a", "A", .6), self.row("b", "B", .4)])
        self.assertEqual(result.control_a["trial_id"], "a")
        self.assertIsNone(result.main_b)
        self.assertFalse(result.main_b_eligible)

    def test_near_tie_within_each_set_and_invalid_trials_are_discarded(self):
        result = self.select([
            self.row("a1", "A", .6), self.row("a2", "A", .595, .01),
            self.row("a3", "A", .594, 0), self.row("b1", "B", .64),
            self.row("b2", "B", .635, .01), {**self.row("bad", "B", .7), "status": "FAILED"},
            {**self.row("nan", "B", .8), "brier": float("nan")},
        ])
        self.assertEqual(result.main_b["trial_id"], "b2")
        self.assertEqual(result.control_a["trial_id"], "a2")

    def test_no_b_exceeds_baseline_no_main_fallback(self):
        result = self.select([self.row("a", "A", .6), self.row("b", "B", .1)])
        self.assertIsNone(result.main_b)
        self.assertFalse(result.main_b_eligible)
        self.assertEqual(result.control_a["trial_id"], "a")
        self.assertIsNone(self.select([self.row("a", "A", .6), self.row("b", "B", .6)]).main_b)
        self.assertIsNone(self.select([self.row("a", "A", .04), self.row("b", "B", .09)]).main_b)
        self.assertIsNone(self.select([self.row("b", "B", .7)]).main_b)
        with self.assertRaises(PermissionError):
            select_models([], .1, partition="test", config=self.config)


if __name__ == "__main__":
    unittest.main()

