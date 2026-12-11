"""TASK 04 candidate policy, grain, and model-input contract tests."""

import unittest

import pandas as pd

from src.data_processing.build_target import (
    ACTUAL, APPROVAL, CARRIER, ESTIMATE, PURCHASE, cohort_and_labels, inspect_times,
)
from src.data_processing.clean_data import (
    DIMENSIONS, FREIGHT, GEO, LAT, LON, WEIGHT, ZIP, audit_duplicates, clean_measure, geographic_reference,
    normalize_zip,
)
from src.data_processing.integrate_data import checked_left, integrate
from src.data_processing.preparation_schema import FORBIDDEN, ORDER_SCHEMA, record_column_roles
from src.data_processing.run_data_preparation import DEFAULT_CONFIG, configuration


class TargetTests(unittest.TestCase):
    def evaluate(self, actual, estimate="2018-05-03 00:00:00", rule="calendar_date",
                 status="delivered", approval=None, carrier=None):
        frame = pd.DataFrame({
            PURCHASE: ["2018-05-01 09:00:00"], ACTUAL: [actual], ESTIMATE: [estimate],
            APPROVAL: [approval], CARRIER: [carrier], "order_status": [status],
        })
        frame, _, malformed, chronology, _ = inspect_times(frame)
        result, _, _, _ = cohort_and_labels(frame, chronology, rule)
        return result.is_delayed.iloc[0], bool(result.intermediate_chronology_flag.iloc[0]), malformed.any(axis=None)

    def test_early_delivery(self):
        self.assertEqual(self.evaluate("2018-05-02 23:59:59")[0], 0)

    def test_same_day_calendar_and_timestamp(self):
        actual = "2018-05-03 12:00:00"
        self.assertEqual(self.evaluate(actual)[0], 0)
        self.assertEqual(self.evaluate(actual, rule="timestamp")[0], 1)

    def test_late_delivery(self):
        self.assertEqual(self.evaluate("2018-05-04 00:00:00")[0], 1)

    def test_missing_and_malformed_label_sources(self):
        self.assertTrue(pd.isna(self.evaluate(None)[0]))
        self.assertTrue(pd.isna(self.evaluate("2018-05-03 00:00:00", estimate=None)[0]))
        label, _, malformed = self.evaluate("not-a-timestamp")
        self.assertTrue(pd.isna(label))
        self.assertTrue(malformed)

    def test_label_chronology_invalidates_label(self):
        self.assertTrue(pd.isna(self.evaluate("2018-05-01 08:59:59")[0]))
        self.assertTrue(pd.isna(self.evaluate("2018-05-03 08:59:59", estimate="2018-04-30 00:00:00")[0]))

    def test_same_day_estimate_midnight_is_valid(self):
        self.assertEqual(self.evaluate("2018-05-01 12:00:00", estimate="2018-05-01 00:00:00")[0], 0)

    def test_intermediate_flag_preserves_label(self):
        label, flagged, _ = self.evaluate("2018-05-04 12:00:00", approval="2018-05-03 13:00:00",
                                         carrier="2018-05-03 10:00:00")
        self.assertEqual(label, 1)
        self.assertTrue(flagged)

    def test_non_delivered_pair_stays_unlabeled(self):
        self.assertTrue(pd.isna(self.evaluate("2018-05-03 08:00:00", status="shipped")[0]))


