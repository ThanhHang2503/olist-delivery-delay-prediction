"""Verify official EXP-01 artifacts against independent arithmetic and two isolated reruns."""

import csv
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib
import numpy as np

from src.experimental_design.test_guard import development_partition, final_test_partition
from src.training.baseline_outputs import PENDING_STATUS
from src.training.train_baseline import MEMBERSHIP_SHA256


def _rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _expected_partition(membership, name):
    return [row["order_id"] for row in membership if row["eligible"] == "True" and row["partition"] == name]


def _verify_files(root):
    result = root / "results/baseline"
    tables = result / "tables"
    models = root / "models/baseline"
    splits = root / "data/splits"
    dataset = root / "data/processed/feature_dataset.csv"
    policy = _json(splits / "test_access_policy.json")
    manifest = _json(models / "artifact_manifest.json")
    meta = _json(models / "model_metadata.json")
    status = manifest["status"]
    assert status in {PENDING_STATUS, "APPROVED"} and meta["status"] == status
    assert policy["status"] == "LOCKED"
    assert not (splits / "test_access_log.jsonl").exists()
    assert _hash(splits / "test_access_policy.json") == manifest["test_access_policy_sha256"]
    assert _hash(splits / "split_manifest.json") == manifest["split_manifest_sha256"]
    assert _hash(root / "configs/experimental_protocol.json") == manifest["config_sha256"]
    assert _hash(dataset) == manifest["feature_dataset_sha256"]
    assert all(_hash(splits / name) == expected for name, expected in MEMBERSHIP_SHA256.items())
    with patch("src.experimental_design.test_guard._read_selected") as read_rows:
        try:
            final_test_partition(splits, dataset, root / "configs/experimental_protocol.json",
                                 models, purpose="final_evaluation")
        except PermissionError as exc:
            assert "LOCKED" in str(exc)
        else:
            raise AssertionError("Test unexpectedly opened")
        read_rows.assert_not_called()

    membership = _rows(splits / "development_effective_membership.csv")
    train_ids = _expected_partition(membership, "train")
    holdout_ids = _expected_partition(membership, "validation")
    expected_ids = set(train_ids + holdout_ids)
    purged = {row["order_id"] for row in _rows(splits / "development_purged_membership.csv")}
    assert len(expected_ids) == 76970 and len(purged) == 5029 and expected_ids.isdisjoint(purged)
    for name, ids in (("train", train_ids), ("validation", holdout_ids)):
        order_hash = hashlib.sha256(("\n".join(ids) + "\n").encode()).hexdigest()
        assert order_hash == manifest[f"effective_{name}_membership_sha256"]
    labels = {}
    for purpose, ids in (("train", train_ids), ("holdout_selection", holdout_ids)):
        frame = development_partition(splits, dataset, purpose).rows
        assert frame["order_id"].tolist() == ids
        labels.update(zip(frame["order_id"], frame["is_delayed"], strict=True))
    train_counts = Counter(labels[oid] for oid in train_ids)
    holdout_counts = Counter(labels[oid] for oid in holdout_ids)
    assert train_counts == {0: 60042, 1: 4387} and holdout_counts == {0: 12004, 1: 537}
    prior = train_counts[1] / len(train_ids)
    prevalence = holdout_counts[1] / len(holdout_ids)
    model_info = manifest["artifacts"]["model"]
    threshold_info = manifest["artifacts"]["threshold"]
    assert _hash(models / model_info["file"]) == model_info["sha256"] == meta["model_sha256"]
    assert _hash(models / threshold_info["file"]) == threshold_info["sha256"] == meta["threshold_sha256"]
    assert manifest["artifacts"]["preprocessing"] == {"status": "not_applicable"}
    assert meta["feature_contract"]["research_features"] == [] and meta["shared_by"] == ["A", "B"]
    assert meta["fit_samples"] == len(train_ids)
    threshold = _json(models / threshold_info["file"])
    assert threshold["status"] == status
    assert threshold["threshold"] == .5 and threshold["max_f1_development"]["threshold"] == prior
    assert threshold["max_f1_development"]["candidate_thresholds"] == [prior, .5]
    assert threshold["model_sha256"] == model_info["sha256"] and threshold["preprocessing_sha256"] is None
    for field in ("config_sha256", "effective_validation_membership_sha256"):
        assert threshold[field] == manifest[field]
    assert not threshold["final_test_selection_manifest"]
    model = joblib.load(models / model_info["file"])
    assert model.classes_.tolist() == [0, 1] and model.class_prior_[1] == prior
    assert model.strategy == "prior" and model.random_state == 42
    assert (model.predict_proba(np.zeros((len(holdout_ids), 1)))[:, 1] == prior).all()

    predicted = _rows(result / "predictions/effective_validation_predictions.csv")
    assert [row["order_id"] for row in predicted] == holdout_ids
    assert all(
        int(row["is_delayed"]) == labels[row["order_id"]] and float(row["positive_probability"]) == prior
        and (row["predicted_at_0_5"], row["predicted_at_max_f1"]) == ("0", "1") for row in predicted
    )
    brier = (537 * (1 - prior)**2 + 12004 * prior**2) / 12541
    metrics = _rows(tables / "baseline_metrics.csv")
    assert [row["mode"] for row in metrics] == ["default_0_5", "max_f1_validation"]
    expected = [
        (.5, 0, 0, 0, 12004 / 12541, 12004, 0, 537, 0),
        (prior, prevalence, 1, 1074 / 13078, prevalence, 0, 12004, 0, 537),
    ]
    keys = ("threshold", "precision", "recall", "f1", "accuracy", "tn", "fp", "fn", "tp")
    for row, reference in zip(metrics, expected, strict=True):
        assert row["samples"] == "12541" and row["cv_ap_mean"] == row["cv_ap_std"] == "N/A"
        constants = {"ap": prevalence, "roc_auc": .5, "pr_auc_trapezoidal": (1 + prevalence) / 2, "brier": brier}
        for key, value in (dict(zip(keys, reference, strict=True)) | constants).items():
            assert math.isclose(float(row[key]), value, abs_tol=1e-14), (key, row[key], value)
    assert [row["precision_defined"] for row in metrics] == ["False", "True"]
    assert [(float(p["recall"]), float(p["precision"])) for p in _rows(tables / "pr_curve.csv")] == [(1, prevalence), (0, 1)]
    assert [(float(p["fpr"]), float(p["tpr"])) for p in _rows(tables / "roc_curve.csv")] == [(0, 0), (1, 1)]
    results = _rows(tables / "baseline_manifest.csv")
    for row in results:
        assert row["status"] == status
        output = root / row["file"]
        assert _hash(output) == row["sha256"] and output.stat().st_size == int(row["bytes"])
        if row["visibility"] == "local":
            subprocess.run(["git", "check-ignore", "-q", row["file"]], cwd=root, check=True)
            assert not subprocess.check_output(["git", "ls-files", row["file"]], cwd=root).strip()
    runtime = _rows(tables / "runtime_metrics.csv")
    assert runtime[0]["repetitions"] == "1" and runtime[0]["samples"] == "64429"
    assert len(runtime) == 5 and all(math.isfinite(float(r["seconds"])) and float(r["seconds"]) > 0 for r in runtime)
    assert all(r["repetitions"] == "31" and r["warmups"] == "3" and r["batch_size"] == "12541" for r in runtime[1:])
    return {row["file"]: row["sha256"] for row in results} | {
        "results/baseline/tables/baseline_manifest.csv": _hash(tables / "baseline_manifest.csv"),
    }


def main():
    evidence = _verify_files(ROOT)
    with tempfile.TemporaryDirectory(prefix="olist-baseline-reproduction-") as work:
        for attempt in (1, 2):
            destination = Path(work) / str(attempt)
            env = dict(os.environ, MPLCONFIGDIR=str(Path(work) / f"mpl-{attempt}"))
            subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "src.training.train_baseline",
                            "--verification-output", str(destination)], check=True, cwd=ROOT, env=env)
            for path, sha in evidence.items():
                assert _hash(destination / path) == sha, (attempt, path)
    print(f"PASS independent arithmetic, approved membership, artifact links, real Test denial and {len(evidence)} "
          "deterministic files identical in two isolated subprocess runs")


if __name__ == "__main__":
    main()
