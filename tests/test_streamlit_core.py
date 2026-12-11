"""Acceptance checks for APP-01–APP-09 using synthetic inputs and archived aggregates."""

import csv
import io
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.special import expit
from streamlit.testing.v1 import AppTest

from src.feature_engineering.features import CANDIDATES, DISTANCE, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND
from src.streamlit_core.inputs import InputError, parse_csv, validate_orders
from src.streamlit_core.model import ArtifactError, load_predictor
from src.streamlit_core.research import CATALOG, ResearchArchive

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/prediction_input.csv"
APP = ROOT / "streamlit_app.py"
OFFICIAL = 0.07923154557075505


class StreamlitCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.predictor = load_predictor(ROOT)
        cls.rows = parse_csv(SAMPLE.read_bytes())
        cls.order = cls.rows.iloc[0].to_dict()

    def test_app01_verified_artifacts_and_bound_threshold(self):
        self.assertEqual(self.predictor.threshold, OFFICIAL)
        selection = json.loads((ROOT / "model_selection_manifest.json").read_bytes())
        record = selection["configurations"]["LR-B"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            relative_files = ["model_selection_manifest.json", *(item["file"] for item in record["artifacts"].values())]
            for file in relative_files:
                (root / file).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / file, root / file)
            for file in relative_files:
                with self.subTest(file=file):
                    target = root / file
                    original = target.read_bytes()
                    target.write_bytes(original + b" ")
                    with patch("src.streamlit_core.model.joblib.load") as load:
                        with self.assertRaisesRegex(ArtifactError, "SHA-256"):
                            load_predictor(root)
                        load.assert_not_called()
                    target.write_bytes(original)

    def test_app02_schema_accepts_reordering_but_rejects_extra_missing_or_duplicate(self):
        a = validate_orders(self.rows)
        b = validate_orders(self.rows.iloc[:, ::-1])
        pd.testing.assert_frame_equal(a, b)
        for frame in (self.rows.assign(order_id="example"), self.rows.drop(columns=[DISTANCE]),
                      self.rows[[*CANDIDATES, DISTANCE]], self.rows.iloc[:0]):
            with self.subTest(columns=list(frame.columns)), self.assertRaises(InputError):
                validate_orders(frame)

    def test_app02_rejects_invalid_domains_and_units(self):
        for field, value in ((HOUR, "24"), (WEEKEND, "2"), (DISTANCE, "20200"),
                             (FREIGHT, "-1"), (ITEM_COUNT, "1.5"), (ITEM_COUNT, "9223372036854775808"),
                             (WEIGHT, "0"), (VOLUME, "2 L"), (FREIGHT, "5,2"), (WEIGHT, "1e999"), (WEEKEND, True)):
            with self.subTest(field=field, value=value), self.assertRaisesRegex(InputError, field):
                self.predictor.predict_one({**self.order, field: value})
        frontier = self.predictor.predict_one({**self.order, DISTANCE: "0", FREIGHT: "0"})
        self.assertEqual(frontier.scores.loc[0, FREIGHT], 0)

    def test_app03_single_matches_frozen_pipeline_and_threshold(self):
        result = self.predictor.predict_one(self.order)
        inputs = validate_orders(self.rows.iloc[[0]])
        expected = self.predictor.pipeline.predict_proba(inputs)[0, 1]
        self.assertAlmostEqual(result.scores.at[0, "risk_score"], expected, places=14)
        self.assertEqual(result.scores.at[0, "flagged_at_official_threshold"], expected >= OFFICIAL)
        with patch.object(self.predictor.pipeline, "predict_proba", return_value=np.array([[1 - OFFICIAL, OFFICIAL]])):
            self.assertTrue(self.predictor.predict_csv(SAMPLE.read_bytes().splitlines()[0] + b"\n" +
                                                       SAMPLE.read_bytes().splitlines()[1]).scores.at[
                                                           0, "flagged_at_official_threshold"])

    def test_app04_example_bom_order_and_single_batch_consistency(self):
        result = self.predictor.predict_csv(b"\xef\xbb\xbf" + SAMPLE.read_bytes())
        self.assertEqual(result.scores["row_number"].tolist(), [1, 2, 3])
        one_at_a_time = [self.predictor.predict_one(row).scores.iloc[0] for row in self.rows.to_dict("records")]
        np.testing.assert_allclose([row.risk_score for row in one_at_a_time], result.scores["risk_score"],
                                   atol=1e-14, rtol=0)
        self.assertEqual([row.flagged_at_official_threshold for row in one_at_a_time],
                         result.scores["flagged_at_official_threshold"].tolist())

    def test_app04_rejects_malformed_csv_without_partial_predictions(self):
        payload = SAMPLE.read_bytes()
        header = payload.splitlines()[0]
        for raw in (b"\xff", header, header + b"\n1,0,x\n",
                    header + b'\n"1,0,x', payload + b"1,7,,,,,\n",
                    header.replace(b"freight_value", b"purchase_hour") + b"\n"):
            with self.subTest(payload=raw[-25:]), self.assertRaises(InputError):
                self.predictor.predict_csv(raw)

    def test_app05_exact_local_explanation_and_directions(self):
        result = self.predictor.predict_one(self.order)
        self.assertEqual(set(result.explanation["feature"]), set(CANDIDATES))
        contributions = result.explanation["log_odds_contribution"]
        self.assertAlmostEqual(expit(result.intercept + contributions.sum()), result.scores.at[0, "risk_score"], places=14)
        self.assertEqual(result.explanation["direction"].tolist(),
                         ["tăng" if x > 0 else "giảm" if x < 0 else "bằng 0" for x in contributions])

    def test_app06_loads_each_curated_aggregate_and_denies_private_paths(self):
        archive = ResearchArchive(ROOT)
        self.assertEqual(len(archive.items), 12)
        for item in archive.items:
            with self.subTest(key=item.key):
                data = archive.read(item.key)
                if item.kind == "table":
                    self.assertIsInstance(data, pd.DataFrame)
                    self.assertFalse(data.empty)
                    self.assertNotIn("order_id", data.columns)
                else:
                    self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        with self.assertRaises(ArtifactError):
            archive.read("results/final_test/predictions/LR-B.csv")
        original = json.loads((ROOT / CATALOG).read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / CATALOG).parent.mkdir()
            ref = original["artifacts"][0]
            (root / CATALOG).write_text(json.dumps(original), encoding="utf-8")
            file = root / ref["path"]
            file.parent.mkdir(parents=True)
            file.write_bytes(b"unexpected")
            with self.assertRaisesRegex(ArtifactError, "SHA-256"):
                ResearchArchive(root).read(ref["key"])
            ref["path"] = "results/final_test/predictions/LR-B.csv"
            (root / CATALOG).write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaisesRegex(ArtifactError, "tổng hợp"):
                ResearchArchive(root)

    def test_app07_csv_export_preserves_order_numeric_scores_and_flags(self):
        result = self.predictor.predict_csv(SAMPLE.read_bytes())
        actual = list(csv.DictReader(io.StringIO(result.as_csv().decode("utf-8"))))
        self.assertEqual(len(actual), 3)
        self.assertEqual(list(actual[0]), ["row_number", *CANDIDATES, "risk_score",
                                           "flagged_at_official_threshold", "official_threshold"])
        for index, row in enumerate(actual):
            self.assertEqual(int(row["row_number"]), index + 1)
            self.assertEqual(float(row["risk_score"]), result.scores.at[index, "risk_score"])
            self.assertEqual(float(row["official_threshold"]), OFFICIAL)
            self.assertEqual(row["flagged_at_official_threshold"], str(result.scores.at[index, "flagged_at_official_threshold"]))
        self.assertEqual(actual[1][DISTANCE], "")

    def test_app08_missing_optional_uses_fitted_median_and_confirmed_is_required(self):
        missing = {**self.order, DISTANCE: "", ITEM_COUNT: None, WEIGHT: np.nan}
        result = self.predictor.predict_one(missing)
        self.assertEqual(set(result.explanation.loc[result.explanation["imputed"], "feature"]),
                         {DISTANCE, ITEM_COUNT, WEIGHT})
        explicit = self.predictor.predict_one({**missing, DISTANCE: 444.009202699305, ITEM_COUNT: 1, WEIGHT: 800})
        self.assertEqual(result.scores.at[0, "risk_score"], explicit.scores.at[0, "risk_score"])
        for field in (HOUR, WEEKEND):
            with self.assertRaisesRegex(InputError, f"{field} là bắt buộc"):
                self.predictor.predict_one({**self.order, field: ""})

    def test_app09_streamlit_session_renders_score_errors_and_research(self):
        app = AppTest.from_file(str(APP)).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        submit = next(button for button in app.button if button.label == "Dự báo đơn hàng")
        submit.click().run()
        self.assertIn("là bắt buộc", app.error[0].value)
        for field, value in self.order.items():
            app.text_input(key=field).set_value(value)
        next(button for button in app.button if button.label == "Dự báo đơn hàng").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error, [element.value for element in app.error])
        self.assertEqual(app.metric[0].label, "Điểm rủi ro")
        self.assertAlmostEqual(float(app.metric[0].value), self.predictor.predict_one(self.order).scores.at[0, "risk_score"],
                               places=8)
        app.selectbox[0].select("test_metrics").run()
        self.assertFalse(app.error)
        self.assertEqual(len(app.dataframe), 2)

    def test_app09_streamlit_session_uploads_batch_and_offers_csv_download(self):
        app = AppTest.from_file(str(APP)).run()
        payload = SAMPLE.read_bytes()
        app.file_uploader[0].set_value(("prediction_input.csv", payload, "text/csv")).run()
        batch_button = next(button for button in app.button if button.label == "Dự báo CSV")
        batch_button.click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(app.dataframe[0].value["row_number"].tolist(), [1, 2, 3])
        self.assertIn("Tải kết quả CSV", [item.proto.label for item in app.get("download_button")])
        app.number_input(key="batch_explanation_row").set_value(2).run()
        explanation = app.dataframe[1].value
        self.assertEqual(explanation.loc[explanation["imputed"], "feature"].tolist(), [DISTANCE])
        app.file_uploader[0].set_value(("invalid.csv", b"bad,data", "text/csv")).run()
        self.assertNotIn("Tải kết quả CSV", [item.proto.label for item in app.get("download_button")])
        next(button for button in app.button if button.label == "Dự báo CSV").click().run()
        self.assertIn("Schema không hợp lệ", app.error[0].value)

    def test_app09_server_starts_on_loopback(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        with tempfile.TemporaryFile(mode="w+b") as server_log:
            server = subprocess.Popen(
                [sys.executable, "-B", "-m", "streamlit", "run", str(APP), "--server.headless=true",
                 "--server.address=127.0.0.1", f"--server.port={port}", "--browser.gatherUsageStats=false"],
                cwd=ROOT, stdout=server_log, stderr=subprocess.STDOUT, creationflags=flags,
            )
            base = f"http://127.0.0.1:{port}"
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                until = time.monotonic() + 30
                while time.monotonic() < until and server.poll() is None:
                    try:
                        with opener.open(f"{base}/_stcore/health", timeout=2) as response:
                            self.assertEqual(response.status, 200)
                            self.assertEqual(response.read().strip(), b"ok")
                        with opener.open(base, timeout=2) as response:
                            self.assertEqual(response.status, 200)
                            self.assertIn(b"streamlit", response.read().lower())
                        return
                    except urllib.error.URLError:
                        time.sleep(.25)
                server_log.seek(0)
                self.fail(server_log.read().decode("utf-8", errors="replace"))
            finally:
                if server.poll() is None:
                    server.kill()
                server.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
