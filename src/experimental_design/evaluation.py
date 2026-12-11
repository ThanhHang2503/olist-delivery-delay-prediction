"""AP-first metrics and validation-only threshold selection."""

import numpy as np
from sklearn.metrics import (accuracy_score, auc, average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score)


def _binary_scores(y, probabilities):
    actual, score = np.asarray(y), np.asarray(probabilities, dtype=float)
    if actual.ndim != 1 or score.ndim != 1 or len(actual) != len(score) or not len(actual):
        raise ValueError("Expected equally sized nonempty vectors")
    if not np.isin(actual, [0, 1]).all() or not np.isfinite(score).all() or not ((0 <= score) & (score <= 1)).all():
        raise ValueError("Invalid binary labels or probabilities")
    if len(np.unique(actual)) != 2:
        raise ValueError("AP/ROC comparison requires both classes")
    return actual.astype(int), score


def evaluate(y, probabilities, threshold=.5):
    actual, score = _binary_scores(y, probabilities)
    if not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Threshold must lie in [0, 1]")
    predicted = score >= threshold
    precision, recall, _ = precision_recall_curve(actual, score)
    tn, fp, fn, tp = confusion_matrix(actual, predicted, labels=[0, 1]).ravel()
    return {
        "ap": average_precision_score(actual, score), "pr_auc_trapezoidal": auc(recall, precision),
        "roc_auc": roc_auc_score(actual, score), "brier": brier_score_loss(actual, score),
        "precision": precision_score(actual, predicted, zero_division=0),
        "recall": recall_score(actual, predicted), "f1": f1_score(actual, predicted, zero_division=0),
        "accuracy": accuracy_score(actual, predicted), "precision_defined": bool(predicted.any()),
        "threshold": threshold, "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def select_threshold(partition, probabilities):
    """Use all distinct score cutoffs plus 0.5. Break F1 ties by precision, then higher threshold."""
    if partition.purpose != "holdout_selection":
        raise PermissionError("Threshold search is restricted to Effective Validation")
    actual, score = _binary_scores(partition.rows["is_delayed"], probabilities)
    precision, recall, cuts = precision_recall_curve(actual, score)
    rows = []
    for t, p, r in zip(cuts, precision[:-1], recall[:-1], strict=True):
        rows.append((2*p*r/(p+r) if p+r else 0., p, float(t)))
    default = evaluate(actual, score, .5)
    rows.append((default["f1"], default["precision"], .5))
    maximum = max(row[0] for row in rows)
    contenders = [row for row in rows if abs(row[0] - maximum) <= 1e-12]
    _, _, threshold = max(contenders, key=lambda row: (row[1], row[2]))
    return evaluate(actual, score, threshold)

