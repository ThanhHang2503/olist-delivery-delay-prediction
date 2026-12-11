"""Targeted TASK 12 checks without opening or reading Test sources."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.experimental_design.error_analysis import _psi, apply_groups, distributions, summarize_group
from src.experimental_design.sensitivity_analysis import business_cost, hyperparameter_neighbors
from src.experimental_design.test_guard import _development_prefix
from src.feature_engineering.features import CANDIDATES, CONFIRMED, ORDER_ID, PURCHASE


class PostTestAnalysisTests(unittest.TestCase):
    def test_guarded_prefix_never_parses_test_rows(self):
        with tempfile.TemporaryDirectory(prefix="olist-analysis-prefix-") as tmp:
            source = Path(tmp) / "source.csv"
            source.write_text("order_id,order_purchase_timestamp\na,2018-01-01 00:00:00\n"
                              "b,2018-01-02 00:00:00\nc,2018-06-21 09:00:00\n", encoding="utf8")
            cutoff = pd.Timestamp("2018-06-21 08:41:07")
            frame = _development_prefix(source, 2, cutoff, (ORDER_ID, PURCHASE))
            self.assertEqual(frame[ORDER_ID].tolist(), ["a", "b"])
            with self.assertRaises(PermissionError):
                _development_prefix(source, 3, cutoff, (ORDER_ID, PURCHASE))

    def test_fixed_bins_and_missing_test_variables(self):
        values = pd.Series([None, 1., 2., 8.])
        self.assertEqual(apply_groups(values, ("quartiles", [2.])).tolist(),
                         ["missing", "(-inf, 2]", "(-inf, 2]", "(2, inf)"])
        self.assertAlmostEqual(_psi([4, 0], [4, 0]), 0.)
        self.assertGreater(_psi([4, 0], [0, 4]), 0.)
        frame = pd.DataFrame({key: [0, 1, 0, 1] for key in CANDIDATES})
        spec = {key: ("levels", [0, 1]) for key in CANDIDATES}
        _, drift, _ = distributions({"train": frame, "validation": frame, "test": frame[list(CONFIRMED)]}, spec)
        self.assertEqual(len([r for r in drift if r["status"] == "BLOCKED"]), 10)

    def test_subgroup_counts_and_single_class_policy(self):
        mixed = summarize_group([0, 0, 1, 1], [.2, .9, .7, .1], [0, 1, 1, 0])
        self.assertEqual([mixed[k] for k in ("tn", "fp", "fn", "tp")], [1, 1, 1, 1])
        self.assertTrue(mixed["low_n"])
        one_class = summarize_group([0, 0], [.1, .2], [0, 0])
        self.assertTrue(one_class["single_class"])
        self.assertIsNone(one_class["ap"])
        self.assertIsNone(one_class["roc_auc"])
        self.assertFalse(one_class["precision_defined"])

    def test_matched_cv_excludes_timeout_and_changes_one_parameter(self):
        rows = [
            {"algorithm": "logistic", "feature_set": "B", "weight_mode": "none", "completed_folds": n,
             "trial_id": key, "parameters": params, "mean_cv_ap": ap, "status": state}
            for key, n, params, ap, state in (
                ("a", 4, '{"C":1,"penalty":"l1"}', ".12", "COMPLETED"),
                ("b", 4, '{"C":10,"penalty":"l1"}', ".14", "COMPLETED"),
                ("c", 3, '{"C":100,"penalty":"l1"}', "", "TIMEOUT"),
            )
        ]
        paired, range_summary = hyperparameter_neighbors(pd.DataFrame(rows))
        self.assertEqual([r["parameter"] for r in paired], ["C"])
        self.assertAlmostEqual(paired[0]["delta_mean_cv_ap"], .02)
        self.assertEqual(range_summary["count"].iat[0], 2)

    def test_cost_at_locked_thresholds(self):
        data = pd.DataFrame([{"model_id": key, "candidate_id": key, "threshold": threshold, "fp": fp, "fn": fn,
                              "samples": 14471} for key, threshold, fp, fn in (
            ("LR-B", .07923154557075505, 2186, 524), ("LR-A", .0682172411590179, 8345, 200),
            ("BASELINE", .5, 0, 620))]).set_index("model_id")
        rows = business_cost(data)
        self.assertEqual(len(rows), 18)
        costly = {r["model_id"]: r["total_cost_units"] for r in rows if r["cost_fn"] == 20}
        self.assertEqual(costly, {"LR-B": 12666., "LR-A": 12345., "BASELINE": 12400.})


if __name__ == "__main__":
    unittest.main()
