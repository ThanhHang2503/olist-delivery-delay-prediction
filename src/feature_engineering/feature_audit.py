"""Aggregate evidence and feature specifications for TASK 05."""

from decimal import Decimal

import numpy as np
import pandas as pd

from src.data_processing.build_target import ACTUAL, PURCHASE
from src.data_processing.clean_data import DIMENSIONS, FREIGHT, ORDER_ID, WEIGHT as PRODUCT_WEIGHT

from .features import (
    AGGREGATE_COLUMNS, CANDIDATES, CANDIDATE_TYPES, CONFIRMED, DISTANCE, HOUR, ITEM_COUNT, METHODS, STATUS,
    TARGET, VOLUME, WEEKEND, WEIGHT, feature_invalid_masks,
)

OLIST_SOURCE = "https://www.kaggle.com/olistbr/brazilian-ecommerce/home/"
SOURCE_FIELDS = "https://yuying410.github.io/Brazilian-E-Commerce-data-analysis/olist.html"


def availability_table():
    entries = [
        (HOUR, "Giờ đặt hàng", "Thời gian", "Orders.order_purchase_timestamp", "hour(timestamp)", "hour", "0..23 integer",
         "Tạo cùng sự kiện đặt đơn", "Có tại chính mốc cutoff đã định nghĩa", "Snapshot chứa mốc sự kiện; không cần mốc kế tiếp",
         "Cùng timestamp khóa theo DEC-021; giờ nguyên theo snapshot", "Không tự gán múi giờ",
         "Giờ diễn giải sai nếu đổi múi giờ không có bằng chứng", "Dùng timestamp đặt của yêu cầu hiện tại",
         "Từ chối timestamp thiếu, sai hoặc có chuyển timezone."),
        (WEEKEND, "Đơn cuối tuần", "Thời gian", "Orders.order_purchase_timestamp", "weekday is Saturday or Sunday", "0/1",
         "Tạo cùng sự kiện đặt đơn", "Có tại cutoff từ cùng ngày lịch đặt", "Snapshot chứa mốc sự kiện; không cần mốc kế tiếp",
         "Lịch thứ trong tuần suy ra từ ngày lưu trong nguồn", "Quy ước cuối tuần là thứ Bảy và Chủ nhật",
         "Sai nếu dùng ngày giao hoặc đổi múi giờ tùy tiện", "Dùng ngày lịch của timestamp đặt hàng",
         "Từ chối timestamp thiếu hoặc sai."),
        (DISTANCE, "Khoảng cách người bán – khách hàng", "Vận chuyển",
         "Orders.customer_id + Customers ZIP/bang + Items.seller_id + Sellers ZIP/bang + ZIP reference",
         "max Haversine among all distinct sellers of the order", "km", "0..pi*6371.0088",
         "Địa chỉ dùng cho đơn và phân công từng người bán", "Chỉ sau khi hệ thống biết đầy đủ địa chỉ và phân công",
         "Snapshot không có lịch sử đổi địa chỉ, phân công người bán hoặc phiên bản ZIP",
         "Olist mô tả người bán được thông báo sau khi mua. Thông báo không xác định thời điểm phân công thực tế",
         "Toàn bộ người bán, địa chỉ giao, điểm xuất hàng và phiên bản ZIP đã có tại cutoff",
         "Đổi địa chỉ, đổi/điều phối người bán sau cutoff làm biến hồi cứu nhìn vào tương lai",
         "Set B nghiên cứu trên snapshot có điều kiện; triển khai cần phân công và địa chỉ đúng cutoff, có ZIP đối chiếu",
         "Giữ Missing nếu thiếu một cặp; không kích hoạt Set B tự động khi dự báo."),
        (FREIGHT, "Phí vận chuyển", "Vận chuyển", "Order Items.freight_value",
         "sum of freight across all keyed item rows if complete", "BRL", "finite >= 0",
         "Phí báo cho khách có thể xuất hiện trong checkout; CSV ghi phí theo dòng",
         "Chỉ khi phí đã xác lập cho tất cả dòng hàng tại cutoff",
         "Snapshot dòng hàng không có lịch sử báo phí hoặc điều chỉnh",
         "Tài liệu mô tả phân bổ phí theo item, không cung cấp timestamp khóa phí",
         "Mọi dòng và phí trong CSV phản ánh báo giá lúc tạo đơn", "Phí snapshot có thể đã phân bổ hoặc cập nhật sau đặt",
         "Set B nghiên cứu trên snapshot có điều kiện; triển khai cần phí từng dòng đã khóa tại cutoff",
         "Giữ Missing nếu thiếu một thành phần; phí ghi nhận khác chi phí logistics."),
        (ITEM_COUNT, "Số dòng mặt hàng", "Hàng hóa", "Order Items.order_id + order_item_id",
         "number of distinct keyed item rows of the order", "dòng hàng", "integer >= 1 when present",
         "Giỏ hàng tồn tại trước khi tạo đơn; danh sách xác nhận có thể đổi sau đó",
         "Khi hệ thống có danh sách dòng hàng đúng thời điểm đặt",
         "Snapshot không có lịch sử thêm/hủy dòng, không có cột quantity độc lập",
         "Khóa ghép duy nhất; order_item_id là số thứ tự dòng trong cùng đơn",
         "Dòng hàng trong snapshot trùng với danh sách được chấp nhận lúc đặt",
         "Đơn sửa/hủy bớt mục có thể đổi số dòng sau cutoff", "Đọc danh sách dòng hàng tại lúc tạo đơn",
         "Giữ Missing nếu thiếu dữ liệu dòng; không gán 0."),
        (WEIGHT, "Tổng trọng lượng", "Hàng hóa", "Order Items.product_id + Products.product_weight_g",
         "sum catalog gram values over all item rows if complete", "g", "finite > 0",
         "Dữ liệu danh mục có thể được nhập hoặc sửa trước hay sau khi mua",
         "Khi tra được phiên bản danh mục hiệu lực tại cutoff và danh sách dòng đúng thời điểm",
         "Snapshot danh mục không có phiên bản hiệu lực tại lúc đặt",
         "Có trường trọng lượng danh mục; không có lịch sử phiên bản hoặc cân sau đóng gói",
         "Trọng lượng danh mục tại thời điểm mua phù hợp với snapshot và đủ mọi dòng",
         "Sửa dữ liệu sản phẩm hoặc dùng trọng lượng đóng gói thực tế sau cutoff",
         "Chỉ lấy thuộc tính danh mục có hiệu lực lúc đặt", "Thiếu một trọng lượng thì giữ thiếu cả tổng."),
        (VOLUME, "Tổng thể tích", "Hàng hóa", "Order Items.product_id + Products.product_length_cm/product_height_cm/product_width_cm",
         "sum(length_cm * height_cm * width_cm) across all item rows if complete", "cm³", "finite > 0",
         "Ba chiều danh mục có thể được nhập hoặc sửa trước hay sau khi mua",
         "Khi tra được phiên bản cả ba chiều tại cutoff và danh sách dòng đúng thời điểm",
         "Snapshot danh mục không có phiên bản hiệu lực tại lúc đặt",
         "Có ba chiều danh mục; không có dữ liệu thể tích đóng gói thực tế theo thời điểm",
         "Ba chiều danh mục và danh sách dòng đúng phiên bản lúc tạo đơn",
         "Kích thước sửa sau cutoff hoặc thay bằng số đo kiện sau đóng gói",
         "Chỉ đọc các chiều danh mục hiệu lực lúc đặt",
         "Thiếu một chiều hoặc một dòng thì giữ thiếu cả tổng."),
    ]
    fields = ["feature", "vietnamese_name", "feature_group", "source", "formula", "unit", "domain", "event_origin",
              "system_available_when", "snapshot_and_update_limit", "evidence", "assumption", "leakage_risk",
              "conditions_for_use", "missing_action"]
    info = pd.DataFrame(entries, columns=fields)
    info["cutoff_availability"] = info["feature"].map(STATUS)
    info["dtype"] = info["feature"].map(CANDIDATE_TYPES)
    info["approval"] = "LOCKED"
    info["primary_reference"] = OLIST_SOURCE
    info["field_description_cross_reference"] = SOURCE_FIELDS
    return info


