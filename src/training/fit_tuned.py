"""Fit each CV-selected configuration once using Effective Train and evaluate on holdout."""

import argparse
import tempfile
import warnings
from collections import defaultdict
from importlib.metadata import version
from pathlib import Path

from threadpoolctl import threadpool_limits

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.preprocessing import build_model
from .default_models import _evaluate_holdout, _publish, fit_default, read_json
from .run_tuning import registered, run_lock
from .tuning_plan import MODELS, OUTPUT, approved_inputs, atomic_json, group, publish_immutable, winner
from .tuning_resources import supervise, worker_handshake


def shortlist(root, identity):
    base = root / OUTPUT
    plan_file = base / "trial_schedule.json"
    plan = read_json(plan_file)
    if plan["identity"] != identity:
        raise ValueError("Search and holdout stages refer to different upstream inputs")
    provenance = {**identity, "schedule_sha256": file_digest(plan_file)}
    groups = defaultdict(list)
    for trial in plan["trials"]:
        record = registered(base / "trials" / trial["trial_id"], trial, provenance)
        if record is None:
            raise ValueError("The search must exhaust the locked schedule before the holdout stage")
        groups[group(trial)].append(record)
    selected = {}
    missing = []
    for name, records in groups.items():
        best = winner(records)
        if best is None:
            missing.append(name)
            continue
        selected[name] = {key: best[key] for key in ("trial", "mean_cv_ap", "std_cv_ap")}
    return {"identity": provenance, "selected": selected, "missing_valid_trial_groups": missing}


def fit_one(root, model_id):
    attempt = worker_handshake()
    base = root / OUTPUT
    selections = read_json(base / "shortlist.json")
    cv = selections["selected"][model_id]
    trial = cv["trial"]
    configuration = read_json(root / "configs/experimental_protocol.json")
    dev, identity = approved_inputs(root)
    identity["schedule_sha256"] = file_digest(base / "trial_schedule.json")
    if selections["identity"] != identity:
        raise ValueError("CV shortlist provenance changed before fit")
    identity["shortlist_sha256"] = file_digest(base / "shortlist.json")
    _, set_name, algorithm = trial["model_id"], trial["feature_set"], trial["algorithm"]
    model_root = root / MODELS
    output = model_root / model_id
    if output.exists():
        raise FileExistsError(f"After Tuning output already exists for {model_id}")
    pins = (line.split("==")[0] for line in (root / "requirements.txt").read_text().splitlines()
            if line and not line.startswith("#"))
    versions = {name: version(name) for name in pins}
    train, holdout = dev["train"], dev["holdout_selection"]
    with (tempfile.TemporaryDirectory(prefix=".exp03-", dir=model_root) as scratch,
          threadpool_limits(limits=configuration["tuning"]["worker_threads_max"]),
          warnings.catch_warnings(record=True) as recorded):
        warnings.simplefilter("always")
        pipeline = build_model(configuration, algorithm, set_name, weight_mode=trial["weight_mode"],
                               overrides=trial["parameters"])
        atomic_json(attempt / "fit-started.json", {"status": "FIT_STARTED"})
        elapsed = fit_default(pipeline, train, configuration, set_name)
        scores, assessments, timings, curves = _evaluate_holdout(pipeline, holdout, configuration, set_name)
        staging = Path(scratch) / "artifact"
        staging.mkdir()
        _publish(staging, model_id, algorithm, set_name, configuration, identity, versions, train, holdout,
                 pipeline, elapsed, scores, assessments, timings, curves, recorded,
                 experiment_id="EXP-04/05", status="AFTER_TUNING", cv=cv)
        staging.rename(output)


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", help="Internal worker for one shortlisted configuration")
    args = parser.parse_args()
    if args.worker:
        fit_one(root, args.worker)
        return
    base = root / OUTPUT
    with run_lock(base / ".runner.lock"):
        _, identity = approved_inputs(root)
        selected = shortlist(root, identity)
        publish_immutable(base / "shortlist.json", selected)
        limits = read_json(root / "configs/experimental_protocol.json")["tuning"]
        (root / MODELS).mkdir(parents=True, exist_ok=True)
        for model_id in selected["selected"]:
            attempt = base / "holdout_runs" / model_id / "attempt-001"
            if attempt.exists():
                if not (attempt / "terminal.json").exists():
                    raise RuntimeError(f"Interrupted holdout fit requires review: {model_id}")
                print(f"Preserved existing holdout attempt: {model_id}", flush=True)
                continue
            attempt.mkdir(parents=True)
            result = supervise(root, "src.training.fit_tuned", ("--worker", model_id), attempt, limits)
            result["fit_count"] = int((attempt / "fit-started.json").exists())
            if result["status"] == "COMPLETED" and not (root / MODELS / model_id / "manifest.json").is_file():
                result.update(status="FAILED", error="MISSING_ARTIFACT")
            atomic_json(attempt / "terminal.json", result)
            print(f"{model_id} {result['status']} peak_MiB={result['peak_rss_bytes']/2**20:.1f}", flush=True)


if __name__ == "__main__":
    main()
