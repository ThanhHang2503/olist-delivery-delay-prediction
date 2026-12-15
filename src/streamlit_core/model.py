"""Score local input only using the verified LR-B-before model and preprocessing."""

import hashlib
import io
import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.utils.validation import check_is_fitted

from src.experimental_design.logistic_explanation import explain_log_odds
from src.feature_engineering.features import CANDIDATES
from .inputs import InputError, parse_csv, validate_orders

SELECTION_SHA256 = "04d66d951d71f26843e9d98fc50bf5ef8bafc8e75e177288ede9ff964d6a2ab6"
MODEL_ID = "LR-B-before"
RISK_NOTICE = "Điểm rủi ro của mô hình. Score chưa được calibration thành xác suất giao trễ thực tế."
SNAPSHOT_NOTICE = ("Set B dùng dữ liệu có điều kiện tại lúc đặt hàng (2 CONFIRMED, 3 ASSUMED, 2 UNKNOWN). "
                   "Kết quả nghiên cứu dựa trên dữ liệu Olist Brazil lịch sử và có giới hạn tổng quát hóa.")


class ArtifactError(ValueError):
    """The inference or research artifact failed verification."""


def verified_bytes(root, file, sha256, size=None):
    path = (root / file).resolve()
    if not path.is_relative_to(root):
        raise ArtifactError("Đường dẫn artifact nằm ngoài workspace.")
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ArtifactError(f"Không đọc được artifact {Path(file).name}.") from exc
    if hashlib.sha256(raw).hexdigest() != sha256 or size is not None and len(raw) != size:
        raise ArtifactError(f"SHA-256 hoặc kích thước artifact {Path(file).name} không khớp.")
    return raw


@dataclass(frozen=True)
class Prediction:
    scores: pd.DataFrame
    explanation: pd.DataFrame | None = None
    intercept: float | None = None

    def as_csv(self):
        return self.scores.to_csv(index=False, lineterminator="\n").encode("utf-8")


@dataclass(frozen=True)
class Predictor:
    pipeline: Pipeline
    threshold: float

    def _scores(self, inputs):
        log_odds = self.pipeline.decision_function(inputs)
        if not np.isfinite(log_odds).all():
            raise InputError("Đầu vào tạo giá trị vượt miền tính toán của pipeline.")
        score = self.pipeline.predict_proba(inputs)[:, 1]
        table = inputs.copy()
        table.insert(0, "row_number", range(1, len(table) + 1))
        table["risk_score"] = score
        table["flagged_at_official_threshold"] = score >= self.threshold
        table["official_threshold"] = self.threshold
        return table

    def predict_one(self, order):
        inputs = validate_orders(pd.DataFrame([dict(order)]))
        scores = self._scores(inputs)
        try:
            result = explain_log_odds(self.pipeline, inputs)
        except ValueError as exc:
            raise InputError("Không thể tái tạo giải thích ổn định cho các giá trị đầu vào này.") from exc
        detail = pd.DataFrame({
            "feature": result.contributions.columns,
            "log_odds_contribution": result.contributions.iloc[0].to_numpy(),
            "imputed": inputs.isna().iloc[0].reindex(result.contributions.columns).to_numpy(),
        })
        magnitude = detail["log_odds_contribution"]
        detail["direction"] = np.select([magnitude.gt(0), magnitude.lt(0)], ["tăng", "giảm"], default="bằng 0")
        return Prediction(scores, detail, result.intercept)

    def predict_csv(self, payload):
        return Prediction(self._scores(validate_orders(parse_csv(payload))))

    def predict_rows(self, orders):
        return Prediction(self._scores(validate_orders(pd.DataFrame(orders, dtype=object))))


def load_predictor(root):
    root = Path(root).resolve()
    selection = json.loads(verified_bytes(root, "model_selection_manifest.json", SELECTION_SHA256))
    record = selection["configurations"]["LR-B"]
    if (selection["status"] != "LOCKED" or selection["main_model_id"] != "LR-B"
            or record["status"] != "LOCKED" or record["source_candidate_id"] != MODEL_ID
            or record["algorithm"] != "logistic" or tuple(record["features"]) != CANDIDATES):
        raise ArtifactError("Selection Manifest không khai báo LR-B-before cho Feature Contract đã khóa.")
    refs = record["artifacts"]
    raw = {role: verified_bytes(root, ref["file"], ref["sha256"], ref["bytes"]) for role, ref in refs.items()}
    threshold = json.loads(raw["threshold"])
    cut = threshold["threshold"]
    if (type(cut) not in (int, float) or not 0 < cut < 1 or cut != record["official_threshold"]
            or threshold["model_id"] != "LR-B" or threshold["comparison_operator"] != ">="
            or threshold["selection_partition"] != "effective_validation"
            or threshold["model_sha256"] != refs["model"]["sha256"]
            or threshold["preprocessing_sha256"] != refs["preprocessing"]["sha256"]):
        raise ArtifactError("Ngưỡng chính thức không khớp model và preprocessing đã khóa.")
    prep = joblib.load(io.BytesIO(raw["preprocessing"]))
    model = joblib.load(io.BytesIO(raw["model"]))
    if not isinstance(prep, ColumnTransformer) or not isinstance(model, LogisticRegression):
        raise ArtifactError("Artifact không có kiểu preprocessing và mô hình Logistic Regression đã duyệt.")
    check_is_fitted(prep)
    check_is_fitted(model)
    if (tuple(prep.feature_names_in_) != CANDIDATES or not np.array_equal(model.classes_, [0, 1])
            or model.get_params() != record["hyperparameters"]):
        raise ArtifactError("Cột hoặc tham số runtime khác mô hình đã khóa.")
    return Predictor(Pipeline([("preprocess", prep), ("model", model)]), cut)