def item_aggregation_audit(orders, items):
    """Independently cross-check the reused TASK 04 columns without regenerating them."""
    zero_freight = 0
    per_order = {}
    fields = [ORDER_ID, "order_item_id", "product_id", FREIGHT, PRODUCT_WEIGHT, *DIMENSIONS]
    for order, seq, product, fee, weight, length, height, width in items[fields].itertuples(index=False, name=None):
        slot = per_order.setdefault(order, [0, Decimal(0), Decimal(0), Decimal(0), set(), 0])
        slot[0] += 1
        slot[4].add(product)
        slot[5] = max(slot[5], seq)
        zero_freight += fee == 0
        measures = (fee, weight, None if any(pd.isna(v) for v in (length, height, width)) else
                    Decimal(str(length)) * Decimal(str(height)) * Decimal(str(width)))
        for index, measure in enumerate(measures, 1):
            if pd.isna(measure):
                slot[index] = None
            elif slot[index] is not None:
                slot[index] += Decimal(str(measure))
    missing = dict.fromkeys(AGGREGATE_COLUMNS, 0)
    mismatch = dict.fromkeys(AGGREGATE_COLUMNS, 0)
    different_product_count = different_max_seq = 0
    check_columns = [ORDER_ID, ITEM_COUNT, FREIGHT, WEIGHT, VOLUME]
    for order, *values in orders[check_columns].itertuples(index=False, name=None):
        record = per_order.get(order, [None, None, None, None, set(), None])
        different_product_count += record[0] is not None and record[0] != len(record[4])
        different_max_seq += record[0] != record[5]
        for column, source, expected in zip(check_columns[1:], values, record[:4], strict=True):
            if expected is None:
                missing[column] += 1
                mismatch[column] += not pd.isna(source)
            else:
                mismatch[column] += pd.isna(source) or abs(Decimal(str(source)) - expected) > Decimal("0.0000001")
    if any(mismatch.values()):
        raise ValueError(f"TASK 04 aggregate reconciliation failed: {mismatch}")
    out = [{"check": f"{name}_missing", "count": missing[name]} for name in AGGREGATE_COLUMNS]
    out.extend({"check": f"{name}_mismatch_to_task04", "count": mismatch[name]} for name in AGGREGATE_COLUMNS)
    out.extend([
        {"check": "approved_item_rows", "count": len(items)},
        {"check": "orders_with_items", "count": len(per_order)},
        {"check": "zero_freight_item_rows_retained", "count": zero_freight},
        {"check": "order_rows_where_distinct_products_differs_from_item_count", "count": different_product_count},
        {"check": "order_rows_where_max_item_sequence_differs_from_item_count", "count": different_max_seq},
    ])
    return pd.DataFrame(out)


