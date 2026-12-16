"""Vietnamese presentation and CSV adapters, independent of the model schema."""

import csv
import io
import re
import unicodedata
from datetime import datetime

import pandas as pd

from src.feature_engineering.features import CANDIDATES, CONFIRMED, HOUR, WEEKEND
from .inputs import InputError

CSV_LABELS = dict(zip(CANDIDATES, (
    "Giờ đặt hàng", "Đơn cuối tuần", "Khoảng cách (km)", "Phí vận chuyển (BRL)",
    "Số dòng mặt hàng", "Trọng lượng (g)", "Thể tích (cm³)",
), strict=True))
OUTPUT_LABELS = {
    **CSV_LABELS, "row_number": "Dòng", "risk_score": "Điểm rủi ro",
    "flagged_at_official_threshold": "Cờ cảnh báo", "official_threshold": "Ngưỡng chính thức",
    "prediction_outcome": "Kết quả dự báo",
}
PREDICTION_LABELS = {False: "Không giao trễ", True: "Có nguy cơ giao trễ"}
COMMA_NUMBER = re.compile(r"[+-]?(?:[0-9]+,[0-9]*|,[0-9]+)(?:[eE][+-]?[0-9]+)?")
SWAP_SEPARATORS = str.maketrans({",": ".", ".": ","})
WEEKDAYS = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")
PHYSICAL = tuple(field for field in CANDIDATES if field not in CONFIRMED)
DATE_COLUMN = "purchase_date"
DATE_LABEL = "Ngày đặt hàng"
INPUT_LABELS = {**CSV_LABELS, DATE_COLUMN: DATE_LABEL}


def _header_key(label):
    return " ".join(unicodedata.normalize("NFKC", label).casefold().split())


INPUT_NAMES = {_header_key(label): field for field, label in INPUT_LABELS.items()}
INPUT_NAMES.update({_header_key(field): field for field in INPUT_LABELS})


def number(value, places=0, *, signed=False):
    if pd.isna(value):
        return "—"
    prefix = "+" if signed else ""
    return format(value, f"{prefix},.{places}f").translate(SWAP_SEPARATORS)


def percent(value, places=2):
    return f"{number(value * 100, places)}%"


def decimal_input(value):
    if isinstance(value, str) and COMMA_NUMBER.fullmatch(value.strip()):
        return value.strip().replace(",", ".")
    return value


def parse_calendar(day, clock):
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", day):
        raise InputError("Ngày đặt hàng phải theo định dạng DD/MM/YYYY.")
    if not re.fullmatch(r"\d{2}:\d{2}", clock):
        raise InputError("Giờ đặt phải theo định dạng HH:MM (24 giờ).")
    try:
        parsed_day = datetime.strptime(day, "%d/%m/%Y").date()
    except ValueError as exc:
        raise InputError("Ngày đặt hàng không hợp lệ.") from exc
    try:
        parsed_time = datetime.strptime(clock, "%H:%M").time()
    except ValueError as exc:
        raise InputError("Giờ đặt không hợp lệ. Hãy nhập giờ từ 00:00 đến 23:59.") from exc
    return parsed_day, parsed_time


def check_missing_physical(values, *, row=None):
    missing = [CSV_LABELS[field] for field in PHYSICAL if not values[field].strip()]
    if len(missing) > 2:
        location = f"Dòng dữ liệu {row} thiếu" if row is not None else "Thiếu"
        supplied = len(CANDIDATES) - len(missing)
        raise InputError(f"{location} {len(missing)} đặc trưng: {', '.join(missing)}. "
                         f"Đã cung cấp {supplied}/7. Hãy bổ sung để còn thiếu tối đa 2 đặc trưng.")


def user_error(error):
    replacements = {
        **CSV_LABELS, "Feature Contract": "quy cách đặc trưng", "Schema": "Cấu trúc cột", "schema": "cấu trúc cột",
        "artifact": "tệp đã khóa", "preprocessing": "xử lý đầu vào", "Selection Manifest": "hồ sơ chọn mô hình",
        "dùng dấu chấm thập phân": "dùng dấu chấm hoặc dấu phẩy thập phân",
    }
    return re.sub("|".join(re.escape(key) for key in replacements),
                  lambda match: replacements[match.group()], str(error))


def _csv_header(reader):
    return next((row for row in reader if any(cell.strip() for cell in row)), [])


def _csv_header_score(source, delimiter, names=INPUT_NAMES):
    try:
        header = _csv_header(csv.reader(io.StringIO(source, newline=""), delimiter=delimiter,
                                        strict=True, skipinitialspace=True))
    except csv.Error:
        return (-1, -1)
    recognized = [names[key] for name in header if (key := _header_key(name)) in names]
    return len(set(recognized)), len(recognized)


