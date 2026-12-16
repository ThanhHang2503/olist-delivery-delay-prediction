"""Exercise the Vietnam view through the Streamlit widget and rendering API."""

import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from src.streamlit_core.model import load_predictor
from src.streamlit_core.ui_locale import percent
from src.streamlit_core.ui_vietnam import VIETNAM_DEMOS
from src.streamlit_core.vietnam_csv import OUTCOME, SCORE, sample_csv
from src.streamlit_core.vietnam_input import VietnamOrder, predict_vietnam_order, prepare_vietnam_order
from src.streamlit_core.vietnam_reference import load_vietnam_references

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"vn_date": "12/12/2026", "vn_time": "10:30", "vn_freight_vnd": "45000", "vn_item_count": "2",
          "vn_order_weight_g": "750", "vn_order_volume_cm3": "3200"}


class VietnamUITests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_string("from streamlit_ui import prediction\nprediction()").run()

    def market(self, value):
        self.app.radio(key="prediction_market").set_value(value).run()
        self.assertFalse(self.app.exception)

    def segment(self, key, value):
        self.app.segmented_control(key=key).set_value(value).run()
        self.assertFalse(self.app.exception)

    def fields(self, **values):
        for key, value in values.items():
            self.app.text_input(key=key).set_value(value)
        self.app.run()
        self.assertFalse(self.app.exception)

    def pick(self, **values):
        for key, value in values.items():
            self.app.selectbox(key=key).set_value(value)
        self.app.run()
        self.assertFalse(self.app.exception)

    def submit(self):
        self.app.button(key="vn_submit").click().run()
        self.assertFalse(self.app.exception)

    def result_html(self):
        return "".join(item.proto.body for item in self.app.get("html") if "Điểm nguy cơ mô phỏng" in item.proto.body)

    def vietnam(self):
        self.market("Việt Nam")
        self.fields(**FIELDS)

    def test_market_switch_isolates_vietnam_and_brazil_modes(self):
        self.assertEqual(self.app.radio(key="prediction_market").value, "Việt Nam")
        self.assertIn("Phí vận chuyển (VND)", [field.label for field in self.app.text_input])
        self.market("Brazil")
        self.assertTrue(any("Tạo dữ liệu ngẫu nhiên" in b.label for b in self.app.button))
        self.assertIn("Phí vận chuyển (BRL)", [field.label for field in self.app.text_input])
        self.app.segmented_control[0].set_value("Nhiều đơn hàng").run()
        self.assertTrue(self.app.get("file_uploader"))
        self.vietnam()
        self.assertFalse(self.app.get("file_uploader"))
        self.segment("vn_distance_method", "manual")
        self.fields(vn_manual_km="300")
        self.submit()
        self.assertIn("Kết quả mô phỏng", self.result_html())
        self.market("Brazil")
        self.assertNotIn("Kết quả mô phỏng", self.result_html())
        self.market("Việt Nam")
        self.assertNotIn("Kết quả mô phỏng", self.result_html())

    def test_vietnam_batch_templates_match_single_predictions_and_reset_on_upload(self):
        self.segment("vn_prediction_mode", "Nhiều đơn hàng")
        predictor = load_predictor(ROOT)
        references = load_vietnam_references(ROOT)
        expected = [predict_vietnam_order(predictor, prepare_vietnam_order(references, order))
                    for order in VIETNAM_DEMOS]
        results = []
        for language in (True, False):
            payload = sample_csv(VIETNAM_DEMOS, vietnamese=language)
            self.assertTrue(payload.startswith(b"\xef\xbb\xbf"))
            self.app.file_uploader(key="vn_batch_upload").set_value(("mau.csv", payload, "text/csv")).run()
            self.assertNotIn("vn_batch", self.app.session_state)
            self.app.button(key="vn_batch_submit").click().run()
            self.assertFalse(self.app.exception)
            self.assertFalse(self.app.error)
            table = self.app.session_state["vn_batch"][1].table
            self.assertEqual(len(table), len(expected))
            for position, item in enumerate(expected):
                self.assertAlmostEqual(table.iloc[position][SCORE], 100 * item.risk_score, places=10)
                self.assertEqual(table.iloc[position][OUTCOME] == "Có nguy cơ giao trễ", item.flagged)
            results.append(table)
        pd.testing.assert_frame_equal(*results)
        self.assertTrue(any(button.label == "Xuất CSV" for button in self.app.get("download_button")))
        bad = sample_csv(VIETNAM_DEMOS).decode("utf-8-sig").replace("11/12/2026", "31/02/2026")
        self.app.file_uploader(key="vn_batch_upload").set_value(("sai.csv", bad.encode(), "text/csv")).run()
        self.app.button(key="vn_batch_submit").click().run()
        self.assertIn("Dòng dữ liệu 2", self.app.error[0].value)
        self.assertNotIn("vn_batch", self.app.session_state)

    def test_province_score_matches_adapter_and_directed_osrm(self):
        self.vietnam()
        self.fields(vn_freight_vnd="45.000")
        self.assertEqual(len(self.app.selectbox(key="vn_origin").options), 34)
        self.pick(vn_origin="01", vn_destination="79")
        metric = {obj.label: obj.value for obj in self.app.metric}
        self.assertEqual(metric["Khoảng cách địa lý"], "1.143,23 km")
        self.assertEqual(metric["Khoảng cách đường bộ"], "1.617,75 km")
        self.submit()
        order = VietnamOrder("12/12/2026", "10:30", "province", "01", "79", freight_vnd=45000,
                             item_count=2, order_weight_g=750, order_volume_cm3=3200)
        result = predict_vietnam_order(load_predictor(ROOT), prepare_vietnam_order(load_vietnam_references(ROOT), order))
        html = self.result_html()
        self.assertIn(percent(result.risk_score, 3), html)
        self.assertIn("Không được gắn cờ nguy cơ giao trễ", html)
        self.assertNotIn("BRL", html)
        self.assertFalse(self.app.warning)
        self.pick(vn_origin="79", vn_destination="01")
        self.assertFalse(self.result_html())
        self.assertEqual(self.app.metric[1].value, "1.618,57 km")

    def test_same_province_and_manual_do_not_reuse_old_distances(self):
        self.vietnam()
        self.pick(vn_origin="79", vn_destination="79")
        self.assertFalse(self.app.metric)
        self.submit()
        self.assertIn("Đơn nội tỉnh cần nhập", self.app.error[0].value)
        self.fields(vn_local_km="10")
        self.submit()
        self.assertTrue(self.result_html())
        self.segment("vn_distance_method", "manual")
        self.assertFalse(self.result_html())
        self.assertEqual(self.app.text_input(key="vn_manual_km").value, "")
        self.assertFalse(self.app.metric)
        self.fields(vn_manual_km="4000", vn_freight_vnd="150000")
        self.submit()
        self.assertIn("Có nguy cơ giao trễ", self.result_html())
        self.assertIn("15,111%", self.result_html())
        self.assertIn("Vượt khoảng từng quan sát", self.app.warning[0].value)
        self.segment("vn_distance_method", "province")
        self.assertIsNone(self.app.selectbox(key="vn_origin").value)
        self.assertIsNone(self.app.selectbox(key="vn_destination").value)
        self.assertFalse(self.result_html())

    def test_demo_orders_cycle_and_clear_through_both_distance_modes(self):
        self.market("Việt Nam")
        model = load_predictor(ROOT)
        references = load_vietnam_references(ROOT)
        signatures = set()
        for index, flagged in enumerate((False, True, False, True, False)):
            with self.subTest(index=index):
                self.app.button(key="vn_fill_demo").click().run()
                self.assertFalse(self.app.exception)
                self.assertFalse(self.result_html())
                form = {field.key: field.value for field in self.app.text_input}
                self.assertTrue(all(form[key] for key in FIELDS))
                method = self.app.segmented_control(key="vn_distance_method").value
                if method == "province":
                    origin = self.app.selectbox(key="vn_origin").value
                    destination = self.app.selectbox(key="vn_destination").value
                    self.assertIn(origin, references.provinces)
                    self.assertIn(destination, references.provinces)
                else:
                    origin = destination = None
                    self.assertTrue(form["vn_manual_km"])
                order = VietnamOrder(form["vn_date"], form["vn_time"], method, origin, destination,
                                     form.get("vn_manual_km"), form["vn_freight_vnd"], form["vn_item_count"],
                                     form["vn_order_weight_g"], form["vn_order_volume_cm3"])
                expected = predict_vietnam_order(model, prepare_vietnam_order(references, order))
                self.assertEqual(expected.provided_count, 7)
                self.assertEqual(expected.flagged, flagged)
                self.submit()
                self.assertIn(percent(expected.risk_score, 3), self.result_html())
                self.assertIn("Có nguy cơ giao trễ" if flagged else "Không được gắn cờ nguy cơ giao trễ",
                              self.result_html())
                if index == 3:
                    self.fields(vn_manual_km="100")
                    self.assertFalse(self.result_html())
                    self.submit()
                    self.assertNotIn(percent(expected.risk_score, 3), self.result_html())
                signatures.add(order)
                self.app.button(key="vn_clear_order").click().run()
                self.assertFalse(self.app.exception)
                self.assertFalse(self.result_html())
                self.assertTrue(all(not field.value for field in self.app.text_input))
                self.assertEqual(self.app.segmented_control(key="vn_distance_method").value, "province")
                self.assertIsNone(self.app.selectbox(key="vn_origin").value)
                self.assertIsNone(self.app.selectbox(key="vn_destination").value)
                self.assertFalse(self.app.metric)
        self.assertEqual(len(signatures), 4)

    def test_missing_invalid_and_mild_domain(self):
        self.vietnam()
        self.segment("vn_distance_method", "manual")
        self.fields(vn_manual_km="300", vn_order_weight_g="", vn_freight_vnd="")
        self.submit()
        self.assertIn("4,619%", self.result_html())
        notes = " ".join(item.value for item in self.app.info)
        self.assertIn("trung vị", notes)
        self.assertIn("Phí vận chuyển (VND)", notes)
        self.assertIn("5/7", notes)
        self.fields(vn_order_volume_cm3="")
        self.assertFalse(self.result_html())
        self.submit()
        self.assertIn("thiếu tối đa 2", self.app.error[0].value)
        self.fields(vn_order_weight_g="750", vn_order_volume_cm3="3200", vn_freight_vnd="-1")
        self.submit()
        self.assertIn("Phí vận chuyển (VND)", self.app.error[0].value)
        self.fields(vn_freight_vnd="21000")
        self.submit()
        self.assertTrue(self.result_html())
        self.assertIn("ngoài khoảng thường gặp", self.app.info[0].value)

    def test_logistics_reference_does_not_change_score_or_fee(self):
        self.vietnam()
        self.segment("vn_distance_method", "manual")
        self.fields(vn_manual_km="300")
        self.submit()
        original = self.result_html()
        self.pick(vn_carrier=("GHN", "Giao hàng GHN"))
        self.assertTrue(any("Chưa có điều kiện" in c.value for c in self.app.caption))
        self.pick(vn_scope="Hà Nội, phường/xã TP.HCM")
        self.pick(vn_carrier_route="Nội tỉnh")
        self.pick(vn_carrier_destination="Nội thành")
        shown = " ".join(m.value for m in self.app.markdown)
        self.assertIn("21.000 VND", shown)
        self.assertIn("2.500 VND", shown)
        self.assertEqual(self.app.text_input(key="vn_freight_vnd").value, "45000")
        self.assertEqual(self.result_html(), original)
        self.pick(vn_carrier=("GHTK", "Express"))
        self.pick(vn_scope="Gửi từ Hà Nội hoặc TP.HCM")
        self.pick(vn_carrier_route="Nội tỉnh")
        self.pick(vn_carrier_destination="Xã")
        self.assertTrue(any("30.000 VND" in m.value for m in self.app.markdown))
        self.assertTrue(any("Đã gồm VAT" in v.value for v in self.app.caption))
        self.assertTrue(any("cộng 1 ngày" in v.value for v in self.app.caption))
        self.assertEqual(self.result_html(), original)


if __name__ == "__main__":
    unittest.main()
