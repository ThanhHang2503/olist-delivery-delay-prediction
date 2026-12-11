"""Feature policies, seller aggregation, and three-table integration tests."""

import math
import unittest
from copy import deepcopy

import numpy as np
import pandas as pd

from src.feature_engineering.build_features import DEFAULT_CONFIG, config_for_run
from src.feature_engineering.feature_audit import availability_table, item_aggregation_audit
from src.feature_engineering.features import (
    ACTUAL, CANDIDATES, CONFIRMED, DISTANCE, FREIGHT, HOUR, ITEM_COUNT, LAT, LON, METADATA, ORDER_ID, PURCHASE,
    STATUS, TARGET, VOLUME, WEEKEND, WEIGHT, ZIP, aggregate_seller_distances, checked_haversine, make_feature_dataset,
    order_distances, temporal_features, validate_feature_policy, validate_feature_sets,
)


class FeatureTimeTests(unittest.TestCase):
    def test_midnight_last_minute_and_all_weekdays(self):
        observed = [
            "2018-04-02 00:00:00", "2018-04-03 23:59:59", "2018-04-04 07:00:00", "2018-04-05 15:00:00",
            "2018-04-06 23:00:00", "2018-04-07 00:00:00", "2018-04-08 23:59:00",
        ]
        features = temporal_features(pd.Series(observed))
        self.assertEqual(features[HOUR].tolist(), [0, 23, 7, 15, 23, 0, 23])
        self.assertEqual(features[WEEKEND].tolist(), [0, 0, 0, 0, 0, 1, 1])

    def test_timestamp_missing_fails(self):
        with self.assertRaisesRegex(ValueError, "complete"):
            temporal_features(pd.Series([None]))


class DistanceTests(unittest.TestCase):
    def test_coincident_and_angular_controls(self):
        self.assertEqual(float(checked_haversine(-23.55, -46.63, -23.55, -46.63)), 0)
        self.assertAlmostEqual(float(checked_haversine(0, 0, 0, 1)), 111.1950802335329, places=10)
        self.assertAlmostEqual(float(checked_haversine(0, 0, 0, 180)), math.pi * 6371.0088, places=8)

    def test_missing_invalid_and_infinite_coordinates(self):
        sample = checked_haversine([0, np.nan, 91, 0], [0, 0, 0, np.inf], [1, 1, 1, 1], [1, 1, 1, 1])
        self.assertTrue(math.isfinite(sample[0]))
        self.assertTrue(np.isnan(sample[1:]).all())
        self.assertTrue(math.isnan(float(checked_haversine(0, -181, 1, 1))))

    def test_seller_count_distinct_weighted_and_partial_missing(self):
        pairs = pd.DataFrame({
            ORDER_ID: ["single", "multi", "multi", "partial", "partial"],
            "seller_id": ["s1", "s1", "s2", "s1", "s3"],
            "seller_items": [3, 1, 2, 4, 1], "distance_km": [60, 100, 400, 200, np.nan],
            "customer_geo_available": [True] * 5, "seller_geo_available": [True, True, True, True, False],
        })
        result = aggregate_seller_distances(pairs)
        self.assertEqual(result.loc["single", ["maximum", "mean", "item_weighted_mean"]].tolist(), [60, 60, 60])
        self.assertEqual(result.loc["multi", ["maximum", "mean", "item_weighted_mean"]].tolist(), [400, 250, 300])
        self.assertEqual(result.loc["partial", "usable_seller_pairs"], 1)
        self.assertTrue(result.loc["partial", ["maximum", "mean", "item_weighted_mean"]].isna().all())

    def test_duplicate_seller_route_rejected(self):
        values = pd.DataFrame({ORDER_ID: ["o1", "o1"], "seller_id": ["s1", "s1"]})
        with self.assertRaisesRegex(ValueError, "non-unique"):
            aggregate_seller_distances(values)


class FeatureIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.orders = pd.DataFrame({
            ORDER_ID: ["o1", "o2"], PURCHASE: ["2018-01-06 00:00:00", "2018-01-08 23:59:00"],
            ACTUAL: ["2018-01-09 10:00:00", "2018-01-11 14:00:00"],
            TARGET: pd.Series([1, 0], dtype="Int8"),
            "customer_geo_available": [True, True], "customer_zip_code_prefix": ["00001", "00001"],
            "customer_state": ["SP", "SP"], "candidate_geo_inputs_complete": [True, False],
            ITEM_COUNT: pd.Series([2, 1], dtype="Int64"), FREIGHT: [2.0, np.nan],
            WEIGHT: [20.0, np.nan], VOLUME: [48.0, np.nan],
        })
        self.items = pd.DataFrame({
            ORDER_ID: ["o1", "o1", "o2"], "order_item_id": [1, 2, 1], "seller_id": ["s1", "s1", "s2"],
            "seller_zip_code_prefix": ["00002", "00002", "00003"], "seller_state": ["SP", "SP", "RJ"],
            "seller_geo_available": [True, True, False], "product_id": ["p1", "p1", "p2"],
            FREIGHT: [0.0, 2.0, np.nan], "product_weight_g": [10.0, 10.0, np.nan],
            "product_length_cm": [2.0, 2.0, 2.0], "product_height_cm": [3.0, 3.0, np.nan],
            "product_width_cm": [4.0, 4.0, 4.0],
        })
        self.zip = pd.DataFrame({ZIP: ["00001", "00002", "00003"], LAT: [0., 0., 0.], LON: [0., 1., 1.],
                                 "reference_state": ["SP", "SP", "SP"]})

    def test_pipeline_cardinality_state_mismatch_and_target_invariance(self):
        distances = order_distances(self.orders, self.items, self.zip)
        feature = make_feature_dataset(self.orders, distances, "maximum")
        self.assertEqual(list(feature.columns), [*METADATA, *CANDIDATES])
        self.assertEqual(feature[ORDER_ID].tolist(), ["o1", "o2"])
        self.assertEqual(feature[TARGET].tolist(), [1, 0])
        self.assertEqual(distances.loc["o1", "sellers"], 1)
        self.assertEqual(distances.loc["o1", "item_rows"], 2)
        self.assertTrue(pd.isna(feature[DISTANCE].iloc[1]))
        self.assertTrue(pd.isna(feature[FREIGHT].iloc[1]))
        np.testing.assert_allclose(feature[DISTANCE].iloc[0], 111.1950802335329)

    def test_conflicting_zip_and_item_keys_do_not_multiply_join_rows(self):
        with self.assertRaisesRegex(ValueError, "ZIP reference"):
            order_distances(self.orders, self.items, pd.concat([self.zip, self.zip.iloc[:1]], ignore_index=True))
        with self.assertRaisesRegex(ValueError, "order items"):
            order_distances(self.orders, pd.concat([self.items, self.items.iloc[:1]], ignore_index=True), self.zip)

    def test_approved_aggregates_repeat_products_and_strict_missing_totals(self):
        evidence = item_aggregation_audit(self.orders, self.items).set_index("check")["count"]
        self.assertEqual(evidence["zero_freight_item_rows_retained"], 1)
        self.assertEqual(evidence["order_rows_where_distinct_products_differs_from_item_count"], 1)
        self.assertEqual(evidence["freight_value_missing"], 1)
        self.assertEqual(evidence["order_weight_g_missing"], 1)
        self.assertEqual(evidence["order_volume_cm3_missing"], 1)
        damaged = self.orders.copy()
        damaged.loc[1, FREIGHT] = 0.0
        with self.assertRaisesRegex(ValueError, "reconciliation failed"):
            item_aggregation_audit(damaged, self.items)

    def test_forbidden_columns_and_unconfirmed_statuses(self):
        config = config_for_run(DEFAULT_CONFIG)
        self.assertEqual(tuple(config["feature_sets"]["confirmed"]), CONFIRMED)
        self.assertEqual(tuple(config["feature_sets"]["extended"]), CANDIDATES)
        availability = availability_table().set_index("feature")["cutoff_availability"].to_dict()
        self.assertEqual(availability, STATUS)
        self.assertEqual([availability[n] for n in (DISTANCE, FREIGHT, ITEM_COUNT, WEIGHT, VOLUME)],
                         ["UNKNOWN", "UNKNOWN", "ASSUMED", "ASSUMED", "ASSUMED"])
        for column in (ACTUAL, PURCHASE, TARGET, ORDER_ID, "order_status", "product_id", DISTANCE):
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, "forbidden"):
                validate_feature_sets({"confirmed": [HOUR, column], "extended": list(CANDIDATES)})


class ApprovedFeaturePolicyTests(unittest.TestCase):
    def setUp(self):
        self.config = config_for_run(DEFAULT_CONFIG)

    def test_set_a_is_control_and_set_b_is_conditional_main_research(self):
        policy = self.config["feature_set_policy"]
        self.assertEqual(self.config["status"], "APPROVED")
        self.assertEqual((policy["confirmed"]["label"], policy["confirmed"]["research_role"]), ("A", "control"))
        self.assertEqual((policy["extended"]["label"], policy["extended"]["research_role"]),
                         ("B", "conditional_main_research"))
        self.assertFalse(policy["extended"]["automatic_live_inference"])

    def test_set_b_cannot_be_unconditional_or_activated_automatically(self):
        for key, value in (("automatic_live_inference", True), ("use_condition", "always_live")):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "conditional Set B"):
                config = deepcopy(self.config)
                config["feature_set_policy"]["extended"][key] = value
                validate_feature_policy(config)

    def test_comparison_rejects_per_set_deletion_and_test_selection(self):
        for key in ("drop_orders_for_missing_extended_features", "select_using_test_or_full_period_eda"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "shared TASK 06"):
                config = deepcopy(self.config)
                config["comparison_policy"][key] = True
                validate_feature_policy(config)


if __name__ == "__main__":
    unittest.main()

