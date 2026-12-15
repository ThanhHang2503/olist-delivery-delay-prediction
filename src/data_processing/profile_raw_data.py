"""Profile the original Olist CSV files without joining, cleaning or exporting row-level data."""

import argparse
import csv
import hashlib
import math
import operator
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce"
ORDER, ITEM, PRODUCT, SELLER, CUSTOMER, GEO = (
    "orders", "order_items", "products", "sellers", "customers", "geolocation"
)
TABLES = {
    ORDER: ("olist_orders_dataset.csv", "Đơn hàng", "order_id", "Nguồn mốc và trạng thái đơn", "RQ-01–RQ-07"),
    ITEM: ("olist_order_items_dataset.csv", "Dòng mặt hàng của đơn", "order_id + order_item_id", "Nguồn dòng hàng, phí, người bán và sản phẩm", "RQ-03–RQ-07"),
    PRODUCT: ("olist_products_dataset.csv", "Sản phẩm", "product_id", "Danh mục và thuộc tính sản phẩm", "RQ-03–RQ-07"),
    SELLER: ("olist_sellers_dataset.csv", "Người bán", "seller_id", "Liên kết người bán với vị trí", "RQ-03–RQ-07"),
    CUSTOMER: ("olist_customers_dataset.csv", "Mã khách hàng gắn với đơn", "customer_id", "Vùng và vị trí giao theo mã bưu chính", "RQ-01, RQ-03–RQ-07"),
    GEO: ("olist_geolocation_dataset.csv", "Bản ghi tọa độ theo mã bưu chính", "ZIP prefix (không duy nhất)", "Nguồn tọa độ đại diện dự kiến", "RQ-03–RQ-07"),
    "order_payments": ("olist_order_payments_dataset.csv", "Lần thanh toán trong đơn", "order_id + payment_sequential (dự kiến)", "Kiểm kê; ngoài sáu bảng đăng ký, mốc thanh toán cần xác minh", "Không dùng"),
    "order_reviews": ("olist_order_reviews_dataset.csv", "Bản ghi đánh giá", "review_id và order_id (tham chiếu)", "Kiểm kê; phát sinh sau thời điểm dự báo", "Không dùng"),
    "category_translation": ("product_category_name_translation.csv", "Ánh xạ tên ngành hàng", "product_category_name (dự kiến)", "Kiểm kê; bản dịch nhãn, không cần cho bảy biến dự kiến", "Không dùng"),
}

ID = "Identifier"
CANDIDATE = "Candidate Feature"
TARGET = "Target Source"
POST = "Post-cutoff Information"
ANALYSIS = "Analysis-only"
PENDING = "Pending Verification"
UNUSED = "Unused"

