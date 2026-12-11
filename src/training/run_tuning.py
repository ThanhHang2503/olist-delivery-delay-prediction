"""Execute the locked EXP-03 trial schedule with durable, resumable results."""

import os
import tempfile
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from statistics import mean

from .default_models import read_json, write_table
from .tuning_plan import OUTPUT, TERMINAL, approved_inputs, atomic_json, fold_cache, pilot_order, publish_immutable, schedule
from .tuning_resources import _parents, supervise


@contextmanager
def run_lock(path):
    # Kernel locking releases automatically if the coordinator exits.
    if os.name == "nt":
        import msvcrt
        with path.open("a+b") as stream:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            try:
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        with path.open("a+b") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield


def registered(parent, trial, identity):
    for attempt in sorted(parent.glob("attempt-*"), reverse=True):
        started, done, worker = (attempt / name for name in ("started.json", "terminal.json", "worker.json"))
        entry = read_json(started)
        if entry["identity"] != identity or entry["trial"] != trial:
            raise ValueError(f"Trial journal provenance mismatch: {trial['trial_id']}")
        if done.exists():
            record = read_json(done)
            if record["identity"] != identity or record["trial"] != trial or record["status"] not in TERMINAL:
                raise ValueError(f"Invalid terminal record: {trial['trial_id']}")
            if record["status"] == "COMPLETED":
                payload = read_json(attempt / "result.json")
                if len(payload["folds"]) != 4 or any(record[key] != value for key, value in payload.items()):
                    raise ValueError(f"Completed trial record differs from its fold result: {trial['trial_id']}")
            return record
        if worker.exists() and read_json(worker)["python_pid"] in _parents():
            raise RuntimeError(f"An interrupted coordinator still has a live Python worker: {trial['trial_id']}")
        # Preserve all partial evidence. Do not silently repeat folds that might have been fit.
        recovered = {"trial": trial, "identity": identity, "status": "FAILED", "error": "INTERRUPTED_UNVERIFIED",
                     "folds": [read_json(p) for p in sorted(attempt.glob("fold-*.json"))],
                     "fit_count": len(list(attempt.glob("fit-*.json")))}
        atomic_json(done, recovered)
        return recovered
    return None


def execute_trial(base, trial, identity, shared, root, config_file, plan_file, limits):
    parent = base / "trials" / trial["trial_id"]
    parent.mkdir(parents=True, exist_ok=True)
    previous = registered(parent, trial, identity)
    if previous is not None:
        return previous
    attempt = parent / "attempt-001"
    attempt.mkdir()
    atomic_json(attempt / "started.json", {"status": "RUNNING", "trial": trial, "identity": identity})
    monitor = supervise(root, "src.training.tuning_worker",
                        (config_file, plan_file, shared, trial["trial_id"]), attempt, limits)
    payload = attempt / "result.json"
    if monitor["status"] == "COMPLETED":
        if not payload.exists() or len(read_json(payload)["folds"]) != 4:
            monitor.update(status="FAILED", error="INCOMPLETE_FOLDS")
    values = read_json(payload) if monitor["status"] == "COMPLETED" else {
        "folds": [read_json(p) for p in sorted(attempt.glob("fold-*.json"))],
    }
    record = {"trial": trial, "identity": identity, **monitor, **values,
              "fit_count": len(list(attempt.glob("fit-*.json")))}
    atomic_json(attempt / "terminal.json", record)
    return record


def main():
    root = Path(__file__).resolve().parents[2]
    base = root / OUTPUT
    base.mkdir(parents=True, exist_ok=True)
    with (run_lock(base / ".runner.lock"),
          tempfile.TemporaryDirectory(prefix=".tuning-work-", dir=root) as temp):
        work = Path(temp)
        config_file = root / "configs/experimental_protocol.json"
        config = read_json(config_file)
        development, identity = approved_inputs(root)
        trials = schedule(config)
        pilot = pilot_order(trials)
        plan_file = base / "trial_schedule.json"
        folds = fold_cache(root, work, development["train"])
        publish_immutable(base / "input_identity.json", identity)
        digest = publish_immutable(plan_file, {"identity": identity, "folds": folds, "trials": trials,
                                               "pilot_ids": pilot, "seed": config["seed"]})
        identity = {**identity, "schedule_sha256": digest}
        limits = config["tuning"]
        by_id = {r["trial_id"]: r for r in trials}
        ordered = [*pilot, *(r["trial_id"] for r in trials if r["trial_id"] not in pilot)]
        records, durations = {}, defaultdict(list)
        for idx, key in enumerate(ordered, start=1):
            r = execute_trial(base, by_id[key], identity, work, root, config_file, plan_file, limits)
            records[key] = r
            if r.get("worker_seconds") is not None:
                durations[by_id[key]["algorithm"]].append(r["worker_seconds"])
            print(f"{idx}/{len(ordered)} {key} {r['status']} AP={r.get('mean_cv_ap','-')} "
                  f"seconds={r.get('worker_seconds',0):.1f} peak_MiB={r.get('peak_rss_bytes',0)/2**20:.1f}", flush=True)
            if key in pilot and (r["status"] == "TIMEOUT" or r["error"] == "RAM_LIMIT"):
                atomic_json(base / "pilot_summary.json", {"status": "RESOURCE_BLOCKED", "trial": key, "pilot_ids": pilot})
                raise SystemExit("Pilot exceeded the approved resources")
            if idx == len(pilot):
                counts = {a: sum(t["algorithm"] == a for t in trials) for a in durations}
                estimate = sum(counts[a] * mean(p) for a, p in durations.items())
                atomic_json(base / "pilot_summary.json", {
                    "status": "PILOT_COMPLETE", "pilot_ids": pilot, "estimated_total_search_seconds": estimate,
                    "estimator": "Mean pilot worker duration by algorithm times its scheduled trial count",
                    "completed": sum(r["status"] == "COMPLETED" for r in records.values()),
                    "failed": sum(r["status"] == "FAILED" for r in records.values()),
                    "timeouts": sum(r["status"] == "TIMEOUT" for r in records.values()),
                })
                print(f"Pilot projects {estimate/60:.1f} min for the entire CV schedule", flush=True)
        print("CV complete; saved all trial outcomes", flush=True)


if __name__ == "__main__":
    main()
