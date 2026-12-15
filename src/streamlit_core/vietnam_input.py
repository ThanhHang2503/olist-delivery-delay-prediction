"""Adapt a Vietnam order to the locked Olist predictor without changing the model."""

import math
import re
from dataclasses import dataclass
from decimal import Decimal, DecimalException, localcontext
from types import MappingProxyType
from typing import Literal

import pandas as pd
from pandas.api.types import is_scalar
from scipy.special import expit

from src.feature_engineering.features import CANDIDATES, DISTANCE, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND
from .inputs import InputError, NUMBER, validate_feature_value
from .model import ArtifactError
from .ui_data import calendar_inputs
from .ui_explanation import DIRECTION_LABELS, fitted_medians
from .ui_locale import CSV_LABELS, PREDICTION_LABELS, decimal_input, parse_calendar
from .vietnam_reference import RouteReference, VietnamReferences

LABELS = {**CSV_LABELS, FREIGHT: "Phí vận chuyển (VND)"}
THRESHOLD = 0.07923154557075505
RISK_NOTICE = ("Điểm nguy cơ mô phỏng từ mô hình huấn luyện trên Olist Brazil. "
               "Chưa có nhãn thực tế để kiểm chứng xác suất hay độ chính xác tại Việt Nam.")
DOMAIN_LABELS = {
    "within_p01_p99": "Trong miền P01–P99",
    "outside_p01_p99": "Ngoài P01–P99, còn trong Min–Max",
    "outside_min_max": "Ngoài Min–Max",
    "missing": "Giá trị thiếu",
    "invalid": "Giá trị không hợp lệ",
}
VND_GROUPED = re.compile(r"[1-9][0-9]{0,2}(?:\.[0-9]{3})+(?:,[0-9]+)?")


def normalize_vnd_input(value):
    if isinstance(value, str):
        value = value.strip()
        if VND_GROUPED.fullmatch(value):
            return value.replace(".", "")
    return value


def _missing(value):
    return is_scalar(value) and (pd.isna(value) or isinstance(value, str) and not value.strip())


def _money(value):
    if not is_scalar(value) or not NUMBER.fullmatch(str(decimal_input(value)).strip()):
        raise InputError("Phí vận chuyển (VND) phải là số hữu hạn, lớn hơn hoặc bằng 0.")
    try:
        amount = Decimal(str(decimal_input(value)).strip())
    except DecimalException as exc:
        raise InputError("Phí vận chuyển (VND) nằm ngoài miền số hỗ trợ.") from exc
    if not amount.is_finite() or amount < 0:
        raise InputError("Phí vận chuyển (VND) phải là số hữu hạn, lớn hơn hoặc bằng 0.")
    return amount


@dataclass(frozen=True)
class VietnamOrder:
    purchase_date: str
    purchase_time: str
    distance_method: Literal["province", "manual"]
    origin_code: str | None = None
    destination_code: str | None = None
    distance_km: object = None
    freight_vnd: object = None
    item_count: object = None
    order_weight_g: object = None
    order_volume_cm3: object = None


@dataclass(frozen=True)
class FeatureCheck:
    feature: str
    label: str
    status: str
    message: str


@dataclass(frozen=True)
class PreparedOrder:
    checks: tuple[FeatureCheck, ...]
    provided_count: int
    model_values: MappingProxyType
    freight_vnd: Decimal | None
    vnd_per_brl: Decimal
    route: RouteReference | None

    @property
    def status(self):
        observed = {check.status for check in self.checks}
        if "invalid" in observed or self.provided_count < 5:
            return "invalid"
        return next(state for state in ("outside_min_max", "outside_p01_p99", "missing", "within_p01_p99")
                    if state in observed)

    @property
    def warnings(self):
        messages = [item.message for item in self.checks if item.status != "within_p01_p99"]
        missing = sum(check.status == "missing" for check in self.checks)
        if missing:
            summary = f"Đã cung cấp {self.provided_count}/7 đặc trưng hợp lệ."
            if missing > 2:
                summary += " Hãy bổ sung để còn thiếu tối đa 2."
            messages.append(summary)
        return tuple(messages)

    def model_inputs(self):
        if self.status == "invalid":
            raise InputError(" ".join(self.warnings))
        return dict(self.model_values)


def _distance(order, references):
    if order.distance_method == "manual":
        return order.distance_km, None
    if order.distance_method != "province":
        raise InputError("Hãy chọn phương thức nhập khoảng cách.")
    codes = order.origin_code, order.destination_code
    if any(not isinstance(code, str) or code not in references.provinces for code in codes):
        raise InputError("Hãy chọn tỉnh/thành gửi và nhận trong danh sách đã xác minh.")
    if codes[0] == codes[1]:
        if _missing(order.distance_km):
            raise InputError("Đơn nội tỉnh cần nhập khoảng cách địa lý thủ công (km).")
        return order.distance_km, None
    route = references.lookup_route(*codes)
    if route is None:
        raise ArtifactError("Ma trận thiếu cặp tỉnh đã xác minh.")
    return route.haversine_km, route


