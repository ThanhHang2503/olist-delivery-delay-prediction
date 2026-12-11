"""Verify the published TASK 10 review with the locally protected artifacts."""

import csv
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.experimental_design.selection_contract import FINAL_CONFIGURATIONS
from src.experimental_design.selection_review import artifact_matches
from src.experimental_design.test_guard import final_test_partition


class PublishedDraftTests(unittest.TestCase):
    def test_registry_scope_hashes_and_test_denial(self):
        root = ROOT
        base = root / "results/model_selection"
        with (base / "tables/candidate_registry.csv").open(encoding="utf8", newline="") as handle:
            items = list(csv.DictReader(handle))
        self.assertEqual(len(items), 25)
        self.assertEqual(len({r["candidate_id"] for r in items}), 25)
        self.assertEqual(next(r["ap"] for r in items if r["candidate_id"] == "BASELINE"), "0.042819551869866836")
        self.assertEqual(sum(r["cv_ap_std"] == "N/A" for r in items if r["stage"] == "BEFORE_TUNING"), 8)
        draft = json.loads((base / "draft_selection_proposal.json").read_bytes())
        self.assertEqual(draft["status"], "DRAFT")
        self.assertEqual(set(draft["configurations"]), FINAL_CONFIGURATIONS.keys())
        for key, model in draft["configurations"].items():
            self.assertEqual(model["status"], "DRAFT")
            for role, value in model["artifacts"].items():
                if key == "BASELINE" and role == "preprocessing":
                    self.assertEqual(value, {"status": "not_applicable"})
                else:
                    self.assertTrue(artifact_matches(root, value))
            threshold = json.loads((root / model["artifacts"]["threshold"]["file"]).read_bytes())
            self.assertEqual(threshold["model_sha256"], model["artifacts"]["model"]["sha256"])
            self.assertEqual(threshold["effective_validation_membership_sha256"], draft["effective_validation_membership_sha256"])
        self.assertFalse((base / "model_selection_manifest.json").exists())
        with patch("src.experimental_design.test_guard._read_selected") as read:
            with self.assertRaisesRegex(PermissionError, "LOCKED"):
                final_test_partition(root / "data/splits", root / "data/processed/feature_dataset.csv",
                                     root / "configs/experimental_protocol.json", base, purpose="final_evaluation")
            read.assert_not_called()
        self.assertFalse((root / "data/splits/test_access_log.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
