"""Targeted TASK 14 checks on frozen development artifacts, without re-fitting."""

import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.special import expit

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.logistic_explanation import explain_log_odds
from src.experimental_design.run_ablation import _context, locked_state
from src.experimental_design.run_explainability import DESTINATION, verified_main
from src.experimental_design.selection_review import csv_frame
from src.feature_engineering.features import CANDIDATES, DISTANCE, ORDER_ID, TARGET, WEEKEND
from src.training.default_models import read_json


class ExplainabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path.cwd()
        cls.base = cls.root / DESTINATION
        _, selection, cls.train, cls.validation, identity = _context(cls.root)
        cls.pipeline, cls.threshold, cls.archived, _ = verified_main(cls.root, selection, identity)
        cls.manifest = read_json(cls.base / "manifest.json")
        cls.inputs = cls.validation.rows[list(CANDIDATES)]

    def test_exact_scores_for_full_holdout(self):
        evidence = csv_frame(self.archived["predictions"])
        self.assertTrue(np.array_equal(evidence[ORDER_ID], self.validation.rows[ORDER_ID]))
        result = explain_log_odds(self.pipeline, self.inputs)
        np.testing.assert_allclose(result.log_odds, result.intercept + result.contributions.sum(axis=1), atol=1e-12, rtol=0)
        np.testing.assert_allclose(result.score, evidence["positive_probability"], atol=1e-14, rtol=0)

    def test_reusable_for_one_row_with_reordered_columns(self):
        row = self.inputs.iloc[[7]].set_axis(["demo"])
        a = explain_log_odds(self.pipeline, row)
        b = explain_log_odds(self.pipeline, row.iloc[:, ::-1])
        self.assertEqual(list(b.score.index), ["demo"])
        self.assertTrue(a.contributions.equals(b.contributions))

    def test_rejects_missing_extra_duplicate_or_empty_schema(self):
        row = self.inputs.iloc[[0]]
        for inputs in (row.drop(columns=[DISTANCE]), row.assign(order_id="demo"),
                       row[list(CANDIDATES) + [DISTANCE]], row.iloc[0:0]):
            with self.subTest(columns=list(inputs.columns)), self.assertRaisesRegex(ValueError, "feature fields"):
                explain_log_odds(self.pipeline, inputs)

    def test_median_imputation_and_unscaled_weekend(self):
        table = csv_frame(self.base / "tables/coefficients.csv").set_index("feature")
        row = self.inputs.iloc[[0]].copy()
        row.loc[:, DISTANCE] = np.nan
        imputed = explain_log_odds(self.pipeline, row)
        row.loc[:, DISTANCE] = table.at[DISTANCE, "train_median_imputation"]
        explicit = explain_log_odds(self.pipeline, row)
        self.assertTrue(imputed.contributions.equals(explicit.contributions))
        row.loc[:, WEEKEND] = 0
        weekday = explain_log_odds(self.pipeline, row)
        row.loc[:, WEEKEND] = 1
        weekend = explain_log_odds(self.pipeline, row)
        self.assertAlmostEqual(
            (weekend.log_odds - weekday.log_odds).iat[0], table.at[WEEKEND, "coefficient"], places=12
        )

    def test_case_selection_and_log_odds_reconstruction(self):
        cases = csv_frame(self.base / "tables/local_cases.csv").set_index("case")
        parts = csv_frame(self.base / "private/case_contributions.csv")
        self.assertEqual(set(cases.index), {"TP", "TN", "FP", "FN", "IMPUTED"})
        self.assertTrue(parts.groupby("case").size().eq(7).all())
        self.assertTrue(parts.loc[parts["case"].eq("IMPUTED"), "was_imputed"].any())
        self.assertTrue(parts[ORDER_ID].isin(self.validation.rows[ORDER_ID]).all())
        summed = parts.groupby("case")["contribution_log_odds"].sum().loc[cases.index]
        np.testing.assert_allclose(expit(summed + cases["intercept"]), cases["score"], atol=1e-14, rtol=0)
        self.assertTrue(np.array_equal(cases["score"].ge(self.threshold), cases["flagged_at_official_threshold"]))
        reference = self.validation.rows.set_index(ORDER_ID)[TARGET]
        selected = parts.set_index("case")[ORDER_ID].groupby(level=0).first().loc[cases.index]
        np.testing.assert_array_equal(cases["observed_delayed"], reference.loc[selected])

    def test_global_rankings_and_permutation_summary(self):
        full = csv_frame(self.base / "tables/global_importance.csv")
        summary = csv_frame(self.base / "tables/permutation_importance.csv").set_index("feature")
        details = csv_frame(self.base / "tables/permutation_repeats.csv")
        self.assertEqual(len(full), 14)
        self.assertEqual(len(details), 210)
        self.assertFalse(details.duplicated(["feature", "zero_based_repeat"]).any())
        self.assertTrue(summary["seed"].eq(42).all() and summary["repeats"].eq(30).all())
        for stage, cohort in (("effective_train", self.train.rows), ("effective_validation", self.validation.rows)):
            expected = explain_log_odds(self.pipeline, cohort[list(CANDIDATES)]).contributions.abs().mean()
            measured = full.loc[full["stage"].eq(stage)].set_index("feature").loc[expected.index]
            np.testing.assert_allclose(measured["mean_abs_log_odds_contribution"], expected, atol=1e-14, rtol=0)
        for name, rows in details.groupby("feature"):
            self.assertAlmostEqual(rows["ap_decrease"].mean(), summary.at[name, "mean_ap_decrease"])
            self.assertAlmostEqual(rows["ap_decrease"].std(ddof=0), summary.at[name, "std_ap_decrease_ddof_0"])
            np.testing.assert_allclose(rows["permuted_ap"] + rows["ap_decrease"], self.manifest["validation_ap"])

    def test_artifact_hashes_and_locks(self):
        self.assertEqual(len(self.manifest["artifacts"]), 9)
        for ref in self.manifest["artifacts"] + self.manifest["source_files"]:
            path = self.root / ref["file"]
            self.assertEqual(file_digest(path), ref["sha256"])
            self.assertEqual(path.stat().st_size, ref["bytes"])
            if path.suffix == ".png":
                with Image.open(path) as figure:
                    figure.verify()
            if path.is_relative_to(self.base) and path.suffix == ".csv" and ref["visibility"] == "aggregate":
                self.assertNotIn(ORDER_ID, csv_frame(path).columns)
        for key, sha in locked_state(self.root).items():
            self.assertEqual(self.manifest[key], sha)


if __name__ == "__main__":
    unittest.main()
