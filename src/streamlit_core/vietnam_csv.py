"""Read and score Vietnam CSV orders using the same adapter as the single form."""

import csv
import io
import re
from dataclasses import dataclass

import pandas as pd

from src.feature_engineering.features import DISTANCE
from .inputs import InputError
from .model import ArtifactError
from .ui_locale import _csv_header, _csv_header_score, _header_key, excel_csv
from .vietnam_input import DOMAIN_LABELS, THRESHOLD, PreparedOrder, VietnamOrder, normalize_vnd_input, prepare_vietnam_order

INPUT_LABELS = {
    "purchase_date": "Ngày đặt hàng", "purchase_time": "Giờ đặt hàng",
    "origin_code": "Tỉnh thành gửi", "destination_code": "Tỉnh thành nhận",
    "distance_km": "Khoảng cách địa lý (km)", "freight_vnd": "Phí vận chuyển (VND)",
    "item_count": "Số dòng mặt hàng", "order_weight_g": "Tổng trọng lượng (g)",
    "order_volume_cm3": "Tổng thể tích (cm³)",
}
HEADER_NAMES = {_header_key(label): key for key, label in INPUT_LABELS.items()}
HEADER_NAMES.update({key: key for key in INPUT_LABELS})
OUTCOMES = {True: "Có nguy cơ giao trễ", False: "Không được gắn cờ nguy cơ giao trễ"}
LINE = "Dòng dữ liệu"
SCORE = "Điểm nguy cơ mô phỏng (%)"
OUTCOME = "Kết quả dự báo"


@dataclass(frozen=True)
class VietnamBatch:
    table: pd.DataFrame
    orders: tuple[PreparedOrder, ...]


def sample_csv(demos, *, vietnamese=True):
    rows = [{key: getattr(order, key) for key in INPUT_LABELS} for order in demos]
    return excel_csv(pd.DataFrame(rows, columns=list(INPUT_LABELS)), INPUT_LABELS if vietnamese else {})


def _province_code(value, provinces, names):
    if not value:
        return None
    as_code = value.zfill(2)
    if as_code in provinces:
        return as_code
    return names.get(_header_key(value), value)


def _orders(payload, references):
    try:
        source = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InputError("Không đọc được CSV. Hãy lưu tệp dưới dạng UTF-8.") from exc
    delimiter = max((",", ";", "\t", "|"), key=lambda value: _csv_header_score(source, value, HEADER_NAMES))
    reader = csv.reader(io.StringIO(source, newline=""), delimiter=delimiter, strict=True, skipinitialspace=True)
    names = {_header_key(province.name): code for code, province in references.provinces.items()}
    try:
        header = _csv_header(reader)
        positions = {}
        extras = []
        for index, label in enumerate(header):
            field = HEADER_NAMES.get(_header_key(label))
            if field is None:
                extras.append(index)
            elif field in positions:
                raise InputError(f"Tên cột bị trùng: {INPUT_LABELS[field]}.")
            else:
                positions[field] = index
        missing = [INPUT_LABELS[key] for key in ("purchase_date", "purchase_time") if key not in positions]
        if missing:
            raise InputError(f"Thiếu cột bắt buộc: {', '.join(missing)}. Hãy đối chiếu CSV mẫu.")
        records = (row for row in reader if any(cell.strip() for cell in row))
        for line, row in enumerate(records, 1):
            if any(cell.strip() for cell in row[len(header):]):
                raise InputError(f"Dòng dữ liệu {line} có nhiều ô hơn tiêu đề. Hãy kiểm tra dấu phân cách.")
            for index in extras:
                if index < len(row) and row[index].strip():
                    raise InputError(f"Dòng dữ liệu {line} có giá trị trong cột ngoài mẫu ({header[index] or index + 1}).")
            values = {key: row[index].strip() for key, index in positions.items() if index < len(row)}
            clock = values.get("purchase_time", "")
            if re.fullmatch(r"[0-9]{1,2}:[0-9]{2}(?::00)?", clock):
                values["purchase_time"] = clock[:clock.rfind(":")] if clock.count(":") == 2 else clock
                values["purchase_time"] = values["purchase_time"].zfill(5)
            for key in ("origin_code", "destination_code"):
                values[key] = _province_code(values.get(key, ""), references.provinces, names)
            method = "province" if values["origin_code"] or values["destination_code"] else "manual"
            values.setdefault("purchase_date", "")
            values.setdefault("purchase_time", "")
            values["freight_vnd"] = normalize_vnd_input(values.get("freight_vnd"))
            yield line, VietnamOrder(distance_method=method, **values)
    except csv.Error as exc:
        raise InputError(f"CSV sai cú pháp gần dòng {reader.line_num}.") from exc


def predict_vietnam_csv(predictor, references, payload):
    if predictor.threshold != THRESHOLD:
        raise ArtifactError("Ngưỡng dự báo không khớp ngưỡng đã khóa của LR-B-before.")
    orders = []
    frames = []
    records = []
    for line, order in _orders(payload, references):
        prepared = prepare_vietnam_order(references, order)
        try:
            inputs = prepared.model_inputs()
        except InputError as exc:
            raise InputError(f"Dòng dữ liệu {line}: {exc}") from exc
        orders.append(prepared)
        frames.append(inputs)
        records.append({
            LINE: line, "Ngày đặt hàng": order.purchase_date, "Giờ đặt hàng": order.purchase_time,
            "Tỉnh thành gửi": references.provinces[order.origin_code].name if order.origin_code else "",
            "Tỉnh thành nhận": references.provinces[order.destination_code].name if order.destination_code else "",
            "Khoảng cách địa lý (km)": inputs[DISTANCE],
            "Phí vận chuyển (VND)": "" if prepared.freight_vnd is None else format(prepared.freight_vnd, "f").replace(".", ","),
            "Số dòng mặt hàng": inputs["item_count"], "Tổng trọng lượng (g)": inputs["order_weight_g"],
            "Tổng thể tích (cm³)": inputs["order_volume_cm3"],
            "Số đặc trưng đã cung cấp": prepared.provided_count, "Miền dữ liệu": DOMAIN_LABELS[prepared.status],
            "Lưu ý": " ".join(prepared.warnings),
        })
    if not orders:
        raise InputError("CSV chưa có dòng đơn hàng nào.")
    scores = predictor.predict_rows(frames).scores
    table = pd.DataFrame.from_records(records)
    table["Số dòng mặt hàng"] = scores["item_count"]
    table.insert(1, SCORE, scores["risk_score"] * 100)
    table.insert(2, OUTCOME, scores["flagged_at_official_threshold"].map(OUTCOMES))
    return VietnamBatch(table, tuple(orders))