def normalize_csv(payload, *, require_order_time=False):
    """Detect locale and dialect, then emit the seven locked input columns in order."""
    try:
        source = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InputError("Không đọc được CSV. Hãy lưu tệp dưới dạng UTF-8.") from exc
    delimiter = max((",", ";", "\t", "|"), key=lambda value: _csv_header_score(source, value))
    reader = csv.reader(io.StringIO(source, newline=""), delimiter=delimiter, strict=True, skipinitialspace=True)
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    try:
        header = _csv_header(reader)
        positions = {}
        extras = []
        for index, label in enumerate(header):
            field = INPUT_NAMES.get(_header_key(label))
            if field is None:
                extras.append((index, label.strip() or f"cột {index + 1} không có tên"))
                continue
            if field in positions:
                raise InputError(f"Tên cột bị trùng sau khi chuẩn hóa: {INPUT_LABELS[field]}.")
            positions[field] = index
        dated = require_order_time or DATE_COLUMN in positions
        required = (DATE_COLUMN, HOUR) if dated else CANDIDATES
        missing = [INPUT_LABELS[field] for field in required if field not in positions]
        if missing:
            raise InputError(f"Thiếu cột bắt buộc: {', '.join(missing)}. Hãy đối chiếu CSV mẫu.")
        writer.writerow(CANDIDATES)
        required_length = max(positions.values()) + 1
        records = (row for row in reader if row and (len(row) != 1 or row[0].strip()))
        for line, row in enumerate(records, start=1):
            if (not dated and len(row) < required_length) or any(cell.strip() for cell in row[len(header):]):
                raise InputError(f"Dòng dữ liệu {line} có sai số ô so với tiêu đề. Nếu dùng dấu phẩy thập phân trong "
                                 "tệp phân cột bằng dấu phẩy, hãy đặt số trong dấu ngoặc kép.")
            for index, label in extras:
                if index < len(row) and row[index].strip():
                    raise InputError(f"Dòng dữ liệu {line} có giá trị trong cột ngoài mẫu ({label}). "
                                     "Chỉ có thể bỏ qua cột phụ hoàn toàn trống.")
            if dated:
                values = {field: row[index].strip() if index < len(row) else "" for field, index in positions.items()}
                missing_time = [INPUT_LABELS[field] for field in (DATE_COLUMN, HOUR) if not values[field]]
                if missing_time:
                    raise InputError(f"Dòng dữ liệu {line} thiếu thông tin bắt buộc: {', '.join(missing_time)}.")
                clock = values[HOUR]
                if re.fullmatch(r"[0-9]{1,2}", clock):
                    clock = f"{int(clock):02d}:00"
                try:
                    day, hour = parse_calendar(values[DATE_COLUMN], clock)
                except InputError as exc:
                    raise InputError(f"Dòng dữ liệu {line}: {exc}") from exc
                weekend = str(int(day.weekday() >= 5))
                if values.get(WEEKEND) and values[WEEKEND] != weekend:
                    raise InputError(f"Dòng dữ liệu {line}: Đơn cuối tuần không khớp Ngày đặt hàng.")
                physical = {field: decimal_input(values.get(field, "")) for field in PHYSICAL}
                check_missing_physical(physical, row=line)
                normalized = {HOUR: str(hour.hour), WEEKEND: weekend, **physical}
                writer.writerow([normalized[field] for field in CANDIDATES])
            else:
                writer.writerow([decimal_input(row[positions[field]]) for field in CANDIDATES])
    except csv.Error as exc:
        raise InputError(f"CSV sai cú pháp gần dòng {reader.line_num}.") from exc
    return output.getvalue().encode("utf-8")


def excel_csv(frame, labels):
    return frame.rename(columns=labels).to_csv(index=False, sep=";", decimal=",", lineterminator="\r\n").encode("utf-8-sig")


def prediction_presentation(frame):
    localized = frame.copy()
    flags = localized["flagged_at_official_threshold"]
    localized.insert(1, "prediction_outcome", flags.map(PREDICTION_LABELS))
    localized["flagged_at_official_threshold"] = flags.map({True: "Có", False: "Không"})
    return localized


def prediction_export(frame):
    return excel_csv(prediction_presentation(frame), OUTPUT_LABELS)


def group_label(value):
    def bound(text):
        value = float(text)
        return number(value, 0 if value.is_integer() else 2)

    label = str(value)
    if label.startswith("≤"):
        return f"Đến {bound(label[1:])}"
    if label.startswith("(") and "," in label:
        low, high = label[1:-1].split(",", 1)
        if high.strip() == "inf":
            return f"Trên {bound(low)}"
        return f"Trên {bound(low)} đến {bound(high)}"
    return label
