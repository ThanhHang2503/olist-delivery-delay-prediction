"""EXP-01: fit one shared prior model and score the approved development holdout."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from threadpoolctl import threadpool_limits

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.evaluation import evaluate, select_threshold
from src.experimental_design.test_guard import development_partition
from src.feature_engineering.features import ORDER_ID, TARGET
from .baseline_outputs import PENDING_STATUS, write_outputs
from .benchmark import measure_inference

MODEL_ID = "BASELINE"
EXPERIMENT = "EXP-01"
SEED = 42
DEFAULT_THRESHOLD = .5
EXPECTED_COUNTS = {"train": [60042, 4387], "holdout_selection": [12004, 537]}
DATASET_SHA256 = "8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4"
MEMBERSHIP_SHA256 = {
    "nominal_membership.csv": "bcfa06eaccaeb0b656a6361d7aff6cc09257e984dc59c14143cedeec80d9b216",
    "development_effective_membership.csv": "07c1522df5655879e35a55c813e0acc2da2aa145303b1b49bc3c9e53e4ab2fa6",
    "development_purged_membership.csv": "26068498fec8cbac12998f5ab1d1767645a4009b44fe4ad072e381449765f5b5",
    "cv_membership.csv": "d41a051dbb491d5da32d206d65b5a3c8b374da388873a716c2f4295b840312dd",
}


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _membership_sha256(ids):
    """SHA-256 of the ordered, UTF-8 ID list, LF after each ID and no header."""
    return hashlib.sha256(("\n".join(ids) + "\n").encode("utf-8")).hexdigest()


def load_development(root):
    splits = root / "data/splits"
    features = root / "data/processed/feature_dataset.csv"
    config_path = root / "configs/experimental_protocol.json"
    manifest_path = splits / "split_manifest.json"
    table_path = root / "results/feature_engineering/tables/feature_dataset_manifest.csv"
    feature_manifest = pd.read_csv(table_path).to_dict("records")
    manifest, config = _read_json(manifest_path), _read_json(config_path)
    policy_path = splits / "test_access_policy.json"
    policy = _read_json(policy_path)
    config_hash, manifest_hash = file_digest(config_path), file_digest(manifest_path)
    if (policy["status"] != "LOCKED" or policy["split_manifest_sha256"] != manifest_hash
            or policy["selection_manifest_sha256"] is not None or policy["approval"] is not None
            or policy["task10_approval"] is not None or (splits / "test_access_log.jsonl").exists()):
        raise PermissionError("EXP-01 requires the unchanged Test lock")
    if (manifest["status"] != "APPROVED" or manifest["config_sha256"] != config_hash
            or config["status"] != "APPROVED" or config["seed"] != SEED
            or config["models"]["baseline"] != {"strategy": "prior"}
            or config["evaluation"]["default_threshold"] != DEFAULT_THRESHOLD
            or policy["test_membership_sha256"] != manifest["test_membership_sha256"]
            or manifest["feature_dataset_sha256"] != DATASET_SHA256):
        raise ValueError("Expected the approved TASK 06 protocol and split")
    if len(feature_manifest) != 1 or any(feature_manifest[0][key] != expected for key, expected in {
        "status": "APPROVED", "rows": 96470, "columns": 11, "sha256": DATASET_SHA256,
    }.items()):
        raise ValueError("Expected the approved TASK 05 Feature Dataset")
    for name, expected in MEMBERSHIP_SHA256.items():
        if (manifest["artifacts"][f"data/splits/{name}"] != expected
                or file_digest(splits / name) != expected):
            raise ValueError(f"Changed TASK 06 membership: {name}")
    member = pd.read_csv(splits / "development_effective_membership.csv", dtype={ORDER_ID: str})
    purged = pd.read_csv(splits / "development_purged_membership.csv", dtype={ORDER_ID: str})
    nominal = pd.read_csv(splits / "nominal_membership.csv", dtype={ORDER_ID: str}, usecols=[ORDER_ID, "partition"])
    if (nominal[ORDER_ID].duplicated().any()
            or nominal["partition"].value_counts().to_dict() != {"train": 67529, "validation": 14470, "test": 14471}
            or not member["eligible"].isin([True, False]).all()
            or member[ORDER_ID].duplicated().any() or purged[ORDER_ID].duplicated().any()):
        raise ValueError("Inconsistent or overlapping membership")
    development = {}
    identity = {"feature_dataset_sha256": DATASET_SHA256, "config_sha256": config_hash,
                "split_manifest_sha256": manifest_hash, "test_access_policy_sha256": file_digest(policy_path),
                "development_effective_membership_sha256": MEMBERSHIP_SHA256["development_effective_membership.csv"]}
    for purpose, name, purge_count in (("train", "train", 3100), ("holdout_selection", "validation", 1929)):
        group = member.loc[member["partition"].eq(name)]
        ids = group.loc[group["eligible"].eq(True), ORDER_ID].tolist()
        excluded = purged.loc[purged["partition"].eq(name), ORDER_ID].tolist()
        if (len(excluded) != purge_count or set(excluded) != set(group.loc[group["eligible"].eq(False), ORDER_ID])
                or set(group[ORDER_ID]) != set(nominal.loc[nominal["partition"].eq(name), ORDER_ID])):
            raise ValueError(f"Effective membership plus purge disagrees with nominal {name}")
        partition = development_partition(splits, features, purpose)
        if (partition.rows[ORDER_ID].tolist() != ids
                or np.bincount(partition.rows[TARGET], minlength=2).tolist() != EXPECTED_COUNTS[purpose]):
            raise ValueError(f"Unexpected order or class counts for {name}")
        development[purpose] = partition
        identity[f"effective_{name}_membership_sha256"] = _membership_sha256(ids)
    return development, identity


def technical_input(size):
    return np.zeros((size, 1), dtype=np.uint8)


def fit_prior(train):
    if train.purpose != "train":
        raise PermissionError("EXP-01 fit requires Effective Train")
    actual = train.rows[TARGET].to_numpy()
    if not np.array_equal(np.unique(actual), [0, 1]):
        raise ValueError("EXP-01 requires both training classes")
    baseline = DummyClassifier(strategy="prior", random_state=42)
    matrix = technical_input(len(actual))
    started = perf_counter()
    baseline.fit(matrix, actual)
    return baseline, perf_counter() - started


def positive_scores(model, matrix):
    positive_index = np.flatnonzero(model.classes_ == 1).item()
    return model.predict_proba(matrix)[:, positive_index]


def run(root, output_root, *, verification=False):
    destinations = ("models/baseline", "results/baseline")
    if any((output_root / directory).exists() for directory in destinations):
        raise FileExistsError("Baseline output already exists; use an isolated verification destination")
    status = PENDING_STATUS
    official_manifest = root / "models/baseline/artifact_manifest.json"
    if verification and official_manifest.is_file():
        status = _read_json(official_manifest)["status"]
        if status not in {PENDING_STATUS, "APPROVED"}:
            raise ValueError("Unrecognized official Baseline approval status")
    development, identity = load_development(root)
    train, holdout = development["train"], development["holdout_selection"]
    labels = holdout.rows[TARGET].to_numpy()
    matrix = technical_input(len(labels))
    output_root.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=2), tempfile.TemporaryDirectory(prefix=".baseline-build-", dir=output_root) as tmp:
        staging = Path(tmp)
        model_dir, result_dir = (staging / name for name in destinations)
        model_dir.mkdir(parents=True)
        result_dir.mkdir(parents=True)
        model, fit_time = fit_prior(train)
        counts = np.bincount(train.rows[TARGET], minlength=2)
        if (model.classes_.tolist() != [0, 1] or model.class_prior_[0] <= .5
                or not np.array_equal(model.class_prior_, counts / counts.sum())
                or model.class_prior_.sum() != 1.):
            raise ValueError("Fitted prior disagrees with Effective Train counts")
        scores = positive_scores(model, matrix)
        if not np.all(scores == model.class_prior_[1]):
            raise ValueError("Baseline must return a single positive probability")
        default = evaluate(labels, scores, DEFAULT_THRESHOLD)
        tuned = select_threshold(holdout, scores)
        runtime = [] if verification else measure_inference({
            "predict_proba": lambda: positive_scores(model, matrix),
            "threshold_labels": lambda: scores >= DEFAULT_THRESHOLD,
            "full_inference_default": lambda: positive_scores(model, matrix) >= DEFAULT_THRESHOLD,
            "full_inference_max_f1": lambda: positive_scores(model, matrix) >= tuned["threshold"],
        }, n_samples=len(labels))
        model_path = model_dir / "baseline.joblib"
        joblib.dump(model, model_path, compress=3, protocol=5)
        reloaded = joblib.load(model_path)
        if not np.array_equal(scores, positive_scores(reloaded, matrix)):
            raise ValueError("Local model round trip changed the validation scores")
        write_outputs(root, model_dir, result_dir, identity, model, train, holdout, scores,
                      default, tuned, fit_time, runtime, verification=verification, status=status)
        if file_digest(root / "data/splits/test_access_policy.json") != identity["test_access_policy_sha256"]:
            raise PermissionError("Test policy changed during EXP-01")
        if (root / "data/splits/test_access_log.jsonl").exists():
            raise PermissionError("An unexpected Test session was recorded")
        for name in destinations:
            (output_root / name).parent.mkdir(parents=True, exist_ok=True)
        model_dir.rename(output_root / destinations[0])
        try:
            result_dir.rename(output_root / destinations[1])
        except OSError:
            (output_root / destinations[0]).rename(model_dir)
            raise
    return default, tuned


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verification-output", type=Path, help="Isolated output for a reproduction fit")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = args.verification_output.resolve() if args.verification_output else root
    default, tuned = run(root, output, verification=args.verification_output is not None)
    print(f"{EXPERIMENT} {MODEL_ID} | Effective Validation AP={default['ap']:.10f} | max-F1 threshold={tuned['threshold']:.10f}")


if __name__ == "__main__":
    main()
