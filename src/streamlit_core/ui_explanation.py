"""Presentation of per-order contributions from the locked predictor."""

from dataclasses import dataclass

from src.feature_engineering.features import DISTANCE, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND
from .inputs import FIELDS
from .ui_locale import CSV_LABELS, PREDICTION_LABELS, number

INCREASE_COLOR = "#b34f2e"
DECREASE_COLOR = "#177154"
NEUTRAL_COLOR = "#83978e"
DIRECTION_LABELS = {"tăng": "Tăng điểm rủi ro", "giảm": "Giảm điểm rủi ro", "bằng 0": "Không đổi"}

CHECKS = {
    HOUR: "Đối chiếu đơn đặt lúc {value} với giờ chốt đơn và lịch lấy hàng.",
    WEEKEND: "Đơn đặt vào {value}. Xác nhận lịch bàn giao của kho và đơn vị vận chuyển trong ngày đó.",
    DISTANCE: "Với khoảng cách {value} km, xác nhận tuyến và thời gian vận chuyển dự kiến với đơn vị giao hàng.",
    FREIGHT: "Kiểm tra gói dịch vụ ghi trên đơn với mức phí {value} BRL và đối chiếu thời gian giao cam kết.",
    ITEM_COUNT: "Kiểm tra tình trạng soạn của {value} dòng mặt hàng và xác nhận tất cả sẵn sàng trước giờ bàn giao.",
    WEIGHT: "Đối chiếu trọng lượng {value} g với giới hạn kiện của dịch vụ vận chuyển đã chọn.",
    VOLUME: "Đối chiếu thể tích {value} cm³ và kích thước kiện thực tế với quy cách tiếp nhận của dịch vụ đã chọn.",
}


@dataclass(frozen=True)
class OrderExplanation:
    increases: tuple[str, ...]
    decreases: tuple[str, ...]
    classification: str
    action: str
    other_imputed: tuple[str, ...]


def fitted_medians(preprocessor):
    """Read fitted imputer values in original units for display."""
    scaled = preprocessor.named_transformers_["numeric_scaled"].named_steps["impute"]
    unscaled = preprocessor.named_transformers_["unscaled"]
    return dict(zip([*scaled.feature_names_in_, *unscaled.feature_names_in_],
                    [*scaled.statistics_, *unscaled.statistics_], strict=True))


def feature_value(field, value):
    if field == HOUR:
        return f"{int(value):02d} giờ"
    if field == WEEKEND:
        return "Cuối tuần" if value else "Ngày thường"
    return number(value, 0 if FIELDS[field].integer else 2)


def follow_up(flagged, increases, order):
    if not flagged:
        return "Theo dõi tiến độ theo lịch giao đã cam kết."
    missing = increases.loc[increases["imputed"], "feature"]
    observed = increases.loc[~increases["imputed"], "feature"]
    if observed.empty:
        if missing.empty:
            return "Kiểm tra trạng thái xử lý và thời điểm bàn giao để xác định đơn có cần theo dõi sát hơn."
        names = ", ".join(CSV_LABELS[field].lower() for field in missing)
        return f"Xác minh {names} thực tế của đơn rồi chạy lại dự báo với số liệu đã xác nhận."

    field = observed.iloc[0]
    value = order[field]
    if field == ITEM_COUNT and value == 1:
        action = "Đơn có 1 dòng mặt hàng. Kiểm tra dòng hàng đã sẵn sàng đóng gói trước giờ bàn giao."
    elif field == DISTANCE and value == 0:
        action = "Khoảng cách ghi nhận là 0 km. Đối chiếu địa chỉ nhận và điểm xuất hàng trước khi xác nhận tuyến."
    else:
        action = CHECKS[field].format(value=feature_value(field, value).lower())
    if not missing.empty:
        names = ", ".join(CSV_LABELS[name].lower() for name in missing)
        action += f" Bổ sung {names} thực tế để kiểm tra lại điểm."
    return action


def order_explanation(contributions, order, medians):
    ranked = contributions.assign(magnitude=contributions["log_odds_contribution"].abs()).sort_values(
        "magnitude", ascending=False, kind="stable")
    prominent = ranked.loc[ranked["magnitude"].ge(max(.005, ranked["magnitude"].max() * .04))]
    increases = prominent.loc[prominent["log_odds_contribution"].gt(0)].head(2)
    decreases = prominent.loc[prominent["log_odds_contribution"].lt(0)].head(2)

    def describe(rows, direction=None):
        entries = []
        for i, entry in enumerate(rows.itertuples()):
            value = feature_value(entry.feature, medians[entry.feature] if entry.imputed else order[entry.feature])
            if entry.imputed:
                value = f"thiếu, dùng trung vị {value}"
            strength = f" — mức {direction} lớn nhất" if direction and i == 0 else ""
            entries.append(f"{CSV_LABELS[entry.feature]}: {value}{strength}")
        return tuple(entries)

    score, threshold = order["risk_score"], order["official_threshold"]
    score_view, threshold_view = number(score, 8), number(threshold, 8)
    if score_view == threshold_view and score != threshold:
        score_view, threshold_view = (format(value, ".17g").replace(".", ",") for value in (score, threshold))
    flagged = bool(order["flagged_at_official_threshold"])
    comparison = "bằng" if score == threshold else "cao hơn" if flagged else "thấp hơn"
    classification = (f"Điểm rủi ro {score_view} {comparison} ngưỡng {threshold_view}, "
                      f"nên mô hình xếp đơn là “{PREDICTION_LABELS[flagged]}”.")
    net = ranked["log_odds_contribution"].sum()
    if abs(net) >= .005:
        movement = "tăng" if net > 0 else "giảm"
        classification += f" Xét chung, các đặc trưng làm {movement} điểm so với mức nền của mô hình."
    else:
        classification += " Xét chung, điểm thay đổi rất ít so với mức nền của mô hình."
    classification += " Đóng góp mô tả cách mô hình chấm điểm. Nguyên nhân giao trễ cần căn cứ vào dữ liệu vận chuyển thực tế."
    mentioned = set(increases["feature"]) | set(decreases["feature"])
    other_missing = ranked.loc[ranked["imputed"] & ~ranked["feature"].isin(mentioned)]
    return OrderExplanation(describe(increases, "tăng"), describe(decreases, "giảm"), classification,
                            follow_up(flagged, increases, order), describe(other_missing))
