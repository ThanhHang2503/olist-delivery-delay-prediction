"""Presentation data for TASK 16, from development and approved aggregates."""

from functools import lru_cache
import io
import json
from datetime import datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from src.feature_engineering.features import CANDIDATES, HOUR, WEEKEND, temporal_features
from .inputs import InputError
from .model import ArtifactError, verified_bytes
from .ui_locale import number, percent

OUTPUT = Path("results/streamlit_ui")
MANIFEST = OUTPUT / "data_manifest.json"
GROUPS = OUTPUT / "validation_model_groups.csv"
POOL = Path("examples/brazil_synthetic.csv")
TABLES = {
    "comparison": "results/final_test/tables/validation_test_comparison.csv",
    "runtime": "results/final_test/tables/runtime.csv",
    "errors": "results/error_analysis/tables/official_error_counts.csv",
    "months": "results/error_analysis/tables/test_subgroup_metrics.csv",
    "importance": "results/explainability/tables/permutation_importance.csv",
    "ablation": "results/ablation/tables/delta_ap.csv",
    "what_if": "results/ablation/tables/what_if_summary.csv",
    "sensitivity": "results/sensitivity/tables/threshold_development.csv",
}
TOPICS = {
    "errors": "Kết quả phân loại", "months": "Hiệu suất theo thời gian",
    "importance": "Tầm quan trọng của đặc trưng", "ablation": "Loại bỏ nhóm đặc trưng",
    "what_if": "Thay đổi đầu vào", "sensitivity": "Độ nhạy theo ngưỡng phân loại",
}
OUTCOMES = ("TN", "FP", "FN", "TP")
DELIVERY_CLASSES = ("Đúng hạn", "Giao trễ")
LABELS = dict(zip(CANDIDATES, ("Giờ đặt", "Cuối tuần", "Khoảng cách", "Phí vận chuyển",
                               "Số dòng mặt hàng", "Trọng lượng", "Thể tích"), strict=True))
MODELS = dict(zip(("BASELINE", "LR", "DT", "RF", "LGBM"),
                  ("Mốc đối chiếu", "Logistic Regression", "Decision Tree", "Random Forest", "LightGBM"), strict=True))
METRICS = {"ap": "Độ chính xác trung bình (AP)", "roc_auc": "ROC-AUC", "precision": "Độ chính xác cảnh báo",
           "recall": "Tỷ lệ phát hiện đơn trễ", "f1": "Điểm F1", "accuracy": "Độ chính xác chung", "brier": "Điểm Brier",
           "pr_auc_trapezoidal": "PR-AUC (hình thang)"}


def read_manifest(root):
    return json.loads((root / MANIFEST).read_bytes())


def read_table(root, manifest, path):
    ref = manifest["tables"][str(path).replace("\\", "/")]
    return _verified_table(root, path, ref["sha256"], ref["bytes"]).copy()


@lru_cache(maxsize=12)
def _verified_table(root, path, sha256, size):
    payload = verified_bytes(root, path, sha256, size)
    return pd.read_csv(io.BytesIO(payload), float_precision="round_trip", keep_default_na=False)


def model_comparison(root, manifest, feature_set):
    scores = read_table(root, manifest, TABLES["comparison"])
    scores = scores.loc[scores["threshold_role"].eq("official") & scores["feature_set"].isin(["shared", feature_set])]
    runtime = read_table(root, manifest, TABLES["runtime"])
    runtime = runtime.loc[runtime["operation"].eq("predict_proba_end_to_end"),
                          ["model_id", "training_seconds_saved", "seconds", "seconds_per_order", "model_bytes"]]
    result = scores.merge(runtime, on="model_id", how="inner", validate="one_to_one")
    result["algorithm"] = result["model_id"].str.split("-").str[0].map(MODELS)
    if len(result) != 5 or set(result["algorithm"]) != set(MODELS.values()):
        raise ArtifactError("Thiếu một cấu hình đã lưu trong bộ kết quả.")
    return result