def prepare_vietnam_order(references: VietnamReferences, order: VietnamOrder, *, vnd_per_brl=None):
    """Return validated model values and per-feature checks, including invalid and missing states."""
    try:
        rate = references.vnd_per_brl if vnd_per_brl is None else _money(vnd_per_brl)
    except InputError as exc:
        raise InputError("Tỷ giá tham chiếu phải là số dương hữu hạn.") from exc
    if rate <= 0:
        raise InputError("Tỷ giá tham chiếu phải lớn hơn 0.")
    invalid = {}
    values = {}
    route = None
    amount = None
    for field, raw in ((WEEKEND, order.purchase_date), (HOUR, order.purchase_time)):
        try:
            if not isinstance(raw, str):
                raise InputError("Cần nhập ngày đặt hàng." if field == WEEKEND else "Cần nhập giờ đặt hàng.")
            day, clock = parse_calendar(raw.strip() if field == WEEKEND else "01/01/2000",
                                        raw.strip() if field == HOUR else "00:00")
            values[field] = calendar_inputs(day, clock, {})[field]
        except ValueError as exc:
            invalid[field] = str(exc) if isinstance(exc, InputError) else "Ngày đặt hàng ngoài miền xử lý."
    try:
        distance, route = _distance(order, references)
    except InputError as exc:
        invalid[DISTANCE] = str(exc)
    else:
        values[DISTANCE] = distance
    try:
        if not _missing(order.freight_vnd):
            amount = _money(order.freight_vnd)
            with localcontext() as context:
                context.prec = 40
                values[FREIGHT] = float(amount / rate)
        else:
            values[FREIGHT] = None
    except (InputError, DecimalException, OverflowError):
        invalid[FREIGHT] = "Phí vận chuyển (VND) phải là số hữu hạn, lớn hơn hoặc bằng 0, trong miền tính toán hỗ trợ."
    values.update({ITEM_COUNT: order.item_count, WEIGHT: order.order_weight_g, VOLUME: order.order_volume_cm3})
    normalized = {}
    checks = []
    for field in CANDIDATES:
        label = LABELS[field]
        if field in invalid:
            checks.append(FeatureCheck(field, label, "invalid", invalid[field]))
            continue
        try:
            value = validate_feature_value(decimal_input(values[field]), field)
        except InputError:
            checks.append(FeatureCheck(field, label, "invalid", f"{label} không hợp lệ hoặc ngoài miền số hỗ trợ."))
            continue
        normalized[field] = value
        bounds = references.feature_ranges[field]
        if value is None:
            status = "missing"
        elif not bounds.minimum <= value <= bounds.maximum:
            status = "outside_min_max"
        elif not bounds.p01 <= value <= bounds.p99:
            status = "outside_p01_p99"
        else:
            status = "within_p01_p99"
        checks.append(FeatureCheck(field, label, status, f"{label} — {DOMAIN_LABELS[status]}."))
    return PreparedOrder(tuple(checks), sum(normalized[f] is not None for f in normalized),
                         MappingProxyType(normalized), amount, rate, route)


@dataclass(frozen=True)
class VietnamContribution:
    feature: str
    label: str
    value: float | int | Decimal
    imputed: bool
    log_odds_contribution: float
    direction: str


@dataclass(frozen=True)
class VietnamPrediction:
    risk_score: float
    threshold: float
    flagged: bool
    classification: str
    intercept: float
    explanation: tuple[VietnamContribution, ...]
    checks: tuple[FeatureCheck, ...]
    domain_status: str
    warnings: tuple[str, ...]
    provided_count: int
    route: RouteReference | None
    notice: str = RISK_NOTICE

    @property
    def route_reference_status(self):
        return "available" if self.route is not None and self.route.status == "OK" else "no_matching_reference"


def predict_vietnam_order(predictor, prepared: PreparedOrder):
    """Score through the shared locked Predictor and return a Vietnamese-facing result."""
    inputs = prepared.model_inputs()
    if predictor.threshold != THRESHOLD:
        raise ArtifactError("Ngưỡng dự báo không khớp ngưỡng đã khóa của LR-B-before.")
    result = predictor.predict_one(inputs)
    row = result.scores.iloc[0]
    risk = float(row.risk_score)
    flagged = bool(row.flagged_at_official_threshold)
    details = sorted(result.explanation.itertuples(index=False),
                     key=lambda item: -abs(item.log_odds_contribution))
    if not math.isclose(expit(result.intercept + math.fsum(item.log_odds_contribution for item in details)),
                        risk, rel_tol=0, abs_tol=1e-14):
        raise ArtifactError("Đóng góp đặc trưng không tái tạo đúng điểm nguy cơ.")
    medians = fitted_medians(predictor.pipeline.named_steps["preprocess"])
    explanation = []
    for item in details:
        feature = item.feature
        original = medians[feature] if item.imputed else inputs[feature]
        if feature == FREIGHT:
            with localcontext() as context:
                context.prec = 40
                original = Decimal(str(original)) * prepared.vnd_per_brl if item.imputed else prepared.freight_vnd
        explanation.append(VietnamContribution(feature, LABELS[feature], original, bool(item.imputed),
                                                float(item.log_odds_contribution), DIRECTION_LABELS[item.direction]))
    return VietnamPrediction(risk, predictor.threshold, flagged, PREDICTION_LABELS[flagged], result.intercept,
                             tuple(explanation), prepared.checks, prepared.status, prepared.warnings,
                             prepared.provided_count, prepared.route)