def feature_summary(dataset, availability):
    units = availability.set_index("feature")["unit"]
    invalid = feature_invalid_masks(dataset)
    summary = []
    for name in CANDIDATES:
        values = dataset[name]
        q1, median, q3, p95, p99 = values.quantile([.25, .5, .75, .95, .99])
        n = int(values.count())
        summary.append({
            "feature": name, "dtype": str(values.dtype), "unit": units[name], "orders": len(values),
            "valid": n, "missing": len(values)-n, "missing_pct": 100*(len(values)-n)/len(values),
            "zero": int(values.eq(0).sum()), "invalid": int(invalid[name].sum()), "minimum": values.min(),
            "maximum": values.max(), "mean": values.mean(), "median": median, "sample_std": values.std(),
            "q1": q1, "q3": q3, "p95": p95, "p99": p99, "distinct_valid": values.nunique(), "skewness": values.skew(),
        })
    return pd.DataFrame(summary)


def distance_audits(distances):
    masks = {
        "all": pd.Series(True, index=distances.index), "single_seller": distances.sellers.eq(1),
        "multiple_sellers": distances.sellers.gt(1), "no_seller": distances.sellers.eq(0),
    }
    groups, comparison = [], []
    bins = [0, 100, 500, 1000, 2000, np.inf]
    for scope, mask in masks.items():
        frame = distances.loc[mask]
        full = frame.maximum.notna()
        partial = frame.usable_seller_pairs.gt(0) & ~full
        groups.append({
            "scope": scope, "orders": len(frame), "all_pairs_usable": int(full.sum()),
            "partly_usable_pairs": int(partial.sum()), "no_usable_pair": int(frame.usable_seller_pairs.eq(0).sum()),
            "customer_geo_missing": int((~frame.customer_geo_available).sum()),
            "no_seller_geo_available": int(frame.sellers_with_location.eq(0).sum()),
            "at_least_one_seller_geo_missing": int(frame.sellers_with_location.lt(frame.sellers).sum()),
            "distinct_seller_order_pairs": int(frame.sellers.sum()),
            "usable_seller_order_pairs": int(frame.usable_seller_pairs.sum()),
        })
        if scope == "no_seller":
            continue
        for method in METHODS:
            values = frame[method].dropna()
            comparison.append({
                "scope": scope, "metric": "distance_km", "method": method, "orders": len(frame),
                "valid": len(values), "missing": len(frame)-len(values), "minimum": values.min(), "mean": values.mean(),
                "median": values.median(), "p95": values.quantile(.95), "maximum": values.max(),
                "zero": int(values.eq(0).sum()),
            })
            for cat, count in pd.cut(values, bins, include_lowest=True).value_counts(sort=False).items():
                comparison.append({
                    "scope": scope, "metric": "distribution", "method": method,
                    "band_km": f"{max(0, cat.left):g}-{cat.right:g}", "orders": len(frame),
                    "valid": len(values), "bin_count": count,
                })
        if scope == "multiple_sellers":
            for a, b in (("maximum", "mean"), ("maximum", "item_weighted_mean"), ("mean", "item_weighted_mean")):
                diff = (frame[a] - frame[b]).dropna().abs()
                comparison.append({
                    "scope": scope, "metric": "absolute_delta_km", "method": f"{a}_vs_{b}", "orders": len(frame),
                    "valid": len(diff), "missing": len(frame)-len(diff), "minimum": diff.min(), "mean": diff.mean(),
                    "median": diff.median(), "p95": diff.quantile(.95), "maximum": diff.max(),
                    "zero": int(diff.le(1e-10).sum()),
                })
    return pd.DataFrame(groups), pd.DataFrame(comparison)


