"""Independent stdlib reconstruction and scratch-run SHA-256 check for TASK 06."""

import bisect
import csv
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path.cwd().resolve()
SPLITS = ROOT / "data/splits"
FEATURES = ROOT / "data/processed/feature_dataset.csv"
PARSE = datetime.fromisoformat


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_membership():
    source = sorted((PARSE(r["order_purchase_timestamp"]), r["order_id"]) for r in rows(FEATURES))
    times = [value for value, _ in source]
    n = len(source)
    v, t = times[n*70//100], times[n*85//100]
    expected = [(key, clock, "train" if clock < v else "validation" if clock < t else "test")
                for clock, key in source]
    actual = [(r["order_id"], PARSE(r["order_purchase_timestamp"]), r["partition"])
              for r in rows(SPLITS / "nominal_membership.csv")]
    assert expected == actual and len({key for key, _, _ in actual}) == n
    dev = {key: (clock, part) for key, clock, part in expected if part != "test"}
    delivered = {}
    features = {}
    for row in rows(FEATURES):
        key = row["order_id"]
        if key not in dev:
            continue
        delivered[key] = PARSE(row["order_delivered_customer_date"])
        features[key] = row["is_delayed"]
    effective = {key: (end < (v if dev[key][1] == "train" else t)) for key, end in delivered.items()}
    assert {(r["order_id"], r["eligible"] == "True") for r in rows(SPLITS / "development_effective_membership.csv")} == set(effective.items())
    assert {r["order_id"] for r in rows(SPLITS / "development_purged_membership.csv")} == {
        key for key, keep in effective.items() if not keep
    }
    assert sum(effective[key] for key in dev if dev[key][1] == "train") == 64429
    assert sum(effective[key] for key in dev if dev[key][1] == "validation") == 12541
    assert sum(features[key] == "1" and effective[key] for key in dev if dev[key][1] == "train") == 4387
    pool = [(clock, key) for clock, key in source if clock < v and effective[key]]
    pool_times = [clock for clock, _ in pool]
    base = len(pool)*40//100
    starts = [bisect.bisect_left(pool_times, pool_times[base+(len(pool)-base)*i//4]) for i in range(4)]+[len(pool)]
    exp = set()
    for i in range(4):
        begin, end = starts[i:i+2]
        for _, key in pool[:begin]:
            exp.add((i+1, "train", key, delivered[key] < pool_times[begin]))
        for _, key in pool[begin:end]:
            exp.add((i+1, "validation", key, delivered[key] < v))
    actual_cv = [(int(r["fold"]), r["role"], r["order_id"], r["eligible"] == "True")
                 for r in rows(SPLITS / "cv_membership.csv")]
    assert len(actual_cv) == len(exp) and set(actual_cv) == exp
    delays = ROOT / "results/experimental_design/tables/label_delay_sensitivity.csv"
    for row in rows(delays):
        cutoff = v if row["partition"] == "train" else t
        ids = [key for key, (_, part) in dev.items() if part == row["partition"]]
        late = sum(delivered[key] + timedelta(days=int(row["delay_days"])) >= cutoff for key in ids)
        assert int(row["purged"]) == late
    print("PASS independent temporal groups, strict boundaries, development labels, all CV rows and all delay hypotheses")


def check_reproducibility():
    manifest_path = SPLITS / "split_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {**manifest["artifacts"], "data/splits/split_manifest.json": sha(manifest_path),
                "data/splits/test_access_policy.json": sha(SPLITS / "test_access_policy.json")}
    assert {name: sha(ROOT / name) for name in expected} == expected
    command = [sys.executable, "-B", "-X", "utf8", "-m", "src.experimental_design.run_experimental_design"]
    for _ in range(2):
        with TemporaryDirectory(prefix=".task06-check-", dir=ROOT) as folder:
            scratch = Path(folder).resolve()
            assert scratch.parent == ROOT
            subprocess.run([*command, "--output-root", str(scratch)], check=True)
            assert {name: sha(scratch / name) for name in expected} == expected
    lock = json.loads((SPLITS / "test_access_policy.json").read_text(encoding="utf-8"))
    assert lock["status"] == "LOCKED" and lock["approval"] is None and not (SPLITS / "test_access_log.jsonl").exists()
    print(f"PASS {len(expected)} deterministic artifacts reproduce across 2 scratch runs; Test remains LOCKED")


if __name__ == "__main__":
    check_membership()
    check_reproducibility()

