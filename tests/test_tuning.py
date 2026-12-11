"""Focused TASK 09 schedule, resume, ranking and resource-guard tests."""

import json
import tempfile
import unittest
from pathlib import Path

from src.training.run_tuning import registered
from src.training.tuning_plan import atomic_json, group, pilot_order, publish_immutable, schedule, winner
from src.training.tuning_resources import limit_status, process_tree, supervise


class PlanTests(unittest.TestCase):
    def test_schedule_counts_and_same_draws_in_all_four_cells(self):
        config = json.loads(Path("configs/experimental_protocol.json").read_bytes())
        plan = schedule(config)
        self.assertEqual(len(plan), 192)
        self.assertEqual(plan, schedule(config))
        for algorithm, count in config["tuning"]["trials_per_set"].items():
            cells = {(s, w): [r["parameters"] for r in plan if
                             (r["algorithm"], r["feature_set"], r["weight_mode"]) == (algorithm, s, w)]
                     for s in ("A", "B") for w in ("none", "balanced")}
            first = cells["A", "none"]
            self.assertEqual(len(first), count)
            self.assertEqual(len({json.dumps(params, sort_keys=True) for params in first}), count)
            self.assertTrue(all(rows == first for rows in cells.values()))
        self.assertEqual(len({group(r) for r in plan}), 16)
        self.assertTrue(set(pilot_order(plan)).issubset(r["trial_id"] for r in plan))

    def test_rank_excludes_incomplete_and_uses_ap_std_then_locked_order(self):
        def row(order, ap, sd, status="COMPLETED", folds=4):
            return {"trial": {"trial_order": order}, "mean_cv_ap": ap, "std_cv_ap": sd,
                    "status": status, "folds": [{}] * folds}
        rows = [row(2, .2, .05), row(3, .2, .04), row(1, .2, .04), row(4, .8, 0, "TIMEOUT"),
                row(5, .8, 0, folds=3)]
        self.assertEqual(winner(rows), rows[2])
        self.assertIsNone(winner(rows[-2:]))

    def test_resume_reuses_published_completion_and_rejects_identity_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            attempt = root / "attempt-001"
            attempt.mkdir()
            trial, identity = {"trial_id": "LR-A-none-01"}, {"schedule_sha256": "hash"}
            atomic_json(attempt / "started.json", {"trial": trial, "identity": identity, "status": "RUNNING"})
            payload = {"folds": [{"fold": n} for n in range(1, 5)], "mean_cv_ap": .2, "std_cv_ap": .01}
            record = {"trial": trial, "identity": identity, "status": "COMPLETED", **payload}
            atomic_json(attempt / "result.json", payload)
            atomic_json(attempt / "terminal.json", record)
            self.assertEqual(registered(root, trial, identity), record)
            with self.assertRaisesRegex(ValueError, "provenance"):
                registered(root, trial, {"schedule_sha256": "other"})
            manifest = root / "schedule.json"
            self.assertEqual(publish_immutable(manifest, identity), publish_immutable(manifest, identity))
            with self.assertRaisesRegex(ValueError, "provenance"):
                publish_immutable(manifest, {"schedule_sha256": "other"})


class ResourceTests(unittest.TestCase):
    def test_descendant_tree_and_limit_boundaries(self):
        self.assertEqual(process_tree(2, {1: 0, 2: 1, 3: 2, 4: 3, 5: 1}), {2, 3, 4})
        caps = {"ram_limit_gib": 8, "trial_timeout_seconds": 300}
        self.assertEqual(limit_status(299, 8 * 2**30, caps), (None, None))
        self.assertEqual(limit_status(300, 1, caps), ("TIMEOUT", "WALL_CLOCK_LIMIT"))
        self.assertEqual(limit_status(299, 8 * 2**30 + 1, caps), ("FAILED", "RAM_LIMIT"))

    def test_supervisor_stops_actual_child_for_ram_or_timeout(self):
        program = """import json, os, sys, time
from pathlib import Path
root = Path(os.environ['OLIST_TASK09_ATTEMPT'])
tmp = root / 'pid.tmp'
tmp.write_text(json.dumps({'python_pid': os.getpid()}))
tmp.replace(root / 'worker.json')
while not (root / 'go.json').exists():
    time.sleep(.02)
if sys.argv[1] == 'allocate':
    payload = bytearray(64 * 1024 * 1024)
    payload[0] = 1
time.sleep(20)
"""
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / "resource_probe.py").write_text(program)
            for label, caps, expected in (
                ("allocate", {"ram_limit_gib": .04, "trial_timeout_seconds": 15}, "RAM_LIMIT"),
                ("wait", {"ram_limit_gib": 8, "trial_timeout_seconds": 3}, "WALL_CLOCK_LIMIT"),
            ):
                out = root / "cases" / label / "attempt"
                out.mkdir(parents=True)
                result = supervise(root, "resource_probe", (label,), out, {**caps, "worker_threads_max": 2})
                self.assertEqual(result["error"], expected, result)
                if label == "allocate":
                    self.assertGreater(result["peak_rss_bytes"], .04 * 2**30)


if __name__ == "__main__":
    unittest.main()