# Business type, meaning, unit, key role, study role, feature use, cutoff availability, risk/notes.
FIELDS = {
    ORDER: {
        "order_id": ("ID", "Định danh đơn hàng", "", "PK", ID, "Khóa", "CONFIRMED", "Chỉ dùng định danh"),
        "customer_id": ("ID", "Định danh khách hàng gắn với đơn", "", "FK customers", ID, "Khóa", "CONFIRMED", "Khóa liên kết, không dùng trực tiếp trong mô hình"),
        "order_status": ("category", "Trạng thái trong snapshot", "", "", POST, "Không", "UNAVAILABLE", "Trạng thái cuối có thể phản ánh kết quả giao"),
        "order_purchase_timestamp": ("timestamp", "Thời điểm tạo đơn và cutoff", "", "", CANDIDATE, "Dẫn xuất", "CONFIRMED", "Giờ/ngày dẫn xuất; múi giờ chưa xác minh"),
        "order_approved_at": ("timestamp", "Thời điểm duyệt đơn", "", "", POST, "Không", "UNAVAILABLE", "Không thay thế cutoff đã LOCKED"),
        "order_delivered_carrier_date": ("timestamp", "Bàn giao cho đơn vị vận chuyển", "", "", POST, "Không", "UNAVAILABLE", "Mốc sau cutoff; chỉ kiểm tra kỹ thuật"),
        "order_delivered_customer_date": ("timestamp", "Giao thực tế cho khách hàng", "", "", TARGET, "Không", "UNAVAILABLE", "Nguồn target, không dùng làm feature"),
        "order_estimated_delivery_date": ("timestamp", "Cam kết giao dự kiến trong snapshot", "", "", TARGET, "Không trong danh sách đề xuất", "UNKNOWN", "Nguồn target; lịch sử điều chỉnh cam kết không quan sát được"),
    },
    ITEM: {
        "order_id": ("ID", "Định danh đơn của dòng hàng", "", "PK ghép; FK orders", ID, "Khóa", "CONFIRMED", "Không dùng trực tiếp trong mô hình"),
        "order_item_id": ("integer", "Chỉ số dòng hàng trong đơn", "chỉ số", "PK ghép", CANDIDATE, "Tổng hợp", "ASSUMED", "Snapshot không chứng minh danh sách dòng hàng tại cutoff"),
        "product_id": ("ID", "Định danh sản phẩm", "", "FK products", ID, "Khóa", "ASSUMED", "Chưa xác thực phiên bản dòng hàng tại cutoff"),
        "seller_id": ("ID", "Định danh người bán của dòng hàng", "", "FK sellers", PENDING, "Khóa", "UNKNOWN", "Thời điểm phân công hay đổi người bán không tồn tại trong snapshot"),
        "shipping_limit_date": ("timestamp", "Hạn người bán gửi hàng", "", "", PENDING, "Không trong danh sách đề xuất", "UNKNOWN", "Có thể được lập hoặc chỉnh sau cutoff; không phải mốc bàn giao thực tế"),
        "price": ("decimal", "Giá dòng hàng", "tiền nguồn", "", ANALYSIS, "Không trong danh sách đề xuất", "UNKNOWN", "Tài liệu nguồn không kèm lịch sử giá tại cutoff"),
        "freight_value": ("decimal", "Phí vận chuyển của dòng hàng", "tiền nguồn", "", PENDING, "Tổng hợp nếu được xác minh", "UNKNOWN", "Chưa chứng minh là giá báo tại cutoff, có thể có điều chỉnh sau"),
    },
    PRODUCT: {
        "product_id": ("ID", "Định danh sản phẩm", "", "PK", ID, "Khóa", "ASSUMED", "Chỉ dùng liên kết; bản danh mục tại cutoff chưa xác minh"),
        "product_category_name": ("category", "Tên danh mục tiếng Bồ Đào Nha", "", "", ANALYSIS, "Không trong danh sách đề xuất", "ASSUMED", "Danh mục snapshot có thể cập nhật"),
        "product_name_lenght": ("integer", "Độ dài tên sản phẩm; chính tả cột theo nguồn", "ký tự", "", UNUSED, "Không", "UNKNOWN", "Ngoài các biến dự kiến"),
        "product_description_lenght": ("integer", "Độ dài mô tả; chính tả cột theo nguồn", "ký tự", "", UNUSED, "Không", "UNKNOWN", "Ngoài các biến dự kiến"),
        "product_photos_qty": ("integer", "Số ảnh của sản phẩm", "ảnh", "", UNUSED, "Không", "UNKNOWN", "Ngoài các biến dự kiến"),
        "product_weight_g": ("integer", "Khối lượng danh mục sản phẩm", "g", "", CANDIDATE, "Tổng hợp", "ASSUMED", "Cần đối chiếu phiên bản danh mục tại cutoff"),
        "product_length_cm": ("integer", "Chiều dài sản phẩm", "cm", "", CANDIDATE, "Dẫn xuất", "ASSUMED", "Kích thước danh mục, không phải kiện thực tế"),
        "product_height_cm": ("integer", "Chiều cao sản phẩm", "cm", "", CANDIDATE, "Dẫn xuất", "ASSUMED", "Cần xác minh dữ liệu ghi nhận trước cutoff"),
        "product_width_cm": ("integer", "Chiều rộng sản phẩm", "cm", "", CANDIDATE, "Dẫn xuất", "ASSUMED", "Cần xác minh dữ liệu ghi nhận trước cutoff"),
    },
    SELLER: {
        "seller_id": ("ID", "Định danh người bán", "", "PK", ID, "Khóa", "UNKNOWN", "Thời điểm phân công người bán của dòng hàng chưa rõ"),
        "seller_zip_code_prefix": ("ZIP", "Tiền tố mã bưu chính người bán", "mã", "Tra cứu geo", CANDIDATE, "Dẫn xuất", "UNKNOWN", "Địa điểm gửi ở cutoff chưa được xác minh"),
        "seller_city": ("category", "Thành phố người bán", "", "", ANALYSIS, "Không trong danh sách đề xuất", "UNKNOWN", "Có thể phản ánh snapshot địa chỉ"),
        "seller_state": ("category", "Mã bang người bán", "", "", ANALYSIS, "Không trong danh sách đề xuất", "UNKNOWN", "Có thể phản ánh snapshot địa chỉ"),
    },
    CUSTOMER: {
        "customer_id": ("ID", "Khóa khách hàng gắn với đơn", "", "PK", ID, "Khóa", "CONFIRMED", "Định danh của đơn theo mô tả nguồn, không dùng trực tiếp"),
        "customer_unique_id": ("ID", "Định danh nhận biết khách mua lặp", "", "Định danh lặp", ID, "Không", "UNKNOWN", "Không phải PK; tránh đưa ID vào mô hình hoặc công bố mẫu"),
        "customer_zip_code_prefix": ("ZIP", "Tiền tố mã bưu chính địa chỉ giao", "mã", "Tra cứu geo", CANDIDATE, "Dẫn xuất", "ASSUMED", "Có thể không phản ánh lịch sử thay đổi địa chỉ"),
        "customer_city": ("category", "Thành phố địa chỉ giao", "", "", ANALYSIS, "Không trong danh sách đề xuất", "ASSUMED", "Snapshot không chứng minh thời điểm xác nhận địa chỉ"),
        "customer_state": ("category", "Mã bang địa chỉ giao", "", "", ANALYSIS, "Không trong danh sách đề xuất", "ASSUMED", "Dùng mô tả phạm vi; không công bố theo cấp cá nhân"),
    },
    GEO: {
        "geolocation_zip_code_prefix": ("ZIP", "Tiền tố mã bưu chính của tọa độ", "mã", "Tra cứu lặp", CANDIDATE, "Tra cứu", "ASSUMED", "Nhiều dòng trên một tiền tố, tránh ghép trực tiếp"),
        "geolocation_lat": ("decimal", "Vĩ độ", "độ", "", CANDIDATE, "Dẫn xuất", "ASSUMED", "Dữ liệu tham chiếu, không có mốc hiệu lực lịch sử"),
        "geolocation_lng": ("decimal", "Kinh độ", "độ", "", CANDIDATE, "Dẫn xuất", "ASSUMED", "Không phải vị trí hoặc tuyến đường thực tế"),
        "geolocation_city": ("category", "Tên thành phố theo bảng tham chiếu", "", "", ANALYSIS, "Không trong danh sách đề xuất", "ASSUMED", "Khác biệt cách viết giữa nguồn"),
        "geolocation_state": ("category", "Mã bang theo bảng tham chiếu", "", "", ANALYSIS, "Không trong danh sách đề xuất", "ASSUMED", "Cần đối chiếu đồng nhất danh mục khi dùng"),
    },
}

