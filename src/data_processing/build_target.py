"""Candidate cohort and retrospective delivery labels. No feature construction."""

import pandas as pd

from src.eda.data import TIMESTAMPS

PURCHASE = "order_purchase_timestamp"
ACTUAL = "order_delivered_customer_date"
ESTIMATE = "order_estimated_delivery_date"
APPROVAL = "order_approved_at"
CARRIER = "order_delivered_carrier_date"
RULES = ("timestamp", "calendar_date")
FATAL_CHRONOLOGY = ("actual_before_purchase", "estimate_day_before_purchase")
INTERMEDIATE = (
    "approval_before_purchase", "carrier_before_purchase", "carrier_before_approval",
    "actual_before_approval", "actual_before_carrier",
)


def inspect_times(orders):
    orders = orders.copy()
    missing = orders[list(TIMESTAMPS)].isna()
    for column in TIMESTAMPS:
        orders[column] = pd.to_datetime(orders[column], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    malformed = orders[list(TIMESTAMPS)].isna() & ~missing
    purchase, actual, estimate = (orders[c] for c in (PURCHASE, ACTUAL, ESTIMATE))
    approval, carrier = (orders[c] for c in (APPROVAL, CARRIER))
    checks = {
        "actual_before_purchase": (actual, purchase),
        "estimate_day_before_purchase": (estimate.dt.normalize(), purchase.dt.normalize()),
        "approval_before_purchase": (approval, purchase),
        "carrier_before_purchase": (carrier, purchase),
        "carrier_before_approval": (carrier, approval),
        "actual_before_approval": (actual, approval),
        "actual_before_carrier": (actual, carrier),
    }
    comparisons = pd.DataFrame({name: earlier.lt(later) for name, (earlier, later) in checks.items()})
    comparable = pd.DataFrame({name: earlier.notna() & later.notna() for name, (earlier, later) in checks.items()})
    return orders, missing, malformed, comparisons, comparable


def cohort_and_labels(orders, comparisons, rule):
    if rule not in RULES:
        raise ValueError(f"Target rule must be one of {RULES}")
    actual, estimate = orders[ACTUAL], orders[ESTIMATE]
    delivered = orders["order_status"].eq("delivered").fillna(False)
    complete = actual.notna() & estimate.notna()
    purchase_valid = orders[PURCHASE].notna()
    severe = comparisons[list(FATAL_CHRONOLOGY)].any(axis=1)
    stages = {
        "all_orders": pd.Series(True, index=orders.index),
        "valid_order_key_and_purchase": purchase_valid,
        "delivered": purchase_valid & delivered,
        "two_valid_delivery_timestamps": purchase_valid & delivered & complete,
        "valid_label_chronology": purchase_valid & delivered & complete & ~severe,
    }
    flags = pd.DataFrame({
        "a_timestamp": actual.gt(estimate),
        "b_calendar": actual.dt.normalize().gt(estimate.dt.normalize()),
    })
    eda_eligible = delivered & complete
    eligible = stages["valid_label_chronology"]
    orders = orders.copy()
    orders["is_delayed"] = flags[{"timestamp": "a_timestamp", "calendar_date": "b_calendar"}[rule]].where(
        eligible
    ).astype("Int8")
    orders["intermediate_chronology_flag"] = comparisons[list(INTERMEDIATE)].any(axis=1)
    return orders, stages, flags, eda_eligible