def leakage_and_sets(config):
    roles = [
        (ORDER_ID, "Identifier", "NO", "Khóa, đối soát cohort và join"),
        (PURCHASE, "Split Metadata", "NO", "Cutoff; chỉ dẫn xuất giờ và cuối tuần theo danh sách"),
        (ACTUAL, "Label Availability Metadata", "NO", "Mốc giao quan sát, proxy cận dưới; thời điểm ghi nhãn chưa biết"),
        (TARGET, "Target", "NO", "Label đầu ra, giữ nguyên theo DEC-035"),
    ]
    roles += [(name, "Approved Feature", "SET_A_AND_B" if name in CONFIRMED else "SET_B_CONDITIONAL",
               f"{STATUS[name]}. Set B chỉ là nghiên cứu snapshot khi chưa có bằng chứng đầy đủ tại cutoff.")
              for name in CANDIDATES]
    roles += [
        ("feature_set_A", "Approved Feature Set", "CONTROL", "Chỉ hai biến đã xác nhận ở cutoff"),
        ("feature_set_B", "Approved Feature Set", "CONDITIONAL_MAIN_RESEARCH",
         "Diễn giải trên snapshot khi đầu vào chưa được xác minh. Không kích hoạt tự động khi dự báo."),
        ("fair_comparison", "Audit Metadata", "NO",
         "Cùng cohort, temporal split, quy tắc Label Availability và đánh giá. Giao thức cụ thể chờ TASK 06."),
        ("order_status / order_approved_at / order_delivered_carrier_date", "Forbidden Model Input", "NO", "Nguồn hậu cutoff"),
        ("seller_id / product_id / customer_id", "Identifier", "NO", "Dùng khóa liên kết; không xuất sang Feature Dataset"),
        ("weekdays / distinct_product_count / method_deltas", "Analysis-only", "NO", "Chỉ có bảng đối soát tổng hợp"),
        ("chronology / partial_coordinates / source_availability_flags", "Audit Metadata", "NO", "Không dùng cờ snapshot làm chỉ báo X"),
        ("actual_delivery_duration / actual_delay_days / target_derivatives", "Forbidden Model Input", "NO", "Dẫn xuất từ kết quả giao"),
        ("full_period_fitting / selection", "Audit Metadata", "NO", "Chỉ biến đổi xác định; không split, fit hoặc chọn bằng target"),
    ]
    proposals = [
        {"scope": scope, "set_id": config["feature_set_policy"][scope]["label"], "position": pos,
         "feature": name, "availability": STATUS[name],
         "research_role": config["feature_set_policy"][scope]["research_role"],
         "use_condition": config["feature_set_policy"][scope]["use_condition"],
         "approved_for_model_input": "YES" if scope == "confirmed" else "CONDITIONAL",
         "experiment_protocol": config["comparison_policy"]["design_task"]}
        for scope, columns in config["feature_sets"].items()
        for pos, name in enumerate(columns, start=1)
    ]
    return pd.DataFrame(roles, columns=["field_or_check", "role", "model_input_status", "policy"]), pd.DataFrame(proposals)


