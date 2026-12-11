"""Temporal membership and strictly-before label eligibility without model access."""

import csv
from datetime import timedelta

import numpy as np
import pandas as pd

from src.feature_engineering.features import ACTUAL, CANDIDATES, METADATA, ORDER_ID, PURCHASE, TARGET

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"
PARTITIONS = ("train", "validation", "test")


def parse_timestamps(values):
    parsed = pd.to_datetime(values, format=TIMESTAMP_FORMAT, errors="raise")
    if parsed.isna().any() or isinstance(parsed.dtype, pd.DatetimeTZDtype):
        raise ValueError("Expected complete source timestamps without timezone conversion")
    return parsed


def ordered_keys(features):
    keys = pd.read_csv(features, usecols=[ORDER_ID, PURCHASE], dtype="string", keep_default_na=False)
    if keys.empty or keys[ORDER_ID].eq("").any() or keys[ORDER_ID].duplicated().any():
        raise ValueError("Expected unique, nonempty order IDs")
    keys[PURCHASE] = parse_timestamps(keys[PURCHASE])
    return keys.sort_values([PURCHASE, ORDER_ID], ignore_index=True)


def nominal_split(keys, percent):
    if tuple(percent) != (70, 15, 15):
        raise ValueError("DEC-006 requires 70/15/15")
    n = len(keys)
    cuts = [n * percent[0] // 100, n * sum(percent[:2]) // 100]
    if any(c <= 0 or c >= n for c in cuts):
        raise ValueError("Dataset cannot form three partitions")
    times = keys[PURCHASE]
    boundaries = [times.iloc[c] for c in cuts]
    if not times.is_monotonic_increasing or boundaries[0] >= boundaries[1]:
        raise ValueError("Temporal boundaries must advance strictly")
    left = [int(times.searchsorted(value, side="left")) for value in boundaries]
    if not 0 < left[0] < left[1] < n:
        raise ValueError("Timestamp groups leave an empty partition")
    result = keys.copy()
    result["partition"] = np.select([times.lt(boundaries[0]), times.lt(boundaries[1])], PARTITIONS[:2], default="test")
    audits = []
    for name, desired, actual, ts in zip(("train_to_validation", "validation_to_test"), cuts, left, boundaries, strict=True):
        audits.append({
            "boundary": name, "timestamp": ts, "counterfactual_row_cut": desired,
            "actual_row_cut": actual, "move_to_later_partition": desired - actual,
            "orders_at_boundary_timestamp": int(times.eq(ts).sum()),
            "tie_policy": "whole_boundary_timestamp_to_later_partition",
        })
    return result, pd.DataFrame(audits)


def read_development(features, nominal):
    """Skip Test IDs before parsing any target, delivery or feature values."""
    dev = nominal.loc[nominal.partition.ne("test")].copy()
    ids = set(dev[ORDER_ID])
    with features.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != (*METADATA, *CANDIDATES):
            raise ValueError("Unexpected approved Feature Dataset schema")
        values = [{column: row[column] for column in (ORDER_ID, ACTUAL, TARGET, *CANDIDATES)}
                  for row in reader if row[ORDER_ID] in ids]
    data = dev.merge(pd.DataFrame(values), on=ORDER_ID, how="left", validate="one_to_one", indicator=True)
    if not data.pop("_merge").eq("both").all() or not data[TARGET].isin(["0", "1"]).all():
        raise ValueError("Development membership or target is invalid")
    data[ACTUAL] = parse_timestamps(data[ACTUAL])
    data[TARGET] = data[TARGET].astype("int8")
    data[list(CANDIDATES)] = data[list(CANDIDATES)].replace("", np.nan).apply(pd.to_numeric, errors="raise")
    if data[ACTUAL].lt(data[PURCHASE]).any():
        raise ValueError("Approved development rows contain impossible chronology")
    return data


def available(data, boundary, delay_days=0):
    """Equality at decision time is unavailable. Delay is a sensitivity hypothesis."""
    if delay_days < 0:
        raise ValueError("Label delay must be nonnegative")
    return data[PURCHASE].lt(boundary) & (data[ACTUAL] + timedelta(days=delay_days)).lt(boundary)


def effective_development(dev, boundaries, delay_days=0):
    parts = []
    for name, boundary in zip(PARTITIONS[:2], boundaries, strict=True):
        rows = dev.loc[dev.partition.eq(name)].copy()
        rows["eligible"] = available(rows, boundary, delay_days)
        rows["decision_boundary"] = boundary
        parts.append(rows)
    return pd.concat(parts, ignore_index=True)


def expanding_folds(effective_train, folds, initial_percent, freeze, delay_days=0):
    """Use the effective outer Train pool; fold scoring labels mature by tuning freeze."""
    pool = effective_train.sort_values([PURCHASE, ORDER_ID], ignore_index=True)
    n = len(pool)
    first = n * initial_percent // 100
    if folds < 2 or first < 1 or first >= n:
        raise ValueError("Not enough training data for expanding folds")
    timestamp = pool[PURCHASE]
    cuts = [int(timestamp.searchsorted(timestamp.iloc[first + (n-first)*i//folds]))
            for i in range(folds)] + [n]
    if cuts[0] == 0 or any(a >= b for a, b in zip(cuts, cuts[1:])):
        raise ValueError("CV timestamp groups leave an empty fold")
    for fold, (start, end) in enumerate(zip(cuts, cuts[1:]), 1):
        training = pool.iloc[:start].copy()
        validation = pool.iloc[start:end].copy()
        fold_boundary = validation[PURCHASE].iloc[0]
        training["eligible"] = available(training, fold_boundary, delay_days)
        validation["eligible"] = available(validation, freeze, delay_days)
        yield fold, fold_boundary, training, validation

