"""Evidence-based Vietnamese interpretations of TASK 16's archived aggregates."""

from dataclasses import dataclass

from .ui_data import LABELS, selected_row
from .ui_locale import CSV_LABELS, group_label, number, percent


@dataclass(frozen=True)
class Insight:
    finding: str
    interpretation: str
    action: str
    kpis: tuple
    focus: str
    caution: str = ""
    comparison: tuple = ()


OPERATIONS = dict(zip(LABELS, (
    "đối chiếu giờ chốt đơn với ca soạn hàng và lịch lấy hàng",
    "đối chiếu số ca xử lý và lượt bàn giao giữa ngày thường và cuối tuần",
    "rà soát cam kết giao và điểm trung chuyển theo tuyến",
    "đối chiếu phí với gói dịch vụ và thời gian giao cam kết",
    "kiểm tra thời gian gom và đóng gói theo số dòng hàng",
    "kiểm tra cân thực tế và năng lực xử lý kiện nặng",
    "đối chiếu kích thước kiện và quy cách đóng gói theo tuyến",
), strict=True))


def points(delta):
    return f"{number(100 * delta, 2, signed=True)} điểm %"


def prediction_rate(frame):
    n = frame["n"].sum()
    return frame["flagged"].sum() / n if n else None


def label(row, fields):
    return " × ".join(f"{CSV_LABELS[field]} {group_label(row[key]).lower()}"
                      for key, field in zip(("group_x", "group_y"), fields))


def comparison_row(name, subset):
    return name, prediction_rate(subset), subset["n"].sum()


def group_insight(frame, fields, keys=()):
    selected = selected_row(frame, keys)
    average = prediction_rate(frame)
    eligible = frame.loc[frame["n"].ge(30)]
    pool = eligible if not eligible.empty else frame
    highlight = pool.loc[(pool["flagged"] - average * pool["n"]).idxmax()]
    row = selected if selected is not None else highlight
    n, flagged = row["n"], row["flagged"]
    value = flagged / n
    delta = value - average
    name = label(row, fields)
    low = n < 30
    steps = " và ".join(OPERATIONS[field] for field in fields)
    caution = []
    if low:
        caution.append("Nhóm dưới 30 đơn. Kết quả chỉ dùng để mô tả.")
    if selected is None:
        above_mask = eligible["flagged"].gt(average * eligible["n"])
        above, rest = eligible.loc[above_mask], eligible.loc[~above_mask]
        comparisons = [
            comparison_row("Nhóm trên trung bình (từ 30 đơn)", above),
            comparison_row("Nhóm bằng hoặc dưới trung bình (từ 30 đơn)", rest),
        ]
        rates = eligible["flagged"] / eligible["n"]
        finding = (f"{len(above)}/{len(eligible)} nhóm đủ mẫu có tỷ lệ cảnh báo trên trung bình. "
                   f"Tỷ lệ giữa các nhóm dao động từ {percent(rates.min())} đến {percent(rates.max())}."
                   if not eligible.empty else
                   "Cần thêm dữ liệu để so sánh xu hướng giữa các nhóm có ít nhất 30 đơn.")
        interpretation = (f"{name} chiếm {percent(n / frame['n'].sum())} số đơn và "
                          f"{percent(flagged / frame['flagged'].sum())} số cảnh báo toàn tập."
                          if not above.empty else "Chưa có nhóm đủ mẫu vượt tỷ lệ cảnh báo trung bình.")
        if not above.empty and not rest.empty:
            interpretation = (f"Hai cụm nhóm chênh {points(prediction_rate(above) - prediction_rate(rest))}. "
                              + interpretation)
    else:
        peers = frame.loc[frame["group_key"].ne(row["group_key"])]
        if len(fields) == 1:
            slices = [("Các nhóm còn lại", peers)]
        else:
            slices = [(f"Cùng nhóm {LABELS[field].lower()}, khác nhóm {LABELS[other].lower()}",
                       peers.loc[peers[key].eq(row[key])])
                      for key, field, other in zip(("group_x", "group_y"), fields, reversed(fields), strict=True)]
        local = [comparison_row(description, subset) for description, subset in slices]
        comparisons = [("Nhóm được chọn", value, n), *local]
        relation = "cao hơn" if delta > 0 else "thấp hơn" if delta < 0 else "bằng"
        finding = (f"{name} có {number(flagged)}/{number(n)} đơn được cảnh báo. "
                   f"Tỷ lệ {relation} trung bình toàn tập ({points(delta)}).")
        supported = [(description, value - predicted) for description, predicted, size in local if size >= 30]
        if any(0 < size < 30 for _, _, size in local):
            caution.append("Nhóm đối chiếu dưới 30 đơn chỉ dùng để mô tả.")
        interpretation = "Chưa đủ đơn trong các nhóm đối chiếu để diễn giải chênh lệch."
        if supported:
            interpretation = ". ".join(f"{description}: nhóm đã chọn chênh {points(gap)}"
                                       for description, gap in supported) + "."
            if len(supported) == 2 and supported[0][1] * supported[1][1] < 0:
                interpretation += " Chênh lệch đổi chiều khi thay nhóm đối chiếu."
    action = (f"Ưu tiên kiểm tra các đơn được cảnh báo ở nhóm này và {steps} trước khi xếp lịch xử lý."
              if delta > 0 else
              f"Duy trì theo dõi đơn gần hạn giao trong nhóm này và {steps} ở các kỳ tiếp theo.")
    if low:
        action = "Theo dõi thêm đơn trong nhóm và so lại với nhóm đối chiếu trước khi thay đổi cách vận hành."
    if row["imputed"]:
        caution.append(f"{number(row['imputed'])} đơn trong nhóm có giá trị được điền theo tập huấn luyện.")
    return Insight(
        finding, interpretation, action, (), str(highlight["group_key"]), " ".join(caution),
        (*comparisons, comparison_row("Trung bình toàn tập", frame)),
    )