def choose_groups(frame, fields):
    fields = sorted(fields, key=CANDIDATES.index)
    if not 1 <= len(fields) <= 2 or len(fields) != len(set(fields)):
        raise ValueError("Chọn một hoặc hai đặc trưng khác nhau.")
    second = fields[1] if len(fields) == 2 else ""
    table = frame.loc[frame["feature_x"].eq(fields[0]) & frame["feature_y"].eq(second)].copy()
    if table.empty:
        raise ArtifactError("Thiếu bảng nhóm development đã xác minh.")
    return fields, table


def selected_row(frame, keys):
    return frame.loc[frame["group_key"].isin(keys)].iloc[0] if keys and frame["group_key"].isin(keys).any() else None


def topic_data(root, manifest, topic, *, source=None):
    frame = read_table(root, manifest, TABLES[topic]) if source is None else source
    if topic == "errors":
        r = frame.loc[frame["model_id"].eq("LR-B")].iloc[0]
        rows = [("Đúng hạn, dự báo đúng (TN)", r.tn, "Đơn đúng hạn được dự báo đúng hạn."),
                ("Cảnh báo nhầm (FP)", r.fp, "Đơn đúng hạn được dự báo giao trễ."),
                ("Bỏ sót đơn trễ (FN)", r.fn, "Đơn giao trễ được dự báo đúng hạn."),
                ("Phát hiện đúng đơn trễ (TP)", r.tp, "Đơn giao trễ được dự báo giao trễ.")]
        if sum(count for _, count, _ in rows) != r.samples:
            raise ArtifactError("Ma trận phân loại không khớp số đơn kiểm thử đã lưu.")
        summary = (f"Trong tập kiểm thử ({number(r.samples)} đơn), LR-B-before có {number(r.fp)} cảnh báo nhầm "
                   f"và bỏ sót {number(r.fn)} đơn trễ tại ngưỡng đã khóa.")
        axis = "Số đơn"
    elif topic == "months":
        frame = frame.loc[frame["model_id"].eq("LR-B") & frame["dimension"].eq("month")].copy()
        frame = frame.sort_values("bin")
        frame[["ap", "recall"]] = frame[["ap", "recall"]].apply(pd.to_numeric, errors="raise")
        rows = []
        for r in frame.itertuples():
            year, month = r.bin.split("-")
            label = f"Tháng {int(month)}/{year}"
            rows.append((label, r.ap, f"{label}: AP {number(r.ap, 5)}, phát hiện {percent(r.recall)} đơn trễ. "
                         f"Có {number(r.late)}/{number(r.samples)} đơn giao trễ."))
        summary = "AP theo tháng trong tập kiểm thử đã lưu. Tháng đầu và tháng cuối chỉ gồm những ngày thuộc tập kiểm thử."
        axis = METRICS["ap"]
    elif topic == "importance":
        rows = [(LABELS[r.feature], r.mean_ap_decrease,
                 f"{LABELS[r.feature]}: mức giảm AP trung bình {number(r.mean_ap_decrease, 5, signed=True)} ± "
                 f"{number(r.std_ap_decrease_ddof_0, 5)} qua {r.repeats} lượt.")
                for r in frame.itertuples()]
        summary = (f"Khoảng cách đứng đầu trong tập xác thực với mức giảm AP {number(max(v for _,v,_ in rows), 5)}. "
                   "Hoán vị có thể làm mất tương quan giữa các biến.")
        axis = "Mức giảm AP khi hoán vị"
    elif topic == "ablation":
        labels = ["Đủ nhóm của tập B", "Bỏ thời gian", "Bỏ vận chuyển", "Bỏ hàng hóa", "Chỉ thời gian"]
        rows = [(label, r.delta_ap_vs_full, f"{r.ablation} · {label}: AP {number(r.ap, 5)} với {r.features} biến. "
                 f"Chênh lệch AP {number(r.delta_ap_vs_full, 5, signed=True)}.")
                for label, r in zip(labels, frame.itertuples(), strict=True)]
        summary = f"Bỏ nhóm vận chuyển làm AP giảm nhiều nhất ({number(min(v for _,v,_ in rows), 5, signed=True)}) trong tập xác thực."
        axis = "Chênh lệch AP so với tập B đầy đủ"
    elif topic == "what_if":
        labels = {"distance":"Khoảng cách","freight":"Phí","transport":"Khoảng cách + phí",
                  "basket_and_freight":"Giỏ hàng + phí","hour":"Giờ đặt","weekday_weekend":"Cờ cuối tuần"}
        rows = [(f"{labels[r.scenario]} {'↑' if r.direction > 0 else '↓'}", r.median_delta * 100,
                 f"{number(r.matched)} cặp khả thi. Mức thay đổi trung vị của điểm rủi ro là "
                 f"{number(r.median_delta*100, 3, signed=True)} điểm phần trăm.")
                for r in frame.itertuples()]
        summary = f"{number(frame['matched'].sum())} cặp trong tập phát triển. Thay đổi điểm rủi ro chưa cho biết hiệu quả can thiệp."
        axis = "Mức thay đổi trung vị của điểm rủi ro (điểm phần trăm)"
    else:
        frame = frame.loc[frame["model_id"].eq("LR-B")].sort_values("threshold")
        rows = [(number(r.threshold, 5) + (" · chính thức" if r.scenario == "locked" else ""), r.f1,
                 f"Ngưỡng {number(r.threshold, 5)}: F1 {number(r.f1, 4)}, phát hiện {percent(r.recall)} đơn trễ, "
                 f"{number(r.fp)} cảnh báo nhầm và {number(r.fn)} bỏ sót.")
                for r in frame.itertuples()]
        summary = "Kịch bản đổi ngưỡng trong tập xác thực đủ điều kiện. Dự báo sử dụng ngưỡng chính thức."
        axis = "Điểm F1"
    result = pd.DataFrame(rows, columns=["group_x", "value", "comment"])
    result["group_key"] = result.index.map(str)
    if topic == "errors":
        on_time, delayed = DELIVERY_CLASSES
        result["code"] = OUTCOMES
        result["actual"] = [on_time, on_time, delayed, delayed]
        result["predicted"] = [on_time, delayed, on_time, delayed]
        row_total = result.groupby("actual")["value"].transform("sum")
        result["row_share"] = result["value"] / row_total
        result["correct"] = result["code"].isin(("TN", "TP"))
    if topic in {"months", "sensitivity"}:
        result["recall"] = frame["recall"].to_numpy()
    if topic == "importance":
        std = frame["std_ap_decrease_ddof_0"].to_numpy()
        result["lower"], result["upper"] = result["value"] - std, result["value"] + std
    if topic == "what_if":
        result["lower"] = frame["p10_delta"].to_numpy() * 100
        result["upper"] = frame["p90_delta"].to_numpy() * 100
    return result, summary, axis


def timestamp_for_sample(order, anchor):
    monday = anchor - timedelta(days=anchor.weekday())
    day = monday + timedelta(days=5 * int(order[WEEKEND]))
    return day, time(int(order[HOUR]))


def calendar_inputs(day, hour, physical):
    if day is None or hour is None:
        raise InputError("Cần nhập ngày và giờ đặt hàng.")
    time_fields = temporal_features(pd.Series([datetime.combine(day, hour)])).iloc[0]
    return {**physical, HOUR: int(time_fields[HOUR]), WEEKEND: int(time_fields[WEEKEND])}


def sample_demo_order(pool, rng=None):
    rng = np.random.default_rng() if rng is None else rng
    return pool.iloc[int(rng.integers(len(pool)))].to_dict()
