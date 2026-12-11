"""Exercise EXP-10 scoring and read-back on a synthetic cohort only."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.experimental_design.final_test_evaluation import (
    OUTPUT, _predictions, _score_session, run_once, verify_saved_predictions,
)
from src.experimental_design.selection_contract import FINAL_CONFIGURATIONS
from src.experimental_design.test_guard import Partition
from src.feature_engineering.features import ORDER_ID, PURCHASE, TARGET


class FakeModel:
    classes_ = np.array([0, 1])

    def predict_proba(self, x):
        score = np.array([.11, .73, .18, .66, .27, .51])
        return np.column_stack((1-score, score))


def fixture():
    cohort = pd.DataFrame({ORDER_ID: list("abcdef"), PURCHASE: ["2018-07-01"] * 6, TARGET: [0, 1, 0, 1, 0, 1]})
    records = {key: {"feature_set": feat_set, "features": [] if key == "BASELINE" else ["purchase_hour"],
                     "source_candidate_id": key, "official_threshold": .5, "comparison_threshold": .6}
               for key, (_, feat_set) in FINAL_CONFIGURATIONS.items()}

    class Session:
        def partition_for(self, key):
            return Partition("final_evaluation", cohort.assign(purchase_hour=12), records[key]["feature_set"])

    return cohort, {"configurations": records}, Session()


class FinalEvaluationTests(unittest.TestCase):
    def test_score_all_nine_and_read_back_without_a_guard(self):
        _, selection, session = fixture()
        models = dict.fromkeys(FINAL_CONFIGURATIONS, FakeModel())
        costs = dict.fromkeys(FINAL_CONFIGURATIONS, {"training_seconds_saved": .2})
        with tempfile.TemporaryDirectory() as workspace:
            output = Path(workspace)
            digest = _score_session(session, selection, models, costs, output, expected_count=6)
            self.assertEqual(verify_saved_predictions(output, selection, digest, expected_count=6), digest)
            self.assertEqual(len(list((output / "predictions").glob("*.csv"))), 10)
            self.assertEqual(len(pd.read_csv(output / "tables/calibration_curve.csv").groupby("model_id")), 9)

    def test_rejects_duplicate_or_reordered_cohort(self):
        cohort, selection, session = fixture()
        config = selection["configurations"]["LR-A"]
        with self.assertRaisesRegex(ValueError, "ID, order or label"):
            _predictions(session.partition_for("LR-A"), config, FakeModel(), cohort.iloc[::-1], expected_count=6)
        original = session.partition_for("LR-A")
        altered = original.rows.copy()
        altered.loc[1, ORDER_ID] = altered.loc[0, ORDER_ID]
        with self.assertRaisesRegex(ValueError, "repeated"):
            _predictions(Partition(original.purpose, altered, original.feature_set), config,
                         FakeModel(), expected_count=6)

    def test_refuses_another_attempt_before_preflight(self):
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            output = root / OUTPUT
            output.mkdir(parents=True)
            (output / "session_attempt.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "attempt"):
                run_once(root)


if __name__ == "__main__":
    unittest.main()
