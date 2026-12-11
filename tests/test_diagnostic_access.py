"""DEC-066 scope and denial tests using synthetic files only."""

import hashlib
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.experimental_design.diagnostic_access import ATTEMPT, COLUMNS, _authorized_tail, extract_once
from src.experimental_design.run_diagnostic_analysis import join_snapshot
from src.feature_engineering.features import CANDIDATES, FREIGHT, METADATA, ORDER_ID, TARGET


class DiagnosticAccessTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "fixture.csv"
        self.header = ",".join((*METADATA, *CANDIDATES)).encode("ascii") + b"\n"
        self.prefix = b"opaque development bytes\n"
        self.row_a = b"a,\xff,\xff,\xff,\xff,\xff,14,5,1,200,300\n"
        self.row_b = b"b,,,,,,30,10,2,,400\n"

    def write(self, *rows):
        payload = self.header + self.prefix + b"".join(rows)
        self.source.write_bytes(payload)
        return hashlib.sha256(payload).hexdigest()

    def test_projection_reads_only_approved_fields_and_preserves_cohort_order(self):
        digest = self.write(self.row_b, self.row_a)
        frame = _authorized_tail(self.source, 1, ["a", "b"], digest)
        self.assertEqual(tuple(frame.columns), COLUMNS)
        self.assertEqual(frame.values.tolist(), [["a", "14", "5", "1", "200", "300"],
                                                  ["b", "30", "10", "2", "", "400"]])

    def test_wrong_hash_stops(self):
        self.write(self.row_a)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            _authorized_tail(self.source, 1, ["a"], "0" * 64)

    def test_wrong_or_repeated_membership_stops(self):
        for rows in ((self.row_b,), (self.row_a, self.row_a)):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "Unexpected or repeated"):
                _authorized_tail(self.source, 1, ["a"], self.write(*rows))

    def test_missing_membership_stops(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            _authorized_tail(self.source, 1, ["a", "b"], self.write(self.row_a))

    def test_missing_column_stops(self):
        self.header = self.header.rsplit(b",", 1)[0] + b"\n"
        with self.assertRaisesRegex(ValueError, "Feature Contract"):
            _authorized_tail(self.source, 1, ["a"], self.write(self.row_a))

    def test_existing_access_claim_stops_before_reading_any_evidence(self):
        claim = self.root / ATTEMPT
        claim.parent.mkdir(parents=True)
        claim.touch()
        with self.assertRaisesRegex(PermissionError, "already been claimed"):
            extract_once(self.root)

    def test_join_preserves_saved_order_labels_and_predictions(self):
        cohort = pd.DataFrame({ORDER_ID: ["a", "b"], TARGET: [1, 0], "pred_LR-B": [0, 1]})
        snapshot = pd.DataFrame({ORDER_ID: ["b", "a"], FREIGHT: [4., 7.]})
        joined = join_snapshot(cohort, snapshot)
        pd.testing.assert_frame_equal(joined[list(cohort.columns)], cohort)
        self.assertEqual(joined[FREIGHT].tolist(), [7., 4.])

    def test_join_rejects_duplicate_or_missing_ids(self):
        cohort = pd.DataFrame({ORDER_ID: ["a", "b"]})
        for ids in (["a", "a"], ["a", "c"], ["a"]):
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, "membership"):
                join_snapshot(cohort, pd.DataFrame({ORDER_ID: ids}))

    def test_join_rejects_a_snapshot_that_supplies_labels(self):
        cohort = pd.DataFrame({ORDER_ID: ["a"], TARGET: [1]})
        with self.assertRaisesRegex(ValueError, "overlaps"):
            join_snapshot(cohort, pd.DataFrame({ORDER_ID: ["a"], TARGET: [0]}))