DATE_COLUMNS = (
    "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
    "order_delivered_customer_date", "order_estimated_delivery_date",
)
DIMENSIONS = ("product_length_cm", "product_height_cm", "product_width_cm")
# Deliberately rounded outwards, including the eastern island bounds (IBGE 2024, table 1.1.1.1).
BRAZIL_LAT_RANGE = (-34, 6)
BRAZIL_LON_RANGE = (-74, -28)
KEYS = (
    (ORDER, ("order_id",), "Primary"),
    (ORDER, ("customer_id",), "Foreign"),
    (ITEM, ("order_id", "order_item_id"), "Composite primary"),
    (ITEM, ("order_item_id",), "Within order"),
    (ITEM, ("order_id",), "Foreign"),
    (ITEM, ("product_id",), "Foreign"),
    (ITEM, ("seller_id",), "Foreign"),
    (PRODUCT, ("product_id",), "Primary"),
    (SELLER, ("seller_id",), "Primary"),
    (CUSTOMER, ("customer_id",), "Primary"),
    (CUSTOMER, ("customer_unique_id",), "Repeat-customer identifier"),
    (CUSTOMER, ("customer_zip_code_prefix",), "ZIP lookup"),
    (SELLER, ("seller_zip_code_prefix",), "ZIP lookup"),
    (GEO, ("geolocation_zip_code_prefix",), "Non-unique ZIP lookup"),
)


@dataclass
class Table:
    name: str
    columns: tuple
    rows: list

    def values(self, column):
        return map(operator.itemgetter(self.columns.index(column)), self.rows)

    def dictionaries(self):
        for row in self.rows:
            yield dict(zip(self.columns, row))


def missing(value):
    return not value.strip()


def fraction(count, total):
    return round(100 * count / total, 6) if total else ""


def number(value):
    try:
        parsed = float(value)
        return parsed if math.isfinite(parsed) else None
    except ValueError:
        return None