def make_audits(dataset, orders, items, distances, config):
    availability = availability_table()
    summary = feature_summary(dataset, availability)
    coverage = summary[["feature", "orders", "valid", "missing", "missing_pct"]].merge(
        availability[["feature", "cutoff_availability"]], on="feature", validate="one_to_one",
    )
    coverage["coverage_pct"] = 100 - coverage["missing_pct"]
    multi, comparison = distance_audits(distances)
    leakage, proposals = leakage_and_sets(config)
    quality = [
        ("cohort_rows", len(dataset)), ("unique_order_ids", dataset[ORDER_ID].nunique()),
        ("target_missing", int(dataset[TARGET].isna().sum())), ("target_positive", int(dataset[TARGET].sum())),
        ("invalid_feature_cells", int(summary.invalid.sum())), ("missing_feature_cells", int(summary.missing.sum())),
        ("orders_missing_any_candidate", int(dataset[list(CANDIDATES)].isna().any(axis=1).sum())),
        ("max_distance_km_display_precision_only_no_round_before_aggregation", float(dataset[DISTANCE].max())),
        ("volume_weight_pairwise_spearman_descriptive", dataset[[WEIGHT, VOLUME]].corr(method="spearman").iloc[0,1]),
        ("distance_freight_pairwise_spearman_descriptive", dataset[[DISTANCE, FREIGHT]].corr(method="spearman").iloc[0,1]),
    ]
    quality.extend((f"purchase_hour_{hour:02d}_orders", int(count)) for hour, count in
                   dataset[HOUR].value_counts().reindex(range(24), fill_value=0).items())
    quality.append(("weekend_orders", int(dataset[WEEKEND].sum())))
    return {
        "feature_availability": availability, "feature_summary": summary, "feature_coverage": coverage,
        "distance_method_comparison": comparison, "multi_seller_audit": multi,
        "item_aggregation_audit": item_aggregation_audit(orders, items),
        "feature_quality_audit": pd.DataFrame(quality, columns=["check", "value"]),
        "leakage_audit": leakage, "feature_set_proposals": proposals,
    }

