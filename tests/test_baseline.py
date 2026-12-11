import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.experimental_design.evaluation import evaluate, select_threshold
from src.experimental_design.test_guard import Partition
from src.training.train_baseline import fit_prior, positive_scores, technical_input


class BaselineTests(unittest.TestCase):
    def test_fit_passes_only_training_labels_and_technical_input(self):
        train = Partition("train", pd.DataFrame({"is_delayed": [0, 0, 0, 1], "purchase_hour": [2, 8, 12, 22]}))
        with patch("src.training.train_baseline.DummyClassifier") as factory:
            fit_prior(train)
        factory.assert_called_once_with(strategy="prior", random_state=42)
        args, kwargs = factory.return_value.fit.call_args
        self.assertEqual(kwargs, {})
        np.testing.assert_array_equal(args[0], technical_input(4))
        np.testing.assert_array_equal(args[1], [0, 0, 0, 1])

    def test_fit_denies_every_other_partition(self):
        for purpose in ("holdout_selection", "cv_train", "cv_score", "purged", "final_evaluation"):
            with self.subTest(purpose=purpose), self.assertRaises(PermissionError):
                fit_prior(Partition(purpose, pd.DataFrame()))

    def test_prior_class_order_and_scores_ignore_feature_values(self):
        train = Partition("train", pd.DataFrame({"is_delayed": [1, 0, 0, 0]}))
        model, _ = fit_prior(train)
        np.testing.assert_array_equal(model.classes_, [0, 1])
        np.testing.assert_array_equal(model.class_prior_, [.75, .25])
        np.testing.assert_array_equal(positive_scores(model, technical_input(3)), [.25, .25, .25])
        np.testing.assert_array_equal(positive_scores(model, np.array([[1], [-10], [99]])), [.25, .25, .25])

    def test_constant_probability_threshold_changes_confusion_and_preserves_score_metrics(self):
        holdout = Partition("holdout_selection", pd.DataFrame({"is_delayed": [0, 0, 1, 0, 0]}))
        score = np.full(5, .25)
        default = evaluate(holdout.rows["is_delayed"], score)
        tuned = select_threshold(holdout, score)
        self.assertEqual([default[k] for k in ("tn", "fp", "fn", "tp")], [4, 0, 1, 0])
        self.assertFalse(default["precision_defined"])
        self.assertEqual(tuned["threshold"], .25)
        self.assertEqual([tuned[k] for k in ("tn", "fp", "fn", "tp")], [0, 4, 0, 1])
        self.assertAlmostEqual(tuned["f1"], 2 / 6)
        self.assertAlmostEqual(tuned["ap"], .2)
        self.assertAlmostEqual(tuned["roc_auc"], .5)
        self.assertAlmostEqual(tuned["pr_auc_trapezoidal"], .6)
        for metric in ("ap", "roc_auc", "pr_auc_trapezoidal", "brier"):
            self.assertEqual(default[metric], tuned[metric])


if __name__ == "__main__":
    unittest.main()
