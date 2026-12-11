"""Verify the published TASK 10 lock against the approved draft and real Test Guard."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.lock_selection import (
    APPROVED_CANDIDATES, APPROVED_DRAFT_SHA256, DRAFT, MANIFEST, _check_draft, build_locked_manifest,
)
from src.experimental_design.test_guard import final_test_partition
from src.training.tuning_plan import publish_immutable


class FinalSelectionTests(unittest.TestCase):
    def test_locked_manifest_preserves_the_student_approved_artifacts_and_scores(self):
        draft = json.loads((ROOT / DRAFT).read_bytes())
        stored = json.loads((ROOT / MANIFEST).read_bytes())
        approved = stored["selection_approval"]
        self.assertEqual(approved["approved_draft_sha256"], file_digest(ROOT / DRAFT))
        self.assertEqual(stored, build_locked_manifest(ROOT, approved["date"]))
        self.assertEqual(set(stored["configurations"]), APPROVED_CANDIDATES.keys())
        self.assertEqual(stored["main_model_id"], "LR-B")
        self.assertEqual(stored["control_model_id"], "LR-A")
        for key, candidate in APPROVED_CANDIDATES.items():
            with self.subTest(key=key):
                locked, original = stored["configurations"][key], draft["configurations"][key]
                self.assertEqual(locked["status"], "LOCKED")
                self.assertEqual(locked["source_candidate_id"], candidate)
                self.assertEqual(locked["artifacts"], original["artifacts"])
                self.assertEqual(locked["validation_metrics"], original["validation_metrics"])
                self.assertEqual(locked["official_threshold"], original["proposed_operating_threshold"])
                self.assertEqual(locked["comparison_threshold"], original["comparison_threshold"])

    def test_rejects_changed_draft_or_attempt_to_overwrite_a_lock(self):
        draft = json.loads((ROOT / DRAFT).read_bytes())
        with self.assertRaisesRegex(ValueError, "draft differs"):
            _check_draft(draft, "unknown_sha256")
        draft["configurations"]["LR-B"]["source_candidate_id"] = "LR-B-none"
        with self.assertRaisesRegex(ValueError, "Candidate IDs differ"):
            _check_draft(draft, APPROVED_DRAFT_SHA256)
        with tempfile.TemporaryDirectory(prefix="olist-selection-lock-") as work:
            path = Path(work) / MANIFEST
            stamp = publish_immutable(path, {"status": "LOCKED", "test_access": "LOCKED"})
            with self.assertRaisesRegex(ValueError, "provenance mismatch"):
                publish_immutable(path, {"status": "LOCKED", "test_access": "OTHER"})
            self.assertEqual(file_digest(path), stamp)

    def test_guard_denies_even_with_the_locked_manifest_present(self):
        locked = json.loads((ROOT / MANIFEST).read_bytes())
        directory = ROOT / "data/splits"
        policy = directory / "test_access_policy.json"
        digest = file_digest(policy)
        self.assertEqual(locked["status"], "LOCKED")
        self.assertEqual(locked["test_access"], "LOCKED")
        self.assertIsNone(locked["approval"])
        self.assertIsNone(locked["task10_approval"])
        with (patch("src.experimental_design.test_guard._read_selected") as read,
              patch("src.experimental_design.test_guard._verified_csv") as membership):
            with self.assertRaisesRegex(PermissionError, "Test is LOCKED"):
                final_test_partition(directory, ROOT / "data/processed/feature_dataset.csv",
                                     ROOT / "configs/experimental_protocol.json", ROOT, purpose="final_evaluation")
            read.assert_not_called()
            membership.assert_not_called()
        self.assertEqual(file_digest(policy), digest)
        self.assertFalse((directory / "test_access_log.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
