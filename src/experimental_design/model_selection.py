"""DEC-057: select the research model in B and the comparator in A using development only."""

import math
from dataclasses import dataclass
from numbers import Real

EXPLAINABILITY = ("logistic", "decision_tree", "random_forest", "lightgbm")
METRICS = ("ap", "cv_ap_std", "f1", "recall", "precision", "brier", "training_time", "model_size_bytes")


@dataclass(frozen=True)
class SelectionResult:
    main_b: dict | None
    control_a: dict | None
    main_b_eligible: bool
    control_a_above_baseline: bool


def _finite(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def _valid(row):
    if row.get("feature_set") not in ("A", "B") or row.get("algorithm") not in EXPLAINABILITY:
        return False
    trial_id = row.get("trial_id")
    if (row.get("status") != "SUCCESS" or row.get("contract_valid") is not True
            or not isinstance(trial_id, str) or not trial_id.strip()):
        return False
    if not all(_finite(row.get(name)) for name in METRICS):
        return False
    return all(0 <= row[name] <= 1 for name in METRICS[:6]) and all(row[name] >= 0 for name in METRICS[6:])


def _winner(valid, margin):
    if not valid:
        return None
    best_ap = max(row["ap"] for row in valid)
    short = [row for row in valid if best_ap - row["ap"] <= margin + 1e-12]
    return min(short, key=lambda row: (
        row["cv_ap_std"], -row["f1"], -row["recall"], -row["precision"], row["brier"], row["training_time"],
        row["model_size_bytes"], EXPLAINABILITY.index(row["algorithm"]), row["trial_id"],
    ))


def select_models(candidates, baseline_ap, *, partition, config):
    """Keep the best valid A comparator even if it fails to exceed the disclosed baseline."""
    if partition != "effective_validation":
        raise PermissionError("DEC-057 selection is restricted to Effective Validation")
    if not _finite(baseline_ap) or not 0 <= baseline_ap <= 1:
        raise ValueError("Expected a valid shared baseline AP")
    policy = config["evaluation"]["model_selection"]
    if (policy["main_set"], policy["control_set"], policy["scope"]) != ("B", "A", "effective_validation"):
        raise ValueError("Model selection configuration disagrees with DEC-057")
    margin = config["evaluation"]["model_ap_near_tie"]
    if margin != .005:
        raise ValueError("Invalid locked AP near-tie margin")
    valid = [row for row in candidates if _valid(row)]
    if len({(r["feature_set"], r["trial_id"]) for r in valid}) != len(valid):
        raise ValueError("Valid trial IDs must be unique inside each feature set")
    control = _winner([row for row in valid if row["feature_set"] == "A"], margin)
    main = None
    if control is not None:
        minimum_ap = max(baseline_ap, control["ap"])
        main = _winner([row for row in valid if row["feature_set"] == "B" and row["ap"] > minimum_ap], margin)
    return SelectionResult(main_b=main, control_a=control, main_b_eligible=main is not None,
                           control_a_above_baseline=control is not None and control["ap"] > baseline_ap)

