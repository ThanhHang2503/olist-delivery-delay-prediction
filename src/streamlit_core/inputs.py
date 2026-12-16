"""Validate raw Set B inputs against the locked Feature Contract."""

import csv
import io
import math
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import pandas as pd
from pandas.api.types import is_scalar

from src.feature_engineering.features import (
    CANDIDATES, CONFIRMED, DISTANCE, EARTH_RADIUS_KM, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND,
)


class InputError(ValueError):
    """Feedback suitable for presenting in the local app."""


@dataclass(frozen=True)
class Field:
    label: str
    domain: str
    minimum: int
    maximum: float | int | None = None
    integer: bool = False
    strictly_positive: bool = False


FIELDS = {
    HOUR: Field("Giờ đặt hàng", "giờ, số nguyên 0–23", 0, 23, integer=True),
    WEEKEND: Field("Cờ cuối tuần", "0 = ngày thường, 1 = thứ Bảy hoặc Chủ nhật", 0, 1, integer=True),
    DISTANCE: Field("Khoảng cách người bán – khách", "km, từ 0 đến π × 6.371,0088", 0, math.pi * EARTH_RADIUS_KM),
    FREIGHT: Field("Tổng phí vận chuyển", "BRL, ≥ 0", 0),
    ITEM_COUNT: Field("Số dòng mặt hàng", "dòng, số nguyên ≥ 1 trong miền Int64", 1, 2**63 - 1, integer=True),
    WEIGHT: Field("Tổng trọng lượng", "g, > 0", 0, strictly_positive=True),
    VOLUME: Field("Tổng thể tích", "cm³, > 0", 0, strictly_positive=True),
}
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _schema(columns):
    if len(columns) != len(set(columns)):
        raise InputError("Tên cột bị trùng. CSV phải có đúng bảy cột đặc trưng.")
    missing = [name for name in CANDIDATES if name not in columns]
    extras = len(set(columns) - set(CANDIDATES))
    if missing or extras:
        parts = []
        if missing:
            parts.append(f"thiếu {', '.join(missing)}")
        if extras:
            parts.append(f"thừa {extras} cột ngoài Feature Contract")
        raise InputError(f"Schema không hợp lệ ({' · '.join(parts)}). Hãy đối chiếu CSV mẫu.")


def validate_feature_value(value, name, row=1):
    """Validate one value with the same rules used by batch and single-order inference."""
    field = FIELDS[name]
    location = f"Dòng dữ liệu {row}, cột {name}"
    if not is_scalar(value):
        raise InputError(f"{location} phải là một giá trị số.")
    if pd.isna(value) or isinstance(value, str) and not value.strip():
        if name in CONFIRMED:
            raise InputError(f"{location} là bắt buộc ({field.domain}).")
        return None
    string = str(value).strip()
    if not NUMBER.fullmatch(string):
        raise InputError(f"{location} phải là số hợp lệ ({field.domain}), dùng dấu chấm thập phân.")
    try:
        number = Decimal(string) if field.integer else float(string)
    except (InvalidOperation, OverflowError, ValueError):
        raise InputError(f"{location} nằm ngoài miền số hỗ trợ.") from None
    invalid = (
        number < field.minimum or (field.maximum is not None and number > field.maximum)
        or (field.strictly_positive and number == 0)
        or (number != number.to_integral_value() if field.integer else not math.isfinite(number))
    )
    if invalid:
        raise InputError(f"{location} sai kiểu hoặc ngoài miền ({field.domain}).")
    return int(number) if field.integer else number


def validate_orders(raw):
    """Normalize columns and data types while leaving authorized missing cells blank."""
    _schema(list(raw.columns))
    if raw.empty:
        raise InputError("Cần ít nhất một đơn hàng để dự báo.")
    normalized = {}
    for name in CANDIDATES:
        values = [validate_feature_value(value, name, row) for row, value in enumerate(raw[name], start=1)]
        dtype = "Int64" if FIELDS[name].integer else "float64"
        normalized[name] = pd.array(values, dtype=dtype)
    return pd.DataFrame(normalized)


def parse_csv(payload):
    """Read UTF-8 comma-separated inputs, preserving data order and blank cells."""
    try:
        content = payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InputError("Không đọc được CSV. Hãy lưu dưới dạng UTF-8 với dấu phẩy phân cột.") from None
    records = csv.reader(io.StringIO(content, newline=""), strict=True)
    try:
        header = next(records, None)
        _schema(header or [])
        rows = []
        for row in records:
            if not row:
                continue
            if len(row) != len(header):
                raise InputError(f"Dòng dữ liệu {len(rows) + 1} phải có đủ bảy ô, kể cả ô để trống.")
            rows.append(row)
    except csv.Error:
        raise InputError(f"CSV sai cú pháp gần dòng tệp {records.line_num}.") from None
    return pd.DataFrame(rows, columns=header)