def model_insight(topic, source, chart, keys=()):
    selected = selected_row(chart, keys)
    focus = FOCUS[topic](chart)
    point = chart.iloc[focus] if selected is None else selected
    index = int(point["group_key"])
    finding, interpretation, action, kpis, caution = METHODS[topic](source, chart, index, selected is not None)
    return Insight(finding, interpretation, action, kpis, str(focus), caution)


def errors(source, chart, index, selected):
    r = source.loc[source.model_id.eq("LR-B")].iloc[0]
    cell = chart.iloc[index]
    if not selected:
        finding = f"Mô hình phát hiện {number(r.tp)} đơn trễ và bỏ sót {number(r.fn)} đơn trễ trên tập kiểm thử."
        interpretation = (f"{number(r.fn)}/{number(r.fn + r.tp)} đơn trễ bị bỏ sót. "
                          f"Trong {number(r.fp + r.tp)} cảnh báo có {number(r.fp)} cảnh báo nhầm.")
        action = "Xác minh trạng thái vận chuyển trước khi xử lý cảnh báo và chủ động rà soát đơn gần hạn dù chưa có cảnh báo."
    else:
        finding = f"{number(cell.value)} đơn thuộc ô {cell.code}. {cell.comment}"
        interpretation = ({
            "TN": f"Trong các đơn đúng hạn, mô hình bỏ qua đúng {percent(cell.row_share)}. Xem cùng tỷ lệ phát hiện đơn trễ để đánh giá khả năng sàng lọc.",
            "FP": f"Cảnh báo nhầm chiếm {percent(cell.row_share)} đơn đúng hạn và {percent(r.fp / (r.fp + r.tp))} số cảnh báo.",
            "FN": f"{percent(cell.row_share)} đơn thực tế giao trễ đã không được cảnh báo tại ngưỡng chính thức.",
            "TP": f"Mô hình phát hiện {percent(cell.row_share)} đơn trễ. Các đơn này chiếm {percent(r.precision)} số cảnh báo.",
        })[cell.code]
        action = ({
            "TN": "Giữ theo dõi thông thường cho đơn đúng tiến độ và kiểm tra định kỳ nhóm dự báo đúng hạn khi gần hạn giao.",
            "FP": "Xác nhận nhanh trạng thái vận chuyển trước khi liên hệ khách và theo dõi tải xử lý cảnh báo.",
            "FN": "Rà soát đơn gần hạn giao dù chưa có cảnh báo, ưu tiên đơn chưa có cập nhật từ đơn vị vận chuyển.",
            "TP": "Ưu tiên kiểm tra trạng thái của đơn được cảnh báo để kịp thông báo khi có dấu hiệu trễ.",
        })[cell.code]
    return finding, interpretation, action, (
        ("Tỷ lệ bỏ sót đơn trễ", percent(r.false_negative_rate)), ("Tỷ lệ cảnh báo nhầm trên đơn đúng hạn", percent(r.false_positive_rate)),
        ("Cảnh báo đúng", percent(r.precision)),
    ), ""


