"""Run exactly four purged expanding folds for one scheduled trial."""

import argparse
import math
import os
import warnings
from pathlib import Path
from statistics import mean, pstdev
from time import perf_counter

import pandas as pd
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits

from src.experimental_design.preprocessing import build_model, fit_training, positive_probability, xy
from src.experimental_design.test_guard import Partition
from .default_models import read_json
from .tuning_plan import atomic_json
from .tuning_resources import peak_rss, worker_handshake


def run(config, trial, fold_specs, cache, attempt):
    folds = []
    with threadpool_limits(limits=config["tuning"]["worker_threads_max"]):
        for slot in fold_specs:
            fold = slot["fold"]
            train = Partition("cv_train", pd.read_pickle(cache / f"fold-{fold}-train.pkl"))
            validation = Partition("cv_score", pd.read_pickle(cache / f"fold-{fold}-validation.pkl"))
            algorithm, feature_set = trial["algorithm"], trial["feature_set"]
            model = build_model(config, algorithm, feature_set, weight_mode=trial["weight_mode"],
                                overrides=trial["parameters"])
            val_x, val_y = xy(validation, config, feature_set)
            expected_weight = None
            if trial["weight_mode"] == "balanced":
                k, n = slot["train_positives"], slot["train_rows"]
                expected_weight = {"0": n / (2 * (n-k)), "1": n / (2 * k)}
            atomic_json(attempt / f"fit-{fold}.json", {"fold": fold, "status": "FIT_STARTED"})
            start = perf_counter()
            with warnings.catch_warnings(record=True) as recorded:
                warnings.simplefilter("always")
                fit_training(model, train, config, feature_set)
                fit_seconds = perf_counter() - start
                score = positive_probability(model, val_x)
                ap = float(average_precision_score(val_y, score))
            if not math.isfinite(ap) or not 0 <= ap <= 1:
                raise ValueError("Fold returned invalid AP")
            row = {**slot, "ap": ap, "fit_seconds": fit_seconds, "fold_seconds": perf_counter() - start,
                   "worker_peak_rss_through_fold_bytes": peak_rss(os.getpid()),
                   "expected_balanced_train_weights": expected_weight,
                   "warnings": [{"category": w.category.__name__, "message": str(w.message)} for w in recorded]}
            atomic_json(attempt / f"fold-{fold}.json", row)
            folds.append(row)
    values = [row["ap"] for row in folds]
    atomic_json(attempt / "result.json", {"folds": folds, "mean_cv_ap": mean(values), "std_cv_ap": pstdev(values)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("plan", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("trial_id")
    args = parser.parse_args()
    target = worker_handshake()
    plan = read_json(args.plan)
    trial = next(row for row in plan["trials"] if row["trial_id"] == args.trial_id)
    run(read_json(args.config), trial, plan["folds"], args.cache, target)
