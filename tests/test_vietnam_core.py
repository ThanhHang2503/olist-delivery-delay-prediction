"""TASK 19.4 tests using the approved local references and frozen Olist inference."""

import json
import math
import shutil
import socket
import subprocess
import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal, localcontext
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

import pandas as pd
from scipy.special import expit

from src.feature_engineering.features import CANDIDATES, DISTANCE, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND
from src.streamlit_core.inputs import InputError, validate_orders
from src.streamlit_core.model import ArtifactError, load_predictor
from src.streamlit_core.ui_explanation import fitted_medians
from src.streamlit_core.vietnam_input import VietnamOrder, predict_vietnam_order, prepare_vietnam_order
from src.streamlit_core.vietnam_reference import ARTIFACTS, DATA, FX_DEFAULT, REPORTS, load_vietnam_references

ROOT = Path(__file__).resolve().parents[1]
ORDER = VietnamOrder("12/12/2026", "10:30", "province", "01", "79",
                     freight_vnd=45000, item_count=2, order_weight_g=750, order_volume_cm3=3200)
MANUAL = replace(ORDER, distance_method="manual", origin_code=None, destination_code=None, distance_km=300)


class VietnamCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.references = load_vietnam_references(ROOT)
        cls.predictor = load_predictor(ROOT)

    def prepare(self, order=ORDER, **options):
        return prepare_vietnam_order(self.references, order, **options)

    def predict(self, order=ORDER, **options):
        return predict_vietnam_order(self.predictor, self.prepare(order, **options))

    def test_artifact_schema_scope_and_cached_read(self):
        self.assertEqual(len(self.references.provinces), 34)
        self.assertEqual(len(self.references.routes), 1122)
        self.assertEqual(len(self.references.carriers), 42)
        self.assertEqual(list(self.references.feature_ranges), list(CANDIDATES))
        with patch.object(Path, "read_bytes", side_effect=AssertionError("Unexpected repeated read")):
            self.assertIs(load_vietnam_references(ROOT / "docs" / ".."), self.references)
        with self.assertRaises(TypeError):
            self.references.provinces["00"] = None

    def test_checksum_rejects_modified_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / REPORTS).mkdir(parents=True)
            (root / DATA).mkdir(parents=True)
            for name in ("data_sources_manifest.json", "routing_manifest.json"):
                shutil.copyfile(ROOT / REPORTS / name, root / REPORTS / name)
            for name in ARTIFACTS:
                shutil.copyfile(ROOT / DATA / name, root / DATA / name)
            file = root / DATA / "vietnam_carrier_reference.csv"
            file.write_bytes(file.read_bytes() + b"\n")
            with self.assertRaisesRegex(ArtifactError, "SHA-256"):
                load_vietnam_references(root)

    def test_route_uses_directed_pair_and_preserves_haversine(self):
        forward = self.prepare()
        reverse = self.prepare(replace(ORDER, origin_code="79", destination_code="01"))
        self.assertEqual(forward.route.origin_code, "01")
        self.assertEqual(reverse.route.origin_code, "79")
        self.assertEqual(forward.model_inputs()[DISTANCE], forward.route.haversine_km)
        self.assertEqual(forward.model_inputs()[DISTANCE], reverse.model_inputs()[DISTANCE])
        self.assertNotEqual(forward.route.road_distance_km, reverse.route.road_distance_km)
        self.assertEqual(self.predict().risk_score, self.predict(
            replace(ORDER, origin_code="79", destination_code="01")).risk_score)

    def test_same_province_requires_explicit_distance(self):
        order = replace(ORDER, destination_code="01")
        result = self.prepare(order)
        self.assertEqual(result.status, "invalid")
        with self.assertRaisesRegex(InputError, "Đơn nội tỉnh"):
            result.model_inputs()
        supplied = self.prepare(replace(order, distance_km="10,5"))
        self.assertEqual(supplied.model_inputs()[DISTANCE], 10.5)
        self.assertIsNone(supplied.route)

    def test_manual_distance_does_not_infer_route(self):
        self.assertEqual(self.prepare(MANUAL).model_inputs()[DISTANCE], 300)
        for order in (MANUAL, replace(MANUAL, origin_code="01", destination_code="79")):
            result = self.predict(order)
            self.assertIsNone(result.route)
            self.assertEqual(result.route_reference_status, "no_matching_reference")
        invalid = self.prepare(replace(ORDER, destination_code="00"))
        self.assertEqual(invalid.status, "invalid")

    def test_default_and_experimental_fx_precision(self):
        prepared = self.prepare(replace(ORDER, freight_vnd="45000,79"))
        rate_2018 = self.references.rate_history[2018]["vnd_per_brl"]
        override = self.prepare(vnd_per_brl=rate_2018)
        with localcontext() as context:
            context.prec = 40
            self.assertEqual(prepared.model_inputs()[FREIGHT], float(Decimal("45000.79") / FX_DEFAULT))
            self.assertEqual(override.model_inputs()[FREIGHT], float(Decimal("45000") / Decimal(rate_2018)))
        self.assertEqual(self.prepare().vnd_per_brl, FX_DEFAULT)
        self.assertEqual({r["rate_type"] for r in self.references.rate_history.values()},
                         {"annual_average", "deployment_daily_cross"})
        for bad in (0, "Infinity", -1):
            with self.assertRaises(InputError):
                self.prepare(vnd_per_brl=bad)

    def test_schema_and_temporal_features(self):
        inputs = self.prepare().model_inputs()
        self.assertEqual(tuple(inputs), CANDIDATES)
        self.assertEqual((inputs[HOUR], inputs[WEEKEND]), (10, 1))
        monday = self.prepare(replace(ORDER, purchase_date="14/12/2026", purchase_time="23:59")).model_inputs()
        self.assertEqual((monday[HOUR], monday[WEEKEND]), (23, 0))
        typed = validate_orders(pd.DataFrame([inputs]))
        self.assertEqual(typed.dtypes.astype(str).tolist(), ["Int64", "Int64", "float64", "float64",
                                                           "Int64", "float64", "float64"])

    def test_missing_policy_and_fitted_imputation(self):
        order = replace(MANUAL, distance_km="", order_weight_g=None)
        prepared = self.prepare(order)
        self.assertEqual((prepared.provided_count, prepared.status), (5, "missing"))
        self.assertIsNone(prepared.model_inputs()[DISTANCE])
        self.assertIsNone(prepared.model_inputs()[WEIGHT])
        result = self.predict(order)
        imputed = {x.feature: x.value for x in result.explanation if x.imputed}
        median = fitted_medians(self.predictor.pipeline.named_steps["preprocess"])
        self.assertEqual(imputed, {DISTANCE: median[DISTANCE], WEIGHT: median[WEIGHT]})
        too_many = self.prepare(replace(order, order_volume_cm3=None))
        self.assertEqual((too_many.provided_count, too_many.status), (4, "invalid"))
        with self.assertRaisesRegex(InputError, "4/7"):
            predict_vietnam_order(self.predictor, too_many)

    def test_invalid_input_is_not_missing(self):
        invalid = (
            ("purchase_date", "", WEEKEND), ("purchase_date", "31/02/2026", WEEKEND),
            ("purchase_time", "24:01", HOUR), ("distance_km", -1, DISTANCE),
            ("freight_vnd", "NaN", FREIGHT), ("freight_vnd", "1e400", FREIGHT),
            ("order_weight_g", -1, WEIGHT), ("order_volume_cm3", 0, VOLUME),
            ("item_count", "1,5", ITEM_COUNT),
        )
        for field, value, feature in invalid:
            with self.subTest(field=field, value=value):
                result = self.prepare(replace(MANUAL, **{field: value}))
                self.assertEqual(next(c.status for c in result.checks if c.feature == feature), "invalid")
                with self.assertRaises(InputError):
                    predict_vietnam_order(self.predictor, result)

    def test_domain_edges_and_no_clipping(self):
        bounds = self.references.feature_ranges[DISTANCE]
        scenarios = [(bounds.minimum, "outside_p01_p99"), (bounds.p01, "within_p01_p99"),
                     (bounds.p99, "within_p01_p99"), (bounds.maximum, "outside_p01_p99"),
                     (4000, "outside_min_max")]
        for value, expected in scenarios:
            with self.subTest(distance=value):
                order = replace(MANUAL, distance_km=value)
                prepared = self.prepare(order)
                self.assertEqual(prepared.model_inputs()[DISTANCE], value)
                self.assertEqual(next(c.status for c in prepared.checks if c.feature == DISTANCE), expected)
                self.assertEqual(self.predict(order).domain_status, expected)

    def test_pipeline_parity_and_locked_classification(self):
        for order in (ORDER, MANUAL, replace(MANUAL, freight_vnd=None), replace(MANUAL, distance_km=4000)):
            with self.subTest(order=order):
                prepared = self.prepare(order)
                frame = validate_orders(pd.DataFrame([prepared.model_inputs()]))
                expected = self.predictor.pipeline.predict_proba(frame)[0, 1]
                result = predict_vietnam_order(self.predictor, prepared)
                self.assertEqual(result.threshold, 0.07923154557075505)
                self.assertEqual(result.risk_score, expected)
                self.assertEqual(result.flagged, expected >= result.threshold)
                self.assertEqual(result.classification, "Có nguy cơ giao trễ" if result.flagged else "Không giao trễ")

    def test_explanation_reconstruction_and_vnd_display(self):
        for order in (ORDER, replace(ORDER, freight_vnd=None)):
            result = self.predict(order)
            self.assertEqual({x.feature for x in result.explanation}, set(CANDIDATES))
            self.assertAlmostEqual(expit(result.intercept + math.fsum(x.log_odds_contribution
                                                                     for x in result.explanation)),
                                   result.risk_score, places=14)
            fee = next(x for x in result.explanation if x.feature == FREIGHT)
            self.assertEqual(fee.label, "Phí vận chuyển (VND)")
            self.assertTrue(all("BRL" not in x.label for x in result.explanation))
            self.assertEqual(fee.imputed, order.freight_vnd is None)
            if fee.imputed:
                medians = fitted_medians(self.predictor.pipeline.named_steps["preprocess"])
                with localcontext() as context:
                    context.prec = 40
                    self.assertEqual(fee.value, Decimal(str(medians[FREIGHT])) * FX_DEFAULT)
            else:
                self.assertEqual(fee.value, Decimal("45000"))

    def test_no_route_does_not_invent_road_metrics(self):
        key = "01", "79"
        known = self.references.lookup_route(*key)
        unavailable = replace(known, status="NO_ROUTE", road_distance_km=None,
                              driving_duration_hours=None, detour_ratio=None)
        refs = replace(self.references, routes=MappingProxyType({key: unavailable}))
        order = prepare_vietnam_order(refs, ORDER)
        result = predict_vietnam_order(self.predictor, order)
        self.assertEqual(result.route_reference_status, "no_matching_reference")
        self.assertIsNone(result.route.road_distance_km)
        self.assertEqual(order.model_inputs()[DISTANCE], known.haversine_km)
        self.assertEqual(result.risk_score, self.predict().risk_score)
        self.assertIsNone(self.references.lookup_route("01", "01"))

    def test_ghn_fee_and_transit_require_confirmed_classes(self):
        ghn = self.references.lookup_carrier("GHN", "Giao hàng GHN", origin_scope="Hà Nội, phường/xã TP.HCM",
                                            route_class="Nội tỉnh", destination_class="Nội thành", weight_g=1000)
        fee, transit = ghn.tariffs[0], ghn.transit[0]
        self.assertEqual((fee["base_fee_vnd"], fee["increment_fee_vnd"]), ("21000", "2500"))
        self.assertEqual((transit["transit_min"], transit["transit_limit"]), ("1", "5"))
        self.assertEqual(self.references.lookup_carrier("GHN", "Giao hàng GHN", weight_g=1000).status,
                         "no_matching_reference")

    def test_ghtk_weight_limit_and_source_conditions(self):
        query = {"origin_scope": "Gửi từ Hà Nội hoặc TP.HCM", "route_class": "Nội tỉnh",
                 "destination_class": "Xã"}
        ghtk = self.references.lookup_carrier("GHTK", "Express", weight_g=19999, **query)
        self.assertEqual((ghtk.tariffs[0]["base_fee_vnd"], ghtk.tariffs[0]["vat"]), ("30000", "included"))
        self.assertEqual((ghtk.transit[0]["transit_start"], ghtk.transit[0]["transit_max"]), ("pickup", "3"))
        self.assertTrue(any("cộng 1 ngày" in x["condition"] for x in ghtk.conditions))
        self.assertEqual(self.references.lookup_carrier("GHTK", "Express", weight_g=20000, **query).status,
                         "no_matching_reference")
        self.assertFalse(self.references.lookup_carrier("GHTK", "Express", weight_g=1000).tariffs)
        with self.assertRaises(ValueError):
            self.references.lookup_carrier("GHTK", "Express", weight_g=-10)

    def test_offline_scoring_with_network_and_process_launch_blocked(self):
        blocked = AssertionError("Pha suy luận offline không được kết nối hoặc gọi tiến trình.")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / REPORTS).mkdir(parents=True)
            (root / DATA).mkdir(parents=True)
            for name in ("data_sources_manifest.json", "routing_manifest.json"):
                shutil.copyfile(ROOT / REPORTS / name, root / REPORTS / name)
            for name in ARTIFACTS:
                shutil.copyfile(ROOT / DATA / name, root / DATA / name)
            with (patch.object(socket.socket, "connect", side_effect=blocked),
                  patch.object(socket.socket, "connect_ex", side_effect=blocked),
                  patch.object(subprocess, "Popen", side_effect=blocked)):
                references = load_vietnam_references(root)
                predictor = load_predictor(ROOT)
                result = predict_vietnam_order(predictor, prepare_vietnam_order(references, ORDER))
                self.assertEqual(result.route_reference_status, "available")
                self.assertEqual(result.risk_score, self.predict().risk_score)


if __name__ == "__main__":
    unittest.main()
