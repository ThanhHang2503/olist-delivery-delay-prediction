"""Column-level lineage and an explicit boundary between prepared data and model input."""

import pandas as pd

from .build_target import ACTUAL, APPROVAL, CARRIER, ESTIMATE, PURCHASE
from .clean_data import DIMENSIONS, FREIGHT, LAT, LON, ORDER_ID, WEIGHT, ZIP

NO_MODEL_INPUT = "NO"
IDENTIFIER = "Identifier"
CANDIDATE = "Candidate Feature"
TARGET = "Target"
LABEL = "Label Source"
AVAILABILITY = "Label Availability Metadata"
ANALYSIS = "Analysis-only"
QUALITY = "Quality/Audit Metadata"
FORBIDDEN = "Forbidden Model Input"

# Dtype, meaning, source, unit, transformation, primary role, cutoff availability, secondary role.
ORDER_SCHEMA = {
    ORDER_ID: ("string", "Định danh đơn", "orders.order_id", "ID", "unique key", IDENTIFIER, "CONFIRMED", ""),
    PURCHASE: ("datetime64[ns]", "Mốc tạo đơn và Prediction Cutoff", "orders."+PURCHASE, "timestamp",
               "parse naive as recorded", AVAILABILITY, "CONFIRMED", CANDIDATE),
    ACTUAL: ("datetime64[ns]", "Giao thực tế, proxy cận dưới cho thời điểm có kết quả", "orders."+ACTUAL,
             "timestamp", "parse naive as recorded", LABEL, "UNAVAILABLE", AVAILABILITY),
    ESTIMATE: ("datetime64[ns]", "Giao dự kiến trong nguồn", "orders."+ESTIMATE, "timestamp",
               "parse naive as recorded", LABEL, "UNKNOWN", FORBIDDEN),
    APPROVAL: ("datetime64[ns]", "Duyệt thanh toán theo snapshot", "orders."+APPROVAL, "timestamp",
               "keep parsed for audit", FORBIDDEN, "UNAVAILABLE", QUALITY),
    CARRIER: ("datetime64[ns]", "Bàn giao vận chuyển theo snapshot", "orders."+CARRIER, "timestamp",
              "keep parsed for audit", FORBIDDEN, "UNAVAILABLE", QUALITY),
    "order_status": ("string", "Trạng thái cuối trong snapshot", "orders.order_status", "category",
                     "delivered cohort", FORBIDDEN, "UNAVAILABLE", QUALITY),
    "customer_zip_code_prefix": ("string", "ZIP của khách cho liên kết địa lý", "customers.customer_zip_code_prefix",
                                 "ZIP", "pad to five digits", IDENTIFIER, "UNKNOWN", CANDIDATE),
    "customer_state": ("string", "Bang của khách", "customers.customer_state", "state",
                       "uppercase", ANALYSIS, "UNKNOWN", ""),
    "customer_geo_available": ("bool", "Khách có ZIP và bang đối chiếu được", "customers + geolocation", "boolean",
                               "lookup state-checked static reference", QUALITY, "UNKNOWN", ""),
    "item_count": ("Int64", "Số dòng hàng, không phải số kiện", "order_items.order_item_id", "rows",
                   "count unique keyed rows, missing if no items", CANDIDATE, "ASSUMED", ""),
    "seller_count": ("Int64", "Số người bán có ID đã ghi nhận", "order_items.seller_id", "sellers",
                     "count distinct known seller_id, missing if no items", QUALITY, "UNKNOWN", ""),
    FREIGHT: ("float64", "Tổng phí có đủ dòng hàng", "order_items.freight_value", "source currency",
              "sum complete item values, preserve zero", CANDIDATE, "UNKNOWN", ""),
    "order_weight_g": ("float64", "Tổng trọng lượng danh mục", "order_items + products.product_weight_g", "g",
                       "sum complete positive item weights", CANDIDATE, "ASSUMED", ""),
    "order_volume_cm3": ("float64", "Tổng tích ba kích thước của từng dòng", "order_items + products dimensions",
                         "cm³", "sum complete positive dimension products", CANDIDATE, "ASSUMED", ""),
    "candidate_geo_inputs_complete": ("bool", "Khách và toàn bộ người bán có đầu vào tọa độ", "customers + sellers + geolocation",
                                      "boolean", "check all endpoints, no distance calculated", QUALITY, "UNKNOWN", ""),
    "intermediate_chronology_flag": ("bool", "Có cờ thứ tự mốc trung gian", "orders timestamps", "boolean",
                                     "any intermediate ordering conflict", QUALITY, "UNAVAILABLE", FORBIDDEN),
    "is_delayed": ("Int8", "0 đúng/sớm hạn, 1 trễ", "orders actual and estimated delivery timestamps", "class",
                   "compare configured rule for eligible cohort", TARGET, "UNAVAILABLE", FORBIDDEN),
}
ITEM_SCHEMA = {
    ORDER_ID: ORDER_SCHEMA[ORDER_ID],
    "order_item_id": ("int64", "Số thứ tự dòng trong đơn", "order_items.order_item_id", "row index", "cast positive integer",
                      IDENTIFIER, "ASSUMED", ""),
    "product_id": ("string", "Khóa sản phẩm", "order_items.product_id", "ID", "keep observed identifier", IDENTIFIER, "ASSUMED", ""),
    "seller_id": ("string", "Khóa người bán của dòng hàng", "order_items.seller_id", "ID",
                  "keep observed identifier", IDENTIFIER, "UNKNOWN", ""),
    "seller_zip_code_prefix": ("string", "ZIP người bán", "sellers.seller_zip_code_prefix", "ZIP",
                               "pad to five digits", IDENTIFIER, "UNKNOWN", CANDIDATE),
    "seller_state": ("string", "Bang người bán", "sellers.seller_state", "state", "uppercase", ANALYSIS, "UNKNOWN", ""),
    "seller_geo_available": ("bool", "Người bán có ZIP và bang đối chiếu được", "sellers + geolocation",
                             "boolean", "lookup state-checked static reference", QUALITY, "UNKNOWN", ""),
    FREIGHT: ("float64", "Phí của dòng hàng", "order_items.freight_value", "source currency",
              "preserve zero, mask invalid", CANDIDATE, "UNKNOWN", ""),
    WEIGHT: ("float64", "Khối lượng danh mục của sản phẩm", "products."+WEIGHT, "g",
             "positive finite only", CANDIDATE, "ASSUMED", ""),
    **{column: ("float64", meaning, f"products.{column}", "cm", "positive finite only", CANDIDATE, "ASSUMED", "")
       for column, meaning in zip(DIMENSIONS, ("Chiều dài", "Chiều cao", "Chiều rộng"), strict=True)},
}
GEO_SCHEMA = {
    ZIP: ("string", "ZIP tra cứu", "geolocation.geolocation_zip_code_prefix", "ZIP",
          "pad to five digits and require unique", IDENTIFIER, "UNKNOWN", ""),
    LAT: ("float64", "Vĩ độ đại diện", "geolocation.geolocation_lat", "degrees",
          "representative of screened distinct pairs", CANDIDATE, "UNKNOWN", ""),
    LON: ("float64", "Kinh độ đại diện", "geolocation.geolocation_lng", "degrees",
          "representative of screened distinct pairs", CANDIDATE, "UNKNOWN", ""),
    "reference_state": ("string", "Bang trong bảng tham chiếu", "geolocation.geolocation_state", "state",
                        "uppercase, omit conflicted ZIPs by default", QUALITY, "UNKNOWN", ""),
}


def record_column_roles(file, frame, schema):
    if list(frame.columns) != list(schema):
        raise ValueError(f"{file}: output columns do not match the registered schema")
    rows = []
    for name, field in schema.items():
        dtype, meaning, source, unit, rule, role, availability, secondary = field
        if not pd.api.types.is_dtype_equal(frame[name].dtype, dtype):
            raise ValueError(f"{file}.{name}: expected {dtype}, got {frame[name].dtype}")
        rows.append({
            "dataset": file, "column": name, "dtype": dtype, "meaning": meaning, "source": source,
            "unit": unit, "processing_rule": rule, "role": role, "secondary_role": secondary,
            "missing_rows": int(frame[name].isna().sum()), "availability_at_cutoff": availability,
            "allowed_direct_model_input": NO_MODEL_INPUT,
        })
    return rows

