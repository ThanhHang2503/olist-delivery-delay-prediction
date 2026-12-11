"""TASK 10 draft policy edge cases."""

import unittest

from src.experimental_design.selection_contract import FINAL_CONFIGURATIONS
from src.experimental_design.selection_review import BASELINE_AP, rank_scope, simulate
from src.training.default_models import MODES


def entry(candidate, model="LR-B", ap=.075, std=.02, f1=.13, artifact=True):
    algorithm, feature_set = FINAL_CONFIGURATIONS[model]
    mode = {"f1": f1, "precision": .1, "recall": .2, "brier": .04}
    return {"candidate_id": candidate, "trial_id": candidate, "model_id": model, "feature_set": feature_set,
            "algorithm": algorithm, "ap": ap, "cv_ap_std": std, "scores": {key: mode for key in MODES},
            "eligibility": "VERIFIED_DEVELOPMENT" if artifact else "INELIGIBLE",
            "training_time": 1., "model_size_bytes": 120}


class DraftRuleTests(unittest.TestCase):
    def test_inclusive_boundary_and_no_bridging(self):
        rows = [entry("highest", ap=.08, std=.04), entry("edge", ap=.075, std=.03),
                entry("beyond", ap=.074999999999, std=.0), entry("chain", ap=.071, std=.01)]
        selected, audit, criterion = rank_scope(rows, .005, MODES[1])
        self.assertEqual(selected["candidate_id"], "edge")
        self.assertEqual([r["candidate_id"] for r in audit if r["in_near_tie"]], ["highest", "edge"])
        self.assertEqual(criterion, "cv_ap_std")

    def test_missing_cv_ap_skips_std_for_entire_tie_only(self):
        rows = [entry("unknown", std=None, f1=.12), entry("lower_f1", std=.001, f1=.1),
                entry("higher_f1", std=.07, f1=.32)]
        best, audit, criterion = rank_scope(rows, .005, MODES[1])
        self.assertEqual(best["candidate_id"], "higher_f1")
        self.assertTrue(all(r["cv_std_skipped_for_group"] for r in audit))
        self.assertEqual(criterion, "f1")
        rows[0]["ap"] = .05
        best, _, criterion = rank_scope(rows, .005, MODES[1])
        self.assertEqual((best["candidate_id"], criterion), ("lower_f1", "cv_ap_std"))

    def test_equal_ap_breaks_by_declared_tie_order(self):
        rows = [entry("b"), entry("a")]
        self.assertEqual(rank_scope(rows, .005, MODES[1])[0]["candidate_id"], "a")
        rows[0]["training_time"] = .9
        self.assertEqual(rank_scope(rows, .005, MODES[1])[2], "fit_time")

    def test_chosen_a_and_strict_b_floor_precede_near_tie(self):
        candidates = [entry("top-a", "LR-A", .060, .08), entry("picked-a", "DT-A", .057, .01),
                      entry("b-bad", "LR-B", .11, .0, artifact=False), entry("b-low", "RF-B", .056, .0),
                      entry("b-equal", "LGBM-B", .057, .0), entry("b-pass", "DT-B", .059, .05),
                      entry("b-baseline", "DT-B", BASELINE_AP, .0)]
        result = simulate(candidates, .005, MODES[1])
        self.assertEqual(result["ap_leader_a"]["candidate_id"], "top-a")
        self.assertEqual(result["control"]["candidate_id"], "picked-a")
        self.assertEqual(result["main"]["candidate_id"], "b-pass")
        self.assertEqual(len(result["representatives"]), len({r["model_id"] for r in result["representatives"]}))
        self.assertIsNone(simulate([r for r in candidates if r["model_id"] != "DT-B"], .005, MODES[1])["main"])

    def test_b_below_baseline_even_if_it_exceeds_a(self):
        candidates = [entry("a", "DT-A", .03), entry("b", "LR-B", BASELINE_AP)]
        self.assertIsNone(simulate(candidates, .005, MODES[1])["main"])


if __name__ == "__main__":
    unittest.main()