def timestamp(value):
    if len(value) != 19 or value[10] != " ":
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_table(table, path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        columns = tuple(next(reader, ()))
        if not columns or len(set(columns)) != len(columns):
            raise ValueError(f"{path.name}: empty or duplicated header")
        if table in FIELDS and set(columns) != set(FIELDS[table]):
            raise ValueError(f"{path.name}: headers do not match the approved six-table schema")
        rows = []
        for row in reader:
            if len(row) != len(columns):
                raise ValueError(f"{path.name}: inconsistent row width at line {reader.line_num}")
            rows.append(tuple(row))
    return Table(table, columns, rows)


def metric(scope, check, count, total, classification, note=""):
    return {
        "scope": scope, "check": check, "count": count, "denominator": total,
        "rate_pct": fraction(count, total), "classification": classification, "note": note,
    }


def profile_columns(table, quality):
    rows = len(table.rows)
    result = []
    for field, details in FIELDS[table.name].items():
        kind, meaning, unit, key, role, use, availability, note = details
        values = Counter(value for value in table.values(field) if not missing(value))
        present = values.total()
        parsed = {}
        if kind in {"integer", "decimal"}:
            parsed = {value: number(value) for value in values}
            if kind == "integer":
                parsed = {
                    value: num if num is not None and num.is_integer() else None
                    for value, num in parsed.items()
                }
        elif kind == "timestamp":
            parsed = {value: timestamp(value) for value in values}
        elif kind == "ZIP":
            parsed = {value: value if re.fullmatch(r"[0-9]{1,5}", value) else None for value in values}
        measured = kind in {"integer", "decimal", "timestamp", "ZIP"}
        invalid = sum(values[value] for value, parsed_value in parsed.items() if parsed_value is None)
        valid = present - invalid
        summary = [parsed_value for parsed_value in parsed.values() if parsed_value is not None]
        # Text examples are limited to low-risk vocabulary or coarse state codes.
        safe_samples = ""
        if field.endswith("_state") or field == "order_status":
            safe_samples = "; ".join(sorted(value for value in values if re.fullmatch(r"[A-Za-z_]{2,24}", value))[:3])
        if kind == "ZIP":
            raw_type = "str / ZIP text"
            data_format = "1–5 chữ số; giữ nguyên chiều rộng nguồn"
            lo = hi = ""
        elif measured:
            raw_type = "str / " + kind
            data_format = "YYYY-MM-DD HH:MM:SS; múi giờ chưa khai báo" if kind == "timestamp" else ""
            lo = min(summary) if summary else ""
            hi = max(summary) if summary else ""
            if kind == "integer" and summary:
                lo, hi = int(lo), int(hi)
        else:
            raw_type = "str / text"
            data_format = ""
            lo = hi = ""

        result.append({
            "table": table.name, "column": field, "csv_type": "str",
            "observed_representation": raw_type, "business_type": kind, "meaning": meaning,
            "unit": unit, "key_role": key, "non_missing": present, "valid": valid,
            "invalid_non_missing": invalid, "missing": rows - present, "missing_pct": fraction(rows - present, rows),
            "distinct_non_missing_raw": len(values), "min": lo, "max": hi, "format": data_format,
            "safe_examples": safe_samples, "research_role": role, "feature_use": use,
            "cutoff_availability": availability, "leakage_or_note": note,
        })
        if measured:
            quality.append(metric(table.name, f"{field}:invalid_non_missing", invalid, present,
                                  "schema_domain", "Mẫu số là giá trị có mặt"))
        if kind in {"integer", "decimal"} and not field.startswith("geolocation_"):
            for suffix, predicate in (("negative", lambda value: value < 0), ("zero", lambda value: value == 0)):
                count = sum(values[value] for value, parsed_value in parsed.items()
                            if parsed_value is not None and predicate(parsed_value))
                quality.append(metric(table.name, f"{field}:{suffix}", count, valid,
                                      "needs_review", "Mẫu số là giá trị parse hợp lệ; số 0 có thể hợp lý"))
        if kind == "ZIP":
            short = sum(values[value] for value, parsed_value in parsed.items()
                        if parsed_value is not None and len(parsed_value) < 5)
            quality.append(metric(table.name, f"{field}:fewer_than_five_digits", short, valid,
                                  "source_format", "Giữ nguyên biểu diễn CSV, không tự đệm số 0"))
    return result


def coordinate_index(table, quality):
    zip_counts = Counter()
    points = defaultdict(set)
    states = defaultdict(set)
    invalid, zero_pair, outside_box = 0, 0, 0
    zip_index, latitude, longitude, state = map(table.columns.index, (
        "geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng", "geolocation_state"
    ))
    for row in table.rows:
        key = row[zip_index]
        lat, lon = number(row[latitude]), number(row[longitude])
        zip_counts[key] += 1
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            invalid += 1
        elif (lat, lon) == (0, 0):
            zero_pair += 1
        else:
            outside_box += not (
                BRAZIL_LAT_RANGE[0] <= lat <= BRAZIL_LAT_RANGE[1]
                and BRAZIL_LON_RANGE[0] <= lon <= BRAZIL_LON_RANGE[1]
            )
            if re.fullmatch(r"[0-9]{1,5}", key):
                points[key].add((lat, lon))
                if not missing(row[state]):
                    states[key].add(row[state])
    non_missing_keys = sum(not missing(key) for key in zip_counts)
    quality.extend([
        metric(GEO, "coordinate_missing_invalid_or_out_of_range", invalid, len(table.rows), "schema_domain"),
        metric(GEO, "coordinate_pair_zero_zero", zero_pair, len(table.rows), "needs_review"),
        metric(GEO, "coordinate_outside_brazil_screening_box", outside_box,
               len(table.rows) - invalid - zero_pair, "needs_review",
               "Hộp sàng lọc IBGE làm tròn rộng: vĩ độ [-34,6], kinh độ [-74,-28]; không lọc dòng"),
        metric(GEO, "zip_prefix_with_multiple_rows", sum(count > 1 for key, count in zip_counts.items() if not missing(key)),
               non_missing_keys, "join_risk"),
        metric(GEO, "zip_prefix_with_multiple_valid_pairs", sum(len(group) > 1 for group in points.values()),
               len(points), "join_risk", "Cặp lat/lon phân biệt sau khi parse; chưa chọn đại diện"),
        metric(GEO, "zip_prefix_with_multiple_state_codes", sum(len(group) > 1 for group in states.values()),
               len(states), "join_risk", "Đếm mã bang khác nhau trong các dòng có tọa độ hợp lệ về toán học"),
    ])
    return zip_counts, set(points)


def key_counts(table, fields):
    indices = [table.columns.index(field) for field in fields]
    if len(indices) == 1:
        return Counter(map(operator.itemgetter(indices[0]), table.rows))
    return Counter(tuple(row[index] for index in indices) for row in table.rows)


def non_missing_key(key):
    parts = (key,) if isinstance(key, str) else key
    return all(not missing(part) for part in parts)


def audit_keys(tables, geo_counts):
    result = []
    for table, fields, role in KEYS:
        counts = geo_counts if table == GEO else key_counts(tables[table], fields)
        observed = [count for key, count in counts.items() if non_missing_key(key)]
        total = counts.total()
        result.append({
            "table": table, "key": "+".join(fields), "role": role, "rows": total,
            "missing_key_rows": total - sum(observed), "distinct_non_missing_keys": len(observed),
            "duplicate_key_values": sum(count > 1 for count in observed),
            "rows_on_duplicate_keys": sum(count for count in observed if count > 1),
            "surplus_rows_after_one_per_key": sum(count - 1 for count in observed),
        })
    return result


def trial_join(left_values, right_counts, order_sets, name, left_col, right_col):
    """Perform a technical LEFT / INNER join on keys by exact multiplicity, without row materialization."""
    left_counts = Counter(left_values)
    usable_right = {key: count for key, count in right_counts.items() if non_missing_key(key)}
    matched_keys = left_counts.keys() & usable_right.keys()
    left_rows, right_rows = left_counts.total(), right_counts.total()
    matched = sum(left_counts[key] for key in matched_keys)
    inner_rows = sum(left_counts[key] * usable_right[key] for key in matched_keys)
    left_join_rows = inner_rows + left_rows - matched
    present = set().union(*order_sets.values())
    matched_orders = set().union(*(order_sets.get(key, set()) for key in matched_keys))
    left_multi = any(left_counts[key] > 1 for key in matched_keys)
    right_multi = any(usable_right[key] > 1 for key in matched_keys)
    cardinality = ("N" if left_multi else "1") + ":" + ("N" if right_multi else "1") if matched else "N/A"
    return {
        "relation": name, "left_key": left_col, "right_key": right_col, "cardinality_on_matched_keys": cardinality,
        "left_rows": left_rows, "right_rows": right_rows, "matched_left_rows": matched,
        "unmatched_left_rows": left_rows - matched,
        "missing_left_key_rows": sum(count for key, count in left_counts.items() if not non_missing_key(key)),
        "unmatched_distinct_non_missing_left_keys": sum(non_missing_key(key) for key in left_counts if key not in matched_keys),
        "row_match_pct": fraction(matched, left_rows), "inner_join_rows": inner_rows, "left_join_rows": left_join_rows,
        "extra_left_join_rows": left_join_rows - left_rows,
        "left_join_multiplier": round(left_join_rows / left_rows, 6) if left_rows else "",
        "orders_before_left": len(present), "orders_after_left": len(present),
        "orders_after_inner": len(matched_orders), "orders_lost_inner": len(present - matched_orders),
    }


def order_sets(records, key):
    indexed = defaultdict(set)
    for row in records:
        indexed[row[key]].add(row["order_id"])
    return indexed


def via_lookup(table, key, links, id_field):
    indexed = defaultdict(set)
    for row in table.dictionaries():
        indexed[row[key]].update(links.get(row[id_field], ()))
    return indexed


def audit_joins(tables, geo_counts):
    orders = list(tables[ORDER].dictionaries())
    items = list(tables[ITEM].dictionaries())
    customers = order_sets(orders, "customer_id")
    sellers = order_sets(items, "seller_id")
    pairs = [
        (ORDER, CUSTOMER, "customer_id", "customer_id", customers),
        (ORDER, ITEM, "order_id", "order_id", order_sets(orders, "order_id")),
        (ITEM, PRODUCT, "product_id", "product_id", order_sets(items, "product_id")),
        (ITEM, SELLER, "seller_id", "seller_id", sellers),
        (CUSTOMER, GEO, "customer_zip_code_prefix", "geolocation_zip_code_prefix",
         via_lookup(tables[CUSTOMER], "customer_zip_code_prefix", customers, "customer_id")),
        (SELLER, GEO, "seller_zip_code_prefix", "geolocation_zip_code_prefix",
         via_lookup(tables[SELLER], "seller_zip_code_prefix", sellers, "seller_id")),
    ]
    result = []
    for left, right, lk, rk, linked_orders in pairs:
        rhs = geo_counts if right == GEO else Counter(tables[right].values(rk))
        result.append(trial_join(tables[left].values(lk), rhs, linked_orders, f"{left} -> {right}", lk, rk))
    return result


def audit_orders(tables, quality):
    counts = Counter()
    observed = Counter()
    statuses = Counter()
    delivered_with_missing = Counter()
    purchases = []
    delivery_lags = []
    dates = {}
    pairs = (
        (0, 1, "approval_before_purchase"),
        (0, 2, "carrier_before_purchase"),
        (0, 3, "customer_delivery_before_purchase"),
        (1, 2, "carrier_before_approval"),
        (1, 3, "customer_delivery_before_approval"),
        (2, 3, "customer_delivery_before_carrier"),
        (0, 4, "estimated_calendar_day_before_purchase"),
    )
    for row in tables[ORDER].dictionaries():
        status = row["order_status"] or "(missing)"
        statuses[status] += 1
        parsed = tuple(timestamp(row[col]) for col in DATE_COLUMNS)
        purchased, _, carrier, delivered, estimated = parsed
        dates[row["order_id"]] = parsed
        for name, parsed_time in zip(DATE_COLUMNS, parsed):
            if missing(row[name]):
                counts[f"{name}:missing"] += 1
                if status == "delivered":
                    delivered_with_missing[f"{name}:missing_in_delivered"] += 1
            elif parsed_time is None:
                counts[f"{name}:nonparseable"] += 1
        if purchased:
            purchases.append(purchased)
        if delivered and estimated:
            counts["both_target_timestamps_parseable"] += 1
            counts["both_target_timestamps_parseable_in_delivered"] += status == "delivered"
            counts["delivery_on_estimated_calendar_day"] += delivered.date() == estimated.date()
        if estimated:
            counts["estimated_time_midnight"] += estimated.hour == estimated.minute == estimated.second == 0
            observed["estimated_time_midnight"] += 1
        if purchased and delivered and delivered >= purchased:
            delivery_lags.append((delivered - purchased).total_seconds() / 86400)
        invalid = False
        for before, after, key in pairs:
            if parsed[before] and parsed[after]:
                observed[key] += 1
                wrong = parsed[after].date() < parsed[before].date() if after == 4 else parsed[after] < parsed[before]
                counts[key] += wrong
                invalid |= wrong
        counts["at_least_one_chronology_flag"] += invalid
        counts["carrier_timestamp_observed"] += carrier is not None
    n = len(tables[ORDER].rows)
    for _, _, name in pairs:
        quality.append(metric(ORDER, name, counts[name], observed[name], "chronology_flag",
                              "So sánh mốc có thể parse; chỉ dùng ngày lịch cho cam kết trước ngày đặt"))
    quality.append(metric(ORDER, "at_least_one_chronology_flag", counts["at_least_one_chronology_flag"], n,
                          "chronology_flag", "Số dòng đơn có ít nhất một cờ theo các cặp đã kiểm tra"))
    output = [metric(ORDER, f"status:{status}", count, n, "status") for status, count in sorted(statuses.items())]
    output.append(metric(ORDER, "status:non_delivered", n - statuses["delivered"], n,
                         "status", "Toàn bộ trạng thái khác delivered, bao gồm canceled"))
    for field in DATE_COLUMNS:
        for mode in ("missing", "nonparseable"):
            name = f"{field}:{mode}"
            output.append(metric(ORDER, name, counts[name], n, "coverage"))
        name = f"{field}:missing_in_delivered"
        output.append(metric(ORDER, name, delivered_with_missing[name], statuses["delivered"], "coverage"))
    output.extend([
        metric(ORDER, "both_target_timestamps_parseable", counts["both_target_timestamps_parseable"], n,
               "coverage", "Có cả hai mốc parse được; chưa lọc trạng thái hoặc cờ chronology"),
        metric(ORDER, "both_target_timestamps_parseable_in_delivered",
               counts["both_target_timestamps_parseable_in_delivered"], statuses["delivered"], "coverage"),
        metric(ORDER, "estimated_time_midnight", counts["estimated_time_midnight"],
               observed["estimated_time_midnight"], "coverage", "Độ chính xác giờ của mốc dự kiến cần xác minh"),
        metric(ORDER, "delivery_on_estimated_calendar_day", counts["delivery_on_estimated_calendar_day"],
               counts["both_target_timestamps_parseable"], "comparison_boundary", "Không gán nhãn trễ"),
        metric(ORDER, "at_least_one_chronology_flag", counts["at_least_one_chronology_flag"], n, "chronology_flag"),
        metric(ORDER, "carrier_timestamp_observed", counts["carrier_timestamp_observed"], n, "coverage"),
    ])
    if purchases:
        output.extend([
            metric(ORDER, "purchase_min", min(purchases), "", "scope", "Giờ theo snapshot, không khai báo múi giờ"),
            metric(ORDER, "purchase_max", max(purchases), "", "scope", "Giờ theo snapshot, không khai báo múi giờ"),
        ])
    if delivery_lags:
        output.extend([
            metric(ORDER, "observed_nonnegative_purchase_to_delivery_pairs", len(delivery_lags), n, "label_availability_proxy"),
            metric(ORDER, "observed_purchase_to_delivery_max_days", round(max(delivery_lags), 6), "",
                   "label_availability_proxy", "Chỉ đo thời gian đến giao thực tế; không xác nhận thời điểm nhập nhãn"),
        ])
    return output, dates


def audit_order_features(tables, valid_zip, dates, quality):
    customers = {row["customer_id"]: row["customer_zip_code_prefix"] for row in tables[CUSTOMER].dictionaries()}
    sellers = {row["seller_id"]: row["seller_zip_code_prefix"] for row in tables[SELLER].dictionaries()}
    product_spec = {
        row["product_id"]: tuple(number(row[col]) for col in ("product_weight_g", *DIMENSIONS))
        for row in tables[PRODUCT].dictionaries()
    }
    items_by_order = defaultdict(list)
    bad_deadline, comparable_deadline = 0, 0
    for item in tables[ITEM].dictionaries():
        items_by_order[item["order_id"]].append(item)
        deadline = timestamp(item["shipping_limit_date"])
        order_dates = dates.get(item["order_id"])
        if deadline and order_dates and order_dates[0]:
            comparable_deadline += 1
            bad_deadline += deadline < order_dates[0]
    quality.append(metric(ITEM, "shipping_limit_before_purchase", bad_deadline, comparable_deadline, "chronology_flag"))
    counts = Counter()
    for order in tables[ORDER].dictionaries():
        order_id = order["order_id"]
        has_customer = order["customer_id"] in customers
        counts["orders_without_customer_reference"] += not has_customer
        counts["purchase"] += dates[order_id][0] is not None
        items = items_by_order.get(order_id, ())
        if not items:
            counts["orders_no_items"] += 1
            continue
        counts["items"] += 1
        counts["orders_multiple_item_rows"] += len(items) > 1
        seller_ids = {item["seller_id"] for item in items}
        counts["orders_multiple_distinct_sellers"] += sum(seller_id in sellers for seller_id in seller_ids) > 1
        counts["orders_without_any_seller_reference"] += not any(seller_id in sellers for seller_id in seller_ids)
        counts["orders_any_missing_seller_reference"] += not all(seller_id in sellers for seller_id in seller_ids)
        counts["freight"] += all(number(item["freight_value"]) is not None for item in items)
        for feature, selected in (("weight", slice(0, 1)), ("volume", slice(1, 4))):
            counts[feature] += all(
                item["product_id"] in product_spec
                and all(value is not None for value in product_spec[item["product_id"]][selected])
                for item in items
            )
        counts["distance"] += (customers.get(order["customer_id"]) in valid_zip
                               and all(sellers.get(seller_id) in valid_zip for seller_id in seller_ids))
    n = len(tables[ORDER].rows)
    for name in (
        "orders_no_items", "orders_multiple_item_rows", "orders_multiple_distinct_sellers",
        "orders_without_any_seller_reference", "orders_any_missing_seller_reference",
        "orders_without_customer_reference",
    ):
        klass = "structural_property" if name.startswith("orders_multiple") else "coverage"
        note = "Người bán khác nhau có khóa tham chiếu; đơn có ít nhất một item" if "seller" in name else ""
        quality.append(metric(ORDER, name, counts[name], n, klass, note))
    return counts


def feature_availability(counts, n):
    specs = (
        ("purchase_hour", "orders.order_purchase_timestamp", "Giờ của timestamp", "order_id", "giờ",
         "purchase", "CONFIRMED", "Lấy trực tiếp từ cùng mốc cutoff; múi giờ chưa xác minh",
         "Kiểm tra quy ước múi giờ và mốc hợp lệ"),
        ("is_weekend_order", "orders.order_purchase_timestamp", "Cuối tuần theo ngày của mốc tạo đơn", "order_id",
         "0/1", "purchase", "CONFIRMED", "Dẫn xuất từ thời điểm quan sát; quy ước lịch kiểm tra ở TASK 05",
         "Không dùng mốc giao hoặc ngày sau cutoff"),
        ("seller_customer_distance_km", "items.seller_id; sellers ZIP; orders.customer_id; customers ZIP; geo lat/lon",
         "Haversine trên tọa độ đại diện, tổng hợp khoảng cách cho từng đơn sau khi phê duyệt",
         "order_id; seller_id; customer_id; ZIP", "km", "distance", "UNKNOWN",
         "Đếm đơn có tọa độ hợp lệ về toán học theo ZIP ở hai đầu cho tất cả người bán. Snapshot không xác nhận thời điểm phân công hoặc địa chỉ.",
         "W11: nhiều cặp tọa độ/ZIP và nhiều người bán; chưa chọn tọa độ đại diện hay cách tổng hợp"),
        ("freight_value", "items.freight_value", "Tổng phí của dòng hàng theo đơn, nếu ý nghĩa và thời điểm phù hợp",
         "order_id + order_item_id", "tiền nguồn", "freight", "UNKNOWN",
         "Đếm đơn có phí số học trên mọi item; không có lịch sử giá báo/tính phí tại cutoff",
         "Có thể điều chỉnh phí sau cutoff hoặc đếm trùng sau join"),
        ("item_count", "items.order_item_id", "Đếm dòng hàng theo khóa ghép nếu snapshot phù hợp lúc đặt",
         "order_id + order_item_id", "dòng hàng", "items", "ASSUMED",
         "Đếm đơn có ít nhất một dòng. Không có lịch sử thêm/hủy item tại cutoff",
         "Đếm sau join nhiều-nhiều gây nhân dòng"),
        ("order_weight_g", "items.product_id; products.product_weight_g", "Tổng trọng lượng danh mục theo dòng",
         "order_id + order_item_id; product_id", "g", "weight", "ASSUMED",
         "Đủ số học trên mọi item; không có lịch sử phiên bản danh mục",
         "Danh mục sửa sau cutoff, giá trị 0 hoặc thiếu chưa xử lý"),
        ("order_volume_cm3", "items.product_id; products.product_length_cm/height_cm/width_cm",
         "Tổng tích ba chiều của sản phẩm theo dòng", "order_id + order_item_id; product_id", "cm³", "volume", "ASSUMED",
         "Đủ ba chiều số học trên mọi item; không có lịch sử phiên bản danh mục",
         "Giá trị bất thường và thể tích kiện thật có thể khác thể tích danh mục"),
    )
    return [
        {
            "feature": name, "estimated_source": source, "planned_formula": formula, "join_keys": key,
            "unit": unit, "orders_with_structural_inputs": counts[metric_key], "order_rows": n,
            "structural_coverage_pct": fraction(counts[metric_key], n), "cutoff_availability": status,
            "evidence_and_limit": evidence, "aggregation_or_leakage_risk": risk,
        }
        for name, source, formula, key, unit, metric_key, status, evidence, risk in specs
    ]


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_dictionary(path, columns):
    lines = [
        "# Data Dictionary — Sáu bảng Olist trong phạm vi",
        "",
        "Các giá trị CSV được đọc nguyên dạng chuỗi bằng Python. Kiểu nghiệp vụ và biểu diễn quan sát",
        "được kiểm tra trong bộ nhớ, không ghi ngược dữ liệu. Ô trắng hoặc chỉ có khoảng trắng là thiếu.",
        "Số giá trị phân biệt đếm trên biểu diễn nguồn, bỏ ô thiếu. Mẫu chỉ là từ vựng trạng thái hoặc mã bang.",
        "Bảng máy đọc được gồm min/max, định dạng, giá trị hợp lệ và mẫu an toàn trong",
        "[column_profile.csv](../results/data_profile/column_profile.csv).",
        "",
        "**Cutoff** là thời điểm tạo đơn theo DEC-004 và DEC-021. CONFIRMED có cơ sở, ASSUMED",
        "là giả định nghiệp vụ, UNKNOWN thiếu bằng chứng, UNAVAILABLE là thông tin phát sinh sau cutoff.",
        "Vai trò gồm Identifier, Candidate Feature, Target Source, Post-cutoff Information, Analysis-only,",
        "Unused và Pending Verification. Feature Set chính thức được trình tại TASK 05.",
    ]
    for table in FIELDS:
        lines.extend([
            "", f"## {TABLES[table][0]}", "",
            "| Cột | Kiểu CSV → nghiệp vụ | Ý nghĩa | Đơn vị | Khóa | Thiếu | Phân biệt | Vai trò | Dùng làm feature | Cutoff | Rủi ro hoặc ghi chú |",
            "| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |",
        ])
        for row in columns:
            if row["table"] == table:
                parts = (
                    f'`{row["column"]}`', f'{row["csv_type"]} → {row["business_type"]}', row["meaning"],
                    row["unit"] or "—", row["key_role"] or "—", f'{row["missing"]} ({row["missing_pct"]}%)',
                    str(row["distinct_non_missing_raw"]), row["research_role"], row["feature_use"],
                    row["cutoff_availability"], row["leakage_or_note"],
                )
                lines.append("| " + " | ".join(parts) + " |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def run(raw, output, dictionary, collected_on, version):
    raw = raw.resolve()
    if output.resolve().is_relative_to(raw) or dictionary.resolve().is_relative_to(raw):
        raise ValueError("Paths for results must be outside the raw data directory")
    if dictionary.suffix.lower() != ".md":
        raise ValueError("Data dictionary output must be a Markdown file")
    expected = {details[0] for details in TABLES.values()}
    files = {path.name for path in raw.glob("*.csv")}
    if expected != files:
        raise ValueError(f"CSV inventory mismatch: missing {sorted(expected - files)}; unexpected {sorted(files - expected)}")
    tables, manifest, table_profiles, columns, quality = {}, [], [], [], []
    geo_counts, valid_zip = Counter(), set()
    for name, (file_name, unit, key, role, questions) in TABLES.items():
        path = raw / file_name
        table = read_table(name, path)
        n = len(table.rows)
        duplicate_rows = n - len(set(table.rows))
        table_profiles.append({
            "table": name, "file": file_name, "rows": n, "columns": len(table.columns),
            "bytes": path.stat().st_size, "observational_unit": unit, "candidate_key": key,
            "scope": "in_scope" if name in FIELDS else "inventory_only",
            "role": role, "research_questions": questions, "exact_duplicate_rows": duplicate_rows,
        })
        manifest.append({
            "file": file_name, "source": SOURCE, "source_version": version, "bytes": path.stat().st_size,
            "sha256": file_hash(path), "collected_on": collected_on, "data_rows": n, "columns": len(table.columns),
            "planned_role": role,
        })
        quality.append(metric(name, "exact_duplicate_rows", duplicate_rows, n, "verified_duplicate"))
        if name in FIELDS:
            columns.extend(profile_columns(table, quality))
            if name == GEO:
                geo_counts, valid_zip = coordinate_index(table, quality)
            else:
                tables[name] = table
    keys = audit_keys(tables, geo_counts)
    joins = audit_joins(tables, geo_counts)
    readiness, dates = audit_orders(tables, quality)
    counts = audit_order_features(tables, valid_zip, dates, quality)
    features = feature_availability(counts, len(tables[ORDER].rows))
    for file, rows in {
        "dataset_manifest.csv": manifest, "table_profile.csv": table_profiles, "column_profile.csv": columns,
        "key_integrity.csv": keys, "join_cardinality.csv": joins, "data_quality_summary.csv": quality,
        "target_availability.csv": readiness, "feature_availability.csv": features,
    }.items():
        write_csv(output / file, rows)
    write_dictionary(dictionary, columns)
    print(f"Profiled {len(manifest)} tables and {len(columns)} columns with Python {sys.version.split()[0]}")
    print(f"CSV outputs: {output}; dictionary: {dictionary}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data/raw_data")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results/data_profile")
    parser.add_argument("--dictionary", type=Path, default=ROOT / "docs/data_dictionary.md")
    parser.add_argument("--collected-on", type=date.fromisoformat, required=True, help="Actual source acquisition date")
    parser.add_argument("--source-version", default="2")
    args = parser.parse_args()
    try:
        run(args.raw_dir, args.output_dir, args.dictionary, args.collected_on, args.source_version)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Olist profiling failed: {error}\n")


if __name__ == "__main__":
    main()
