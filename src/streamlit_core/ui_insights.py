"""Plain-language conclusions from the saved dashboard aggregates."""

from dataclasses import dataclass
from math import isclose

from src.feature_engineering.features import DISTANCE, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND

from .ui_data import LABELS, selected_row
from .ui_locale import group_label


@dataclass(frozen=True)
class Insight:
    observation: str
    action: str
    focus: str


GROUP_COLUMNS = ("group_x", "group_y", "group_z")
ORDER_GROUPS = {
    WEEKEND: "đặt vào {value}",
    DISTANCE: "đi quãng đường {value} km",
    FREIGHT: "có phí vận chuyển {value} BRL",
    ITEM_COUNT: "có {value} dòng mặt hàng",
    WEIGHT: "có kiện nặng {value} g",
    VOLUME: "có kiện với thể tích {value} cm³",
}
CHECKS = {
    HOUR: "lịch soạn hàng và bàn giao",
    WEEKEND: "lịch lấy hàng ngày thường và cuối tuần",
    DISTANCE: "chặng hiện tại của đơn",
    FREIGHT: "thời gian giao mà gói vận chuyển cam kết",
    ITEM_COUNT: "tình trạng gom đủ mặt hàng",
    WEIGHT: "mức cân mà hãng chấp nhận",
    VOLUME: "giới hạn kích thước kiện của gói vận chuyển",
}
ORDERED_LEVELS = {
    HOUR: ("đặt sớm hơn", "đặt muộn hơn"),
    DISTANCE: ("đi quãng đường ngắn hơn", "đi quãng đường dài hơn"),
    FREIGHT: ("có phí vận chuyển thấp hơn", "có phí vận chuyển cao hơn"),
    ITEM_COUNT: ("có ít dòng mặt hàng hơn", "có nhiều dòng mặt hàng hơn"),
    WEIGHT: ("có kiện nhẹ hơn", "có kiện nặng hơn"),
    VOLUME: ("có kiện thể tích nhỏ hơn", "có kiện thể tích lớn hơn"),
}


def prediction_rate(frame):
    n = frame["n"].sum()
    return frame["flagged"].sum() / n if n else None


def describe_group(row, dimensions):
    parts = []
    for column, field in dimensions:
        level = row[column]
        if level == "Thiếu":
            parts.append(f"thiếu thông tin về {LABELS[field].lower()}")
        elif field == HOUR:
            hour = int(level.split(":", 1)[0])
            end = f"đến trước {hour + 1:02d}:00" if hour < 23 else "đến hết ngày"
            parts.append(f"đặt từ {level} {end}")
        else:
            parts.append(ORDER_GROUPS[field].format(value=group_label(level).lower()))
    return " và ".join(parts)


def level_position(value):
    if value.startswith("≤"):
        return float("-inf")
    if value.startswith("("):
        return float(value[1:].split(",", 1)[0])
    if ":" in value:
        hour, minute = value.split(":", 1)
        return int(hour) * 60 + int(minute)
    return None


def relative_rate(value, reference):
    if isclose(value, reference, abs_tol=1e-12):
        return "tương đương"
    return "cao hơn" if value > reference else "thấp hơn"


def peer_levels(frame, row, column, field):
    """Group comparable bins by which side of the selected level they fall on."""
    if field in ORDERED_LEVELS and (position := level_position(row[column])) is not None:
        positions = frame[column].map(level_position)
        lower, upper = ORDERED_LEVELS[field]
        return [(lower, frame.loc[positions.lt(position)]),
                (upper, frame.loc[positions.gt(position)]),
                (f"thiếu thông tin về {LABELS[field].lower()}", frame.loc[positions.isna()])]

    return [(describe_group({column: level}, ((column, field),)), group)
            for level, group in frame.groupby(column, sort=False)]


def comparison_sentences(peers, row, dimensions, value):
    """Keep all but one selected level fixed and report each comparison in order."""
    sentences = []
    # Report the second factor first so the first selected factor is held fixed first.
    for column, field in reversed(dimensions):
        fixed = [(key, name) for key, name in dimensions if key != column]
        matching = peers.loc[peers[column].ne(row[column])]
        for key, _ in fixed:
            matching = matching.loc[matching[key].eq(row[key])]
        comparisons = {}
        sparse = []
        for label, orders in peer_levels(matching, row, column, field):
            count = orders["n"].sum()
            if count >= 30:
                relation = relative_rate(value, prediction_rate(orders))
                comparisons.setdefault(relation, []).append(label)
            elif count:
                sparse.append(label)
        parts = [f"{relation} mức của các đơn {' hoặc '.join(labels)}" for relation, labels in comparisons.items()]
        common = " và ".join(LABELS[name].lower() for _, name in fixed)
        prefix = f"Với các đơn cùng nhóm {common}, tỷ lệ của nhóm này" if fixed else "So với các nhóm khác, tỷ lệ của nhóm này"
        if parts:
            sentences.append(f"{prefix} {' và '.join(parts)}.")
        if sparse:
            context = f" cùng nhóm {common}" if fixed else ""
            sentences.append(f"Có ít đơn{context} {' hoặc '.join(sparse)} để so sánh.")
        if fixed and matching.empty:
            sentences.append(f"Chưa có đơn cùng nhóm {common} ở các mức {LABELS[field].lower()} khác để so sánh.")
    return sentences


def group_insight(frame, fields, keys=()):
    dimensions = tuple(zip(GROUP_COLUMNS[:len(fields)], fields, strict=True))
    average = prediction_rate(frame)
    eligible = frame.loc[frame["n"].ge(30)]
    pool = eligible if not eligible.empty else frame
    highlight = pool.loc[(pool["flagged"] - average * pool["n"]).idxmax()]
    selected = selected_row(frame, keys)
    row = highlight if selected is None else selected
    focus = str(highlight["group_key"])
    group = describe_group(row, dimensions)
    value = row["flagged"] / row["n"]
    overall = relative_rate(value, average)
    observation = f"Nhóm đơn {group} có tỷ lệ dự báo giao trễ {overall} mức trung bình chung."
    peers = frame.loc[frame["group_key"].ne(row["group_key"])]
    observation = " ".join((observation, *comparison_sentences(peers, row, dimensions, value)))
    if row["n"] < 30:
        observation += " Nhóm này có ít đơn nên chênh lệch chỉ dùng để tham khảo."
    if row["imputed"]:
        observation += " Một số đơn có dữ liệu được điền thay cho thông tin còn thiếu."

    check_items = [CHECKS[field] for field in fields]
    checks = " và ".join((", ".join(check_items[:-1]), check_items[-1])) if len(check_items) > 1 else check_items[0]
    if overall == "cao hơn" and row["n"] >= 30:
        action = f"Ưu tiên các đơn sắp đến hạn trong nhóm này và kiểm tra {checks}."
    else:
        action = f"Theo dõi theo lịch bình thường. Nếu đơn sắp đến hạn mà chưa có cập nhật, kiểm tra {checks}."
    return Insight(observation, action, focus)