class CleaningAndIntegrationTests(unittest.TestCase):
    def test_zero_freight_and_invalid_physical_values(self):
        values = pd.Series(["0", "-1", "inf", "bad", None, "10"], dtype="string")
        shipping, ship_invalid = clean_measure(values, positive=False)
        physical, physical_invalid = clean_measure(values, positive=True)
        self.assertEqual(shipping.iloc[0], 0.0)
        self.assertTrue(pd.isna(physical.iloc[0]))
        self.assertEqual(list(ship_invalid), [False, True, True, True, False, False])
        self.assertEqual(list(physical_invalid), [True, True, True, True, False, False])

    def test_exact_duplicate_and_conflicting_keys(self):
        frame = pd.DataFrame({"id": ["a", "a"], "value": ["same", "same"]})
        unique, audit = audit_duplicates(frame, ["id"], "test")
        self.assertEqual((len(unique), audit["exact_duplicate_surplus"]), (1, 1))
        frame.loc[1, "value"] = "conflict"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            audit_duplicates(frame, ["id"], "test")
        frame.loc[1, "id"] = None
        with self.assertRaisesRegex(ValueError, "missing"):
            audit_duplicates(frame, ["id"], "test")

    def test_join_rejects_duplicate_lookup_key(self):
        left = pd.DataFrame({"order_id": ["a"], "key": ["x"]})
        right = pd.DataFrame({"key": ["x", "x"]})
        with self.assertRaisesRegex(ValueError, "many_to_one violated"):
            checked_left(left, right, "key", "many_to_one", "test", [], "order", ["order_id"])

    def test_zip_median_dedup_and_conflicting_states(self):
        geo = pd.DataFrame({
            "geolocation_zip_code_prefix": ["1", "00001", "1", "1", "2", "2", "3"],
            "geolocation_lat": ["-12", "-12", "-16", "-20", "-12", "-14", "40"],
            "geolocation_lng": ["-45", "-45", "-45", "-45", "-45", "-45", "-45"],
            "geolocation_state": ["SP", "SP", "SP", "SP", "SP", "RJ", "SP"],
        }, dtype="string")
        distinct, _ = audit_duplicates(geo, ["geolocation_zip_code_prefix"], GEO, nonunique=True)
        reference, _, _, _, details = geographic_reference(geo, distinct, configuration(DEFAULT_CONFIG)["geo"])
        self.assertEqual(reference[ZIP].tolist(), ["00001"])
        self.assertEqual(reference[LAT].tolist(), [-16.0])
        self.assertEqual(details["zips_with_multiple_states"], 1)
        self.assertEqual(details["raw_outside_box_within_math"], 1)
        self.assertTrue(pd.isna(normalize_zip(pd.Series(["bad"], dtype="string")).iloc[0]))

    def test_multi_item_seller_missing_product_unmatched_zip_and_no_item(self):
        orders = pd.DataFrame({"order_id": ["o1", "o2"], "customer_id": ["c1", "c2"]}, dtype="string")
        items = pd.DataFrame({
            "order_id": ["o1", "o1"], "order_item_id": ["1", "2"], "product_id": ["p1", "missing"],
            "seller_id": ["s1", "s2"], FREIGHT: ["0", "5"],
        }, dtype="string")
        products = pd.DataFrame({
            "product_id": ["p1"], WEIGHT: ["10"], **{col: ["2"] for col in DIMENSIONS},
        }, dtype="string")
        customers = pd.DataFrame({
            "customer_id": ["c1", "c2"], "customer_zip_code_prefix": ["1", "1"], "customer_state": ["SP", "SP"],
        }, dtype="string")
        sellers = pd.DataFrame({
            "seller_id": ["s1", "s2"], "seller_zip_code_prefix": ["1", "9"], "seller_state": ["SP", "SP"],
        }, dtype="string")
        reference = pd.DataFrame({ZIP: pd.Series(["00001"], dtype="string"), "reference_state": ["SP"],
                                  LAT: [-18.0], LON: [-44.0]})
        prepared, support, audit, _, _ = integrate(
            orders, items, products, customers, sellers, reference, reference.set_index(ZIP),
            pd.Index(["00001"]), configuration(DEFAULT_CONFIG)["geo"],
        )
        self.assertEqual(len(prepared), 2)
        self.assertEqual(prepared.loc[0, "item_count"], 2)
        self.assertEqual(prepared.loc[0, "seller_count"], 2)
        self.assertEqual(set(support.seller_id), {"s1", "s2"})
        self.assertEqual(prepared.loc[0, FREIGHT], 5)
        self.assertTrue(pd.isna(prepared.loc[0, "order_weight_g"]))
        self.assertTrue(prepared.loc[0, "has_unmatched_product"])
        self.assertFalse(prepared.loc[0, "candidate_geo_inputs_complete"])
        self.assertTrue(pd.isna(prepared.loc[1, "item_count"]))
        self.assertTrue(pd.isna(prepared.loc[1, FREIGHT]))
        self.assertEqual(audit.loc[audit.stage.eq("items_to_products"), "unmatched_left_rows"].item(), 1)

    def test_schema_rejects_extra_fields_and_disallows_direct_model_input(self):
        frame = pd.DataFrame({name: pd.Series(dtype=role[0]) for name, role in ORDER_SCHEMA.items()})
        roles = record_column_roles("clean_orders.csv", frame, ORDER_SCHEMA)
        self.assertTrue(all(r["allowed_direct_model_input"] == "NO" for r in roles))
        self.assertEqual(ORDER_SCHEMA[CARRIER][5], FORBIDDEN)
        with self.assertRaisesRegex(ValueError, "schema"):
            record_column_roles("clean_orders.csv", frame.assign(delivery_time=0), ORDER_SCHEMA)


if __name__ == "__main__":
    unittest.main()