def months(source, chart, index, selected):
    rows = source.loc[source.model_id.eq("LR-B") & source.dimension.eq("month")].sort_values("bin").reset_index(drop=True)
    r = rows.iloc[index]
    peer_index = index - 1 if index else 1
    peer = rows.iloc[peer_index]
    month, other = chart.iloc[index].group_x, chart.iloc[peer_index].group_x.lower()
    gap = float(r.recall) - float(peer.recall)
    finding = f"{month} {'phát hiện ít đơn trễ hơn theo tỷ lệ' if gap < 0 else 'có tỷ lệ phát hiện đơn trễ cao hơn' if gap > 0 else 'có tỷ lệ phát hiện tương đương'} so với {other}."
    interpretation = (f"Tỷ lệ phát hiện thay đổi {points(gap)} và AP thay đổi "
                      f"{number(float(r.ap) - float(peer.ap), 5, signed=True)}. "
                      f"Trong {number(r.samples)} đơn có {number(r.late)} đơn trễ, tương ứng {percent(r.late_rate)} "
                      f"so với {percent(peer.late_rate)} ở kỳ đối chiếu.")
    action = "Theo dõi hằng tháng đồng thời tỷ lệ phát hiện và AP. Khi hai chỉ số chuyển động khác nhau, rà soát riêng xếp hạng và khâu xử lý cảnh báo."
    return finding, interpretation, action, (
        ("AP", number(float(r.ap), 5)), ("Tỷ lệ phát hiện đơn trễ", percent(float(r.recall))),
        ("So với kỳ đối chiếu", points(gap)),
    ), "Tháng đầu và tháng cuối chỉ gồm các ngày thuộc tập kiểm thử đã lưu."


def importance(source, chart, index, selected):
    r = source.iloc[index]
    top = source.drop(index=source.index[index]).sort_values("mean_ap_decrease", ascending=False).iloc[0]
    loss = r.mean_ap_decrease
    outcome = "làm AP giảm" if loss > 0 else "làm AP tăng nhẹ" if loss < 0 else "không làm AP thay đổi"
    finding = f"Hoán vị {LABELS[r.feature].lower()} {outcome} trung bình trên tập xác thực."
    interpretation = (f"Mức giảm AP chênh {number(loss - top.mean_ap_decrease, 5, signed=True)} so với "
                      f"{LABELS[top.feature].lower()}. Độ lệch chuẩn ghi nhận biến động qua {r.repeats} lượt. "
                      "Hoán vị riêng một biến có thể phá vỡ tương quan với các biến còn lại.")
    step = OPERATIONS[r.feature]
    action = (f"Ưu tiên kiểm tra chất lượng dữ liệu cho biến này và {step}." if loss > 0 else
              f"Kiểm tra các biến liên quan trước khi cân nhắc đơn giản hóa đầu vào và {step}.")
    return finding, interpretation, action, (
        ("Mức giảm AP", number(loss, 5, signed=True)), ("Độ lệch chuẩn", number(r.std_ap_decrease_ddof_0, 5)),
        ("AP trước hoán vị", number(r.baseline_ap, 5)),
    ), ""


ABLATION_ACTIONS = {
    "AB-01": "kiểm tra độ đầy đủ của cả ba nhóm dữ liệu trước khi dùng điểm rủi ro",
    "AB-02": "kiểm tra múi giờ, giờ đặt và cờ cuối tuần ở hệ thống tiếp nhận đơn",
    "AB-03": "kiểm tra dữ liệu tuyến, địa chỉ và phí trước khi dùng điểm cho các đơn khác vùng",
    "AB-04": "kiểm tra số dòng hàng, cân nặng và thể tích tại bước đóng gói",
    "AB-05": "đo tỷ lệ thiếu dữ liệu vận chuyển và hàng hóa trước khi cân nhắc một quy trình dự báo chỉ có thông tin thời gian",
}


def ablation(source, chart, index, selected):
    r = source.iloc[index]
    full = source.loc[source.ablation.eq("AB-01")].iloc[0]
    peer = source.iloc[chart.value.idxmin()] if r.ablation == "AB-01" else full
    peer_name = chart.iloc[source.index.get_loc(peer.name)].group_x.lower()
    finding = (f"Cấu hình {chart.iloc[index].group_x.lower()} đạt AP {number(r.ap, 5)} với {r.features} đặc trưng."
               if selected else "Nhóm bị loại ở kịch bản tô đậm làm AP giảm nhiều nhất trong các cấu hình đã thử.")
    interpretation = (f"AP chênh {number(r.ap - peer.ap, 5, signed=True)} so với cấu hình {peer_name} "
                      f"trên cùng tập xác thực. Kết quả phản ánh đóng góp cho mô hình trong thiết kế ablation đã lưu.")
    return finding, interpretation, f"Nên {ABLATION_ACTIONS[r.ablation]}.", (
        ("AP xác thực", number(r.ap, 5)), ("Chênh AP so với tập B", number(r.delta_ap_vs_full, 5, signed=True)),
        ("Số đặc trưng", number(r.features)),
    ), ""


