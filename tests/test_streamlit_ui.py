"""Checks for the presentation data, rule-based comments and locked prediction path."""

import csv
import io
import unittest
from datetime import date
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from src.experimental_design.build_streamlit_ui_data import validation_results
from src.experimental_design.run_ablation import _context
from src.feature_engineering.features import CANDIDATES, CONFIRMED, DISTANCE, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND
from src.streamlit_core.inputs import InputError, parse_csv, validate_orders
from src.streamlit_core.model import load_predictor
from src.streamlit_core.ui_data import (
    GROUPS, POOL, TABLES, TOPICS, calendar_inputs, choose_groups, model_comparison,
    read_manifest, read_table, sample_training_order, selected_row, timestamp_for_sample, topic_data,
)
from src.streamlit_core.ui_insights import group_insight, prediction_rate
from src.streamlit_core.ui_explanation import fitted_medians, order_explanation
from src.streamlit_core.ui_locale import (
    CSV_LABELS, OUTPUT_LABELS, PREDICTION_LABELS, decimal_input, group_label, normalize_csv, number, parse_calendar, percent, prediction_export,
    prediction_presentation, user_error,
)

ROOT = Path(__file__).resolve().parents[1]


class StreamlitUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = read_manifest(ROOT)

    def test_validation_source_matches_locked_official_evidence(self):
        source = self.manifest["validation_predictions"]
        official = read_table(ROOT, self.manifest, TABLES["sensitivity"]).query("model_id == 'LR-B' and scenario == 'locked'").iloc[0]
        self.assertEqual(source["candidate"], "LR-B-before")
        self.assertEqual(source["threshold"], official.threshold)
        self.assertEqual(source["flagged"], official.tp + official.fp)
        self.assertEqual(source["true_positive"], official.tp)
        self.assertEqual(source["group_input"], "fitted_imputation_in_original_units")

    def test_all_pairs_and_single_variables_keep_the_same_denominator(self):
        table = read_table(ROOT, self.manifest, GROUPS)
        keys = [*((name,) for name in CANDIDATES), *combinations(CANDIDATES, 2)]
        for fields in keys:
            with self.subTest(fields=fields):
                names, result = choose_groups(table, tuple(reversed(fields)))
                self.assertEqual(names, list(fields))
                self.assertEqual((result["n"].sum(), result["late"].sum()), (12541, 537))
                self.assertEqual((result["flagged"].sum(), result["tp"].sum()), (1722, 176))
                np.testing.assert_allclose(result["late_rate"], result["late"] / result["n"], atol=1e-15)
                np.testing.assert_allclose(result["prediction_rate"], result["flagged"] / result["n"], atol=1e-15)
                np.testing.assert_allclose(result["mean_score"], result["score_sum"] / result["n"], atol=1e-15)
                self.assertAlmostEqual(result["score_sum"].sum() / 12541, self.manifest["validation_predictions"]["mean_score"])
                self.assertFalse(result.group_x.eq("Thiếu").any() or result.group_y.eq("Thiếu").any())
                self.assertNotIn("order_id", result.columns)

    def test_rounded_bins_reassign_validation_orders_and_flags(self):
        expected = {
            "seller_customer_distance_km": [200, 450, 800],
            "freight_value": [14, 17, 24],
            "order_weight_g": [300, 800, 2100],
            "order_volume_cm3": [3000, 7700, 20000],
        }
        self.assertEqual(self.manifest["group_bins"]["overrides"], expected)
        _, selection, _, validation, identity = _context(ROOT)
        filled, _, outcomes, _ = validation_results(ROOT, selection, validation.rows, identity)
        table = read_table(ROOT, self.manifest, GROUPS)
        index_codes = {}
        labels_by_feature = {}
        alerted = outcomes["flagged"].astype(bool)
        for feature, cutoffs in expected.items():
            with self.subTest(feature=feature):
                codes = np.searchsorted(cutoffs, filled[feature], side="left")
                index_codes[feature] = codes
                a, b, c = cutoffs
                labels = [f"≤ {a}", f"({a}, {b}]", f"({b}, {c}]", f"({c}, inf)"]
                labels_by_feature[feature] = labels
                _, rows = choose_groups(table, (feature,))
                rows = rows.set_index("group_x").loc[labels]
                np.testing.assert_array_equal(rows.n, np.bincount(codes, minlength=4))
                np.testing.assert_array_equal(rows.flagged, np.bincount(codes[alerted], minlength=4))
                self.assertEqual(group_label(labels[0]), f"Đến {number(a)}")
        distance, freight = list(expected)[:2]
        _, paired = choose_groups(table, (distance, freight))
        codes = 4 * index_codes[distance] + index_codes[freight]
        actual = paired.set_index(["group_x", "group_y"])[["n", "flagged"]]
        for x, y in np.ndindex(4, 4):
            values = actual.loc[(labels_by_feature[distance][x], labels_by_feature[freight][y])]
            mask = codes == 4 * x + y
            self.assertEqual((values.n, values.flagged), (mask.sum(), (mask & alerted).sum()))

    def test_comments_switch_between_overall_group_and_small_group(self):
        table = read_table(ROOT, self.manifest, GROUPS)
        names, rows = choose_groups(table, (HOUR, WEEKEND))
        row = rows.loc[rows["n"].lt(30)].iloc[0]
        result = group_insight(rows, names, [row["group_key"]])
        self.assertIn("có ít đơn nên chênh lệch chỉ dùng để tham khảo", result.observation)
        self.assertIn("lịch lấy hàng", result.action)
        self.assertIsNone(selected_row(rows, [-1]))

    def test_every_topic_uses_the_archived_aggregate(self):
        for key in TOPICS:
            with self.subTest(key=key):
                table, note, axis = topic_data(ROOT, self.manifest, key)
                self.assertGreater(len(table), 1)
                self.assertTrue(table["comment"].str.len().gt(15).all() and axis and note)
                self.assertTrue(table["group_key"].is_unique)
                if key == "errors":
                    cells = table.set_index("code")
                    self.assertEqual(cells["value"].to_dict(), {"TN": 11665, "FP": 2186, "FN": 524, "TP": 96})
                    self.assertEqual(cells["value"].sum(), 14471)
                    self.assertEqual(cells.loc["FP", ["actual", "predicted"]].tolist(), ["Đúng hạn", "Giao trễ"])
                    self.assertEqual(cells.loc["FN", ["actual", "predicted"]].tolist(), ["Giao trễ", "Đúng hạn"])
                    np.testing.assert_allclose(cells.groupby("actual")["row_share"].sum(), 1)
                if key == "months":
                    self.assertIn("Tháng 8/2018", table["group_x"].tolist())

    def test_group_insights_use_weighted_rates_and_follow_selection(self):
        table = read_table(ROOT, self.manifest, GROUPS)
        for fields in [*((name,) for name in CANDIDATES), *combinations(CANDIDATES, 2)]:
            with self.subTest(fields=fields):
                names, rows = choose_groups(table, fields)
                self.assertEqual(prediction_rate(rows), 1722 / 12541)
                overview = group_insight(rows, names)
                eligible = rows.loc[rows.n.ge(30)]
                excess = eligible.flagged - eligible.n * (1722 / 12541)
                self.assertEqual(overview.focus, str(eligible.loc[excess.idxmax(), "group_key"]))
                other = eligible.loc[eligible.group_key.astype(str).ne(overview.focus)]
                if not other.empty:
                    selected = group_insight(rows, names, [other.iloc[0].group_key])
                    self.assertNotEqual(overview.observation, selected.observation)
                self.assertNotIn("%", overview.observation)
                for small in rows.loc[rows.n.lt(30)].itertuples():
                    self.assertIn("có ít đơn", group_insight(rows, names, [small.group_key]).observation)

    def test_distance_and_freight_conclusion_is_concrete_and_avoids_false_certainty(self):
        table = read_table(ROOT, self.manifest, GROUPS)
        fields, rows = choose_groups(table, (DISTANCE, FREIGHT))
        overview = group_insight(rows, fields)
        self.assertIn("quãng đường trên 800 km", overview.observation)
        self.assertIn("phí vận chuyển trên 24 BRL", overview.observation)
        self.assertIn("tỷ lệ dự báo giao trễ cao hơn mức trung bình chung", overview.observation)
        self.assertIn("chặng hiện tại", overview.action)
        self.assertIn("gói vận chuyển", overview.action)
        no_flags = rows.assign(flagged=0)
        self.assertIn("tương đương", group_insight(no_flags, fields).observation)

    def test_selected_group_compares_both_factors_and_the_overall_rate(self):
        table = read_table(ROOT, self.manifest, GROUPS)
        fields, rows = choose_groups(table, (DISTANCE, FREIGHT))
        key = rows.loc[rows.group_x.eq("(200, 450]") & rows.group_y.eq("(24, inf)"), "group_key"].iloc[0]
        selected = group_insight(rows, fields, [key])
        self.assertIn("trên 200 đến 450 km và có phí vận chuyển trên 24 BRL", selected.observation)
        self.assertIn("thấp hơn mức trung bình chung", selected.observation)
        self.assertIn("cùng nhóm khoảng cách, tỷ lệ của nhóm này cao hơn mức của các đơn có phí vận chuyển thấp hơn",
                      selected.observation)
        self.assertIn("cùng nhóm phí vận chuyển, tỷ lệ của nhóm này cao hơn mức của các đơn đi quãng đường ngắn hơn "
                      "và thấp hơn mức của các đơn đi quãng đường dài hơn", selected.observation)
        self.assertIn("gói vận chuyển", selected.action)
        self.assertNotIn("%", selected.observation)

    def test_conclusion_accepts_three_group_dimensions(self):
        rows = pd.DataFrame([
            {"group_key": "long", "group_x": "(800, inf)", "group_y": "(24, inf)",
             "group_z": "Cuối tuần", "n": 100, "flagged": 70, "imputed": 0},
            {"group_key": "short", "group_x": "≤ 200", "group_y": "(24, inf)",
             "group_z": "Cuối tuần", "n": 70, "flagged": 7, "imputed": 0},
            {"group_key": "weekday", "group_x": "(800, inf)", "group_y": "(24, inf)",
             "group_z": "Ngày thường", "n": 60, "flagged": 30, "imputed": 0},
        ])
        fields = (DISTANCE, FREIGHT, WEEKEND)
        overview = group_insight(rows, fields)
        self.assertIn("đặt vào cuối tuần", overview.observation)
        self.assertIn("cùng nhóm phí vận chuyển và cuối tuần", overview.observation)
        self.assertIn("đi quãng đường ngắn hơn", overview.observation)
        self.assertIn("lịch lấy hàng", overview.action)
        selected = group_insight(rows, fields, ["short"])
        self.assertIn("quãng đường đến 200 km", selected.observation)
        self.assertIn("thấp hơn", selected.observation)

    def test_analysis_page_only_shows_feature_groups(self):
        app = AppTest.from_string("from streamlit_ui import analysis\nanalysis()", default_timeout=12).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.checkbox), 7)
        self.assertFalse(app.get("segmented_control"))
        self.assertFalse(app.selectbox)
        self.assertFalse(any("Phân tích mô hình chính" in header.value for header in app.subheader))
        self.assertEqual(len(app.get("vega_lite_chart")), 1)
        app.checkbox(key=f"ui_analysis_{FREIGHT}").check().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("vega_lite_chart")), 1)
        self.assertIn("Khoảng cách × Phí vận chuyển", [header.value for header in app.subheader])
        conclusion = "".join(item.proto.body for item in app.get("html"))
        self.assertIn("Nhận xét", conclusion)
        self.assertIn("Đề xuất giải pháp", conclusion)

    def test_overview_uses_five_models_per_set_and_preserves_main_model_role(self):
        a = model_comparison(ROOT, self.manifest, "A").set_index("model_id")
        b = model_comparison(ROOT, self.manifest, "B").set_index("model_id")
        self.assertEqual((len(a), len(b)), (5, 5))
        self.assertEqual(b.at["LR-B", "candidate_id"], "LR-B-before")
        self.assertGreater(b.at["LR-B", "validation_ap"], a.at["LR-A", "validation_ap"])
        self.assertLess(b.at["LR-B", "test_ap"], a.at["BASELINE", "test_ap"])
        self.assertTrue(b["seconds"].gt(0).all())

    def test_random_draws_whole_training_rows_and_calendar_stays_consistent(self):
        pool = read_table(ROOT, self.manifest, POOL)
        self.assertEqual(tuple(pool), CANDIDATES)
        self.assertEqual(len(pool), 63632)
        self.assertFalse(pool.isna().any().any())
        expected = set(pool.itertuples(index=False, name=None))
        rng = np.random.default_rng(42)
        sampled = set()
        model = load_predictor(ROOT)
        for _ in range(20):
            order = sample_training_order(pool, rng)
            whole = tuple(order.values())
            self.assertIn(whole, expected)
            sampled.add(whole)
            day, clock = timestamp_for_sample(order, date(2026, 12, 10))
            recreated = calendar_inputs(day, clock, {field: order[field] for field in CANDIDATES if field not in CONFIRMED})
            self.assertEqual(recreated, order)
            self.assertTrue(model.predict_one(recreated).explanation["imputed"].eq(False).all())
        self.assertGreater(len(sampled), 1)

    def test_single_and_batch_use_unchanged_missing_rules_and_scores(self):
        model = load_predictor(ROOT)
        payload = (ROOT / "examples/prediction_input.csv").read_bytes()
        raw = parse_csv(payload)
        normalized = validate_orders(raw)
        self.assertTrue(normalized.isna().any().any())
        batch = model.predict_csv(payload)
        expected = [model.predict_one(row).scores["risk_score"].iat[0] for row in raw.to_dict("records")]
        np.testing.assert_allclose(batch.scores["risk_score"], expected, atol=1e-14, rtol=0)
        self.assertEqual(len(batch.as_csv().splitlines()), len(raw) + 1)

    def test_streamlit_overview_exposes_controls_and_metric_switch(self):
        app = AppTest.from_file(str(ROOT / "streamlit_ui.py")).run(timeout=25)
        self.assertFalse(app.exception or app.error)
        self.assertEqual(len(app.metric), 4)
        app.segmented_control[0].set_value("A")
        app.selectbox[0].set_value("f1")
        app.run(timeout=25)
        self.assertFalse(app.exception or app.error)
        self.assertEqual(app.segmented_control[0].value, "A")
        self.assertEqual(app.selectbox[0].value, "f1")
        self.assertEqual([(item.label, item.value) for item in app.metric], [
            ("Đơn hàng nghiên cứu", "96.470"),
            ("Thuật toán thực nghiệm", "4"),
            ("Đặc trưng đầu vào", "7"),
            ("Mô hình chính", "Logistic Regression"),
        ])

    def test_vietnamese_excel_sample_and_legacy_csv_produce_the_same_scores(self):
        model = load_predictor(ROOT)
        english = (ROOT / "examples/prediction_input.csv").read_bytes()
        vietnamese = (ROOT / "examples/prediction_input_vi.csv").read_bytes()
        self.assertTrue(vietnamese.startswith(b"\xef\xbb\xbf"))
        header = next(csv.reader(io.StringIO(vietnamese.decode("utf-8-sig")), delimiter=";"))
        self.assertEqual(header, list(CSV_LABELS.values()))
        legacy = model.predict_csv(normalize_csv(english)).scores
        localized = model.predict_csv(normalize_csv(vietnamese)).scores
        np.testing.assert_array_equal(legacy["risk_score"], localized["risk_score"])
        self.assertEqual(legacy["flagged_at_official_threshold"].tolist(), localized["flagged_at_official_threshold"].tolist())
        self.assertEqual(tuple(parse_csv(normalize_csv(vietnamese)).columns), CANDIDATES)

    def test_vietnamese_export_keeps_full_precision_and_localized_headings(self):
        payload = (ROOT / "examples/prediction_input_vi.csv").read_bytes()
        batch = load_predictor(ROOT).predict_csv(normalize_csv(payload))
        output = prediction_export(batch.scores)
        self.assertTrue(output.startswith(b"\xef\xbb\xbf"))
        reader = csv.DictReader(io.StringIO(output.decode("utf-8-sig")), delimiter=";")
        rows = list(reader)
        self.assertEqual(set(reader.fieldnames), set(OUTPUT_LABELS.values()))
        self.assertEqual([row["Cờ cảnh báo"] for row in rows], ["Không", "Không", "Có"])
        self.assertEqual([row["Kết quả dự báo"] for row in rows],
                         ["Không giao trễ", "Không giao trễ", "Có nguy cơ giao trễ"])
        for row, score in zip(rows, batch.scores["risk_score"], strict=True):
            self.assertEqual(float(row["Điểm rủi ro"].replace(",", ".")), score)
        self.assertEqual(rows[1]["Khoảng cách (km)"], "")

    def test_conclusions_follow_original_pipeline_flags_across_display_rounding(self):
        model = load_predictor(ROOT)
        batch = model.predict_csv((ROOT / "examples/prediction_input.csv").read_bytes())
        rows = batch.scores.iloc[:2].copy()
        rows["risk_score"] = [np.nextafter(model.threshold, 0), model.threshold]
        rows["flagged_at_official_threshold"] = [False, True]
        self.assertEqual(rows["risk_score"].map(lambda value: number(value, 5)).nunique(), 1)
        self.assertEqual(prediction_presentation(rows)["prediction_outcome"].tolist(),
                         ["Không giao trễ", "Có nguy cơ giao trễ"])
        self.assertNotIn("prediction_outcome", rows.columns)

    def test_local_calendar_and_actionable_errors(self):
        day, clock = parse_calendar("12/12/2026", "23:05")
        self.assertEqual(calendar_inputs(day, clock, {})[WEEKEND], 1)
        self.assertEqual(calendar_inputs(day, clock, {})[HOUR], 23)
        for day, clock in (("2026-12-12", "11:00"), ("31/02/2026", "11:00"), ("12/12/2026", "24:00")):
            with self.assertRaises(InputError):
                parse_calendar(day, clock)
        self.assertEqual(percent(.0677309008), "6,77%")
        translated = user_error(InputError("Dòng dữ liệu 2, cột seller_customer_distance_km áp dụng Feature Contract"))
        self.assertIn("Khoảng cách (km)", translated)
        self.assertNotIn("seller_customer_distance_km", translated)
        with self.assertRaisesRegex(InputError, "Tên cột bị trùng.*Đơn cuối tuần"):
            normalize_csv("Đơn cuối tuần;Đơn cuối tuần".encode("utf-8-sig"))

    def test_brazil_demo_orders_cycle_and_clear_with_locked_predictions(self):
        app = AppTest.from_string("from streamlit_ui import prediction\nprediction()").run()
        app.radio(key="prediction_market").set_value("Brazil").run()
        model = load_predictor(ROOT)
        physical_fields = tuple(feature for feature in CANDIDATES if feature not in CONFIRMED)
        seen = set()
        for index, flagged in enumerate((False, True, False, True, False)):
            with self.subTest(index=index):
                app.button(key="ui_fill_demo").click().run()
                self.assertFalse(app.exception)
                self.assertNotIn("ui_single", app.session_state)
                form = {field.key: field.value for field in app.text_input}
                self.assertEqual(len(form), 7)
                self.assertTrue(all(form.values()))
                seen.add(tuple(form.values()))
                day, clock = parse_calendar(form["ui_date"], form["ui_time"])
                physical = {key: decimal_input(form[f"ui_{key}"]) for key in physical_fields}
                expected = model.predict_one(calendar_inputs(day, clock, physical)).scores.iloc[0]
                self.assertEqual(bool(expected.flagged_at_official_threshold), flagged)
                next(button for button in app.button if button.label == "Dự báo đơn hàng").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["ui_single"][1].scores.iloc[0].risk_score, expected.risk_score)
                html = "".join(item.proto.body for item in app.get("html"))
                self.assertIn(PREDICTION_LABELS[flagged], html)
                if index == 1:
                    app.text_input(key=f"ui_{DISTANCE}").set_value("100").run()
                    self.assertNotIn("ui_single", app.session_state)
                    next(button for button in app.button if button.label == "Dự báo đơn hàng").click().run()
                    self.assertNotEqual(app.session_state["ui_single"][1].scores.iloc[0].risk_score,
                                        expected.risk_score)
                app.button(key="ui_clear_order").click().run()
                self.assertFalse(app.exception)
                self.assertTrue(all(not field.value for field in app.text_input))
                self.assertNotIn("ui_single", app.session_state)
        self.assertEqual(len(seen), 4)

    def test_batch_templates_contain_twenty_identical_orders(self):
        model = load_predictor(ROOT)
        vi = (ROOT / "examples/du_bao_mau_vi.csv").read_bytes()
        en = (ROOT / "examples/prediction_sample_en.csv").read_bytes()
        self.assertTrue(vi.startswith(b"\xef\xbb\xbf") and en.startswith(b"\xef\xbb\xbf"))
        first, second = (model.predict_csv(normalize_csv(payload, require_order_time=True)).scores for payload in (vi, en))
        self.assertEqual(len(first), 20)
        self.assertTrue(first.equals(second))

    def test_batch_policy_applies_to_each_row_before_locked_imputation(self):
        model = load_predictor(ROOT)
        header = "purchase_date,purchase_hour," + ",".join(CANDIDATES[2:])
        payload = (header + "\n12/12/2026,14:25,420.5,18.4,2,,\n14/12/2026,09:15,310,20,1,800,7744\n").encode()
        actual = model.predict_csv(normalize_csv(payload, require_order_time=True)).scores
        self.assertEqual(actual[WEEKEND].tolist(), [1, 0])
        expected = model.predict_csv((",".join(CANDIDATES) + "\n14,1,420.5,18.4,2,,\n"
                                      "9,0,310,20,1,800,7744\n").encode()).scores
        self.assertTrue(actual.equals(expected))
        for row, message in (
            ("12/12/2026,14:25,420.5,18.4,,,", "Dòng dữ liệu 2 thiếu 3 đặc trưng"),
            (",14:25,420.5,18.4,2,800,7744", "Dòng dữ liệu 2 thiếu.*Ngày đặt hàng"),
            ("12/12/2026,,420.5,18.4,2,800,7744", "Dòng dữ liệu 2 thiếu.*Giờ đặt"),
            ("12/12/2026,25:00,420.5,18.4,2,800,7744", "Dòng dữ liệu 2: Giờ đặt không hợp lệ"),
        ):
            source = payload.splitlines()[:2] + [row.encode()]
            with self.subTest(row=row), self.assertRaisesRegex(InputError, message):
                normalize_csv(b"\n".join(source), require_order_time=True)
        with self.assertRaisesRegex(InputError, "Thiếu cột bắt buộc: Ngày đặt hàng"):
            normalize_csv((",".join(CANDIDATES) + "\n").encode(), require_order_time=True)

    def test_order_explanation_matches_score_input_values_and_fitted_medians(self):
        predictor = load_predictor(ROOT)
        medians = fitted_medians(predictor.pipeline.named_steps["preprocess"])
        low, high = (predictor.predict_one(dict(zip(CANDIDATES, [12, 0, distance, 16.6, 1, "",
                                                                ""], strict=True)))
                     for distance in (0, 4000))
        first, second = (order_explanation(result.explanation, result.scores.iloc[0], medians)
                         for result in (low, high))
        self.assertIn("thấp hơn ngưỡng", first.classification)
        self.assertIn("cao hơn ngưỡng", second.classification)
        self.assertTrue(any(item.startswith("Khoảng cách (km): 0,00") for item in first.decreases))
        self.assertTrue(any(item.startswith("Khoảng cách (km): 4.000,00") for item in second.increases))
        self.assertIn("giảm điểm so với mức nền", first.classification)
        self.assertIn("tăng điểm so với mức nền", second.classification)
        for info in (first, second):
            labels = " ".join((*info.increases, *info.decreases, *info.other_imputed))
            self.assertIn("Trọng lượng (g): thiếu, dùng trung vị 800,00", labels)
            self.assertIn("Thể tích (cm³): thiếu, dùng trung vị 7.744,00", labels)
        self.assertEqual(first.action, "Theo dõi tiến độ theo lịch giao đã cam kết.")
        self.assertIn("4.000,00 km", second.action)
        boundary = high.scores.iloc[0].copy()
        boundary["risk_score"] = boundary["official_threshold"]
        self.assertIn("bằng ngưỡng", order_explanation(high.explanation, boundary, medians).classification)

    def test_order_follow_up_branches_use_only_observed_positive_evidence_for_flagged_orders(self):
        values = dict(zip(CANDIDATES, [14, 1, 455, 0, 1, 800, 7744], strict=True))
        order = {**values, "risk_score": .15, "official_threshold": .08, "flagged_at_official_threshold": True}

        def explain(effects, *, missing=(), **changes):
            rows = pd.DataFrame({
                "feature": CANDIDATES, "log_odds_contribution": [effects.get(field, 0.0) for field in CANDIDATES],
                "imputed": [field in missing for field in CANDIDATES],
            })
            inputs = {**order, **{field: None for field in missing}, **changes}
            return order_explanation(rows, inputs, values)

        for field, clue in (
            (HOUR, "14 giờ"), (WEEKEND, "cuối tuần"), (DISTANCE, "455,00 km"),
            (FREIGHT, "0,00 BRL"), (ITEM_COUNT, "1 dòng mặt hàng"), (WEIGHT, "800,00 g"), (VOLUME, "7.744,00 cm³"),
        ):
            with self.subTest(field=field):
                insight = explain({field: .7})
                self.assertIn(clue, insight.action)
                self.assertIn("mức tăng lớn nhất", insight.increases[0])
                self.assertIn("mức nền của mô hình", insight.classification)
        self.assertNotIn("gom đơn", explain({ITEM_COUNT: .7}).action)
        self.assertIn("soạn của 3 dòng mặt hàng", explain({ITEM_COUNT: .7}, **{ITEM_COUNT: 3}).action)
        self.assertIn("Khoảng cách ghi nhận là 0 km", explain({DISTANCE: .8}, **{DISTANCE: 0}).action)
        self.assertIn("ngày thường", explain({WEEKEND: .8}, **{WEEKEND: 0}).action)

        observed = explain({WEIGHT: .9, DISTANCE: .6}, missing=(WEIGHT,))
        self.assertIn("455,00 km", observed.action)
        self.assertIn("trọng lượng (g) thực tế", observed.action)
        self.assertNotIn("800,00", observed.action)
        missing = explain({WEIGHT: .9, VOLUME: .5, DISTANCE: -.3}, missing=(WEIGHT, VOLUME))
        self.assertIn("trọng lượng (g), thể tích (cm³) thực tế", missing.action)
        self.assertNotIn("455", missing.action)
        self.assertIn("thiếu, dùng trung vị", missing.increases[0])
        for effects in ({}, {DISTANCE: -.8}, {DISTANCE: .001, FREIGHT: -.02}):
            with self.subTest(effects=effects):
                self.assertIn("trạng thái xử lý và thời điểm bàn giao", explain(effects).action)
        self.assertIn("thay đổi rất ít", explain({}).classification)
        for effects in ({}, {WEIGHT: 1}, {ITEM_COUNT: 1}, {DISTANCE: -.8}):
            below = explain(effects, missing=(WEIGHT,), risk_score=np.nextafter(.08, 0),
                            flagged_at_official_threshold=False)
            self.assertEqual(below.action, "Theo dõi tiến độ theo lịch giao đã cam kết.")
            self.assertIn("thấp hơn ngưỡng", below.classification)
    def test_csv_normalizes_column_order_whitespace_dialect_and_blank_excel_columns(self):
        model = load_predictor(ROOT)
        order = tuple(reversed(CANDIDATES))
        row = ["6800", "950", "2", "18,40", "420,5", "0", "14"]
        expected = model.predict_csv(b"purchase_hour,is_weekend_order,seller_customer_distance_km,freight_value,"
                                     b"item_count,order_weight_g,order_volume_cm3\n14,0,420.5,18.40,2,950,6800\n").scores
        for delimiter, names in (
            (";", [CSV_LABELS[name] for name in order]),
            (",", list(order)), ("\t", list(order)), ("|", list(order)),
        ):
            with self.subTest(delimiter=delimiter):
                stream = io.StringIO(newline="")
                writer = csv.writer(stream, delimiter=delimiter)
                writer.writerow(["  " + name.upper().replace(" ", "  ") + " " for name in names] + ["Unnamed: 7", ""])
                writer.writerow(row + ["  "])
                normalized = normalize_csv(stream.getvalue().encode("utf-8-sig"))
                raw = parse_csv(normalized)
                self.assertEqual(tuple(raw.columns), CANDIDATES)
                self.assertTrue(model.predict_csv(normalized).scores.equals(expected))

    def test_csv_reports_missing_duplicate_and_nonempty_extra_columns(self):
        header = ";".join(CANDIDATES)
        cases = (
            (";".join(CANDIDATES[:-1]) + "\n", "Thiếu cột bắt buộc.*Thể tích"),
            (header + ";Giờ đặt hàng\n", "Tên cột bị trùng.*Giờ đặt hàng"),
            (header + ";Ghi chú\n14;0;420,5;18,4;2;950;6800;Đơn A\n", "Dòng dữ liệu 1.*Ghi chú"),
            (header + "\n14;0;420,5\n", "Dòng dữ liệu 1 có sai số ô"),
        )
        for source, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(InputError, message):
                normalize_csv(source.encode())
        with self.assertRaises(InputError) as error:
            load_predictor(ROOT).predict_csv(normalize_csv(
                (header + "\n14;0;420,5;sai;2;950;6800\n").encode()))
        self.assertIn("Dòng dữ liệu 1, cột Phí vận chuyển (BRL) phải là số", user_error(error.exception))


if __name__ == "__main__":
    unittest.main()