WHAT_IF_ACTIONS = {
    "distance": "kiểm tra tọa độ và cam kết thời gian theo tuyến với đơn vị vận chuyển",
    "freight": "đối chiếu gói giao hàng đứng sau các mức phí đang quan sát",
    "transport": "rà soát cùng lúc tuyến và gói vận chuyển trước khi dùng điểm để xếp ưu tiên",
    "basket_and_freight": "rà soát chi phí vận chuyển cùng quy cách đóng gói của các giỏ hàng tương tự",
    "hour": "đối chiếu giờ đặt với giờ chốt đơn và lịch lấy hàng",
    "weekday_weekend": "đối chiếu lịch bàn giao cuối tuần với ngày thường",
}


def what_if(source, chart, index, selected):
    r = source.iloc[index]
    other = source.loc[source.scenario.eq(r.scenario) & source.direction.ne(r.direction)]
    direction = "tăng" if r.median_delta > 0 else "giảm" if r.median_delta < 0 else "giữ nguyên"
    finding = f"Ở kịch bản {chart.iloc[index].group_x.lower()}, điểm rủi ro trung vị {direction}."
    if not selected:
        finding += " Đây là kịch bản dịch chuyển trung vị mạnh nhất theo độ lớn."
    interpretation = (f"80% trung tâm mức thay đổi nằm từ {points(r.p10_delta)} đến {points(r.p90_delta)} "
                      f"trên {number(r.matched)}/{number(r.eligible)} cặp ghép được.")
    if not other.empty:
        interpretation += f" Kịch bản chiều ngược lại có trung vị {points(other.iloc[0].median_delta)} trên các cặp được ghép riêng."
    return finding, interpretation, f"Nên {WHAT_IF_ACTIONS[r.scenario]}. Dùng kết quả để kiểm tra độ nhạy của điểm mô hình.", (
        ("Dịch chuyển trung vị", points(r.median_delta)), ("Tỷ lệ ghép được", percent(r.match_rate)),
        ("Số cặp ghép", number(r.matched)),
    ), "Thay đổi đầu vào trong mô phỏng chỉ phản ánh phản ứng của mô hình. Hiệu quả can thiệp thực tế chưa được đo."


def sensitivity(source, chart, index, selected):
    rows = source.loc[source.model_id.eq("LR-B")].sort_values("threshold")
    locked = rows.loc[rows.scenario.eq("locked")].iloc[0]
    r = rows.iloc[index]
    peer = locked if r.scenario != "locked" else rows.iloc[(rows.threshold - locked.threshold * 0.8).abs().argmin()]
    finding = (f"Ngưỡng {number(r.threshold, 5)} tạo {number(r.fp + r.tp)} cảnh báo trong tập xác thực."
               if selected else f"Kịch bản có F1 cao nhất trong bảng đã lưu tạo {number(r.fp + r.tp)} cảnh báo.")
    interpretation = (f"So với ngưỡng {number(peer.threshold, 5)}, kịch bản này có "
                      f"{number(r.fp - peer.fp, signed=True)} cảnh báo nhầm và {number(r.fn - peer.fn, signed=True)} đơn trễ bị bỏ sót. "
                      "Quy mô hàng đợi cần được cân nhắc cùng số đơn trễ phát hiện được.")
    return finding, interpretation, "Ước tính số cảnh báo đội vận hành có thể xử lý mỗi ca và theo dõi đơn gần hạn giao theo ngưỡng chính thức.", (
        ("Điểm F1", number(r.f1, 4)), ("Cảnh báo nhầm", number(r.fp)), ("Đơn trễ bỏ sót", number(r.fn)),
    ), "Kịch bản đối chiếu thuộc tập xác thực. Dự báo sử dụng ngưỡng chính thức đã khóa."


FOCUS = {
    "errors": lambda chart: 2,
    "months": lambda chart: len(chart) - 1,
    "importance": lambda chart: chart.value.idxmax(),
    "ablation": lambda chart: chart.value.idxmin(),
    "what_if": lambda chart: chart.value.abs().idxmax(),
    "sensitivity": lambda chart: chart.value.idxmax(),
}

METHODS = {"errors": errors, "months": months, "importance": importance,
           "ablation": ablation, "what_if": what_if, "sensitivity": sensitivity}
