"""Three-page local Streamlit interface for the approved TASK 15 core."""

from datetime import date
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.feature_engineering.features import CANDIDATES, CONFIRMED
from src.streamlit_core.inputs import FIELDS, InputError
from src.streamlit_core.model import ArtifactError, load_predictor
from src.streamlit_core.ui_data import (
    DELIVERY_CLASSES, GROUPS, LABELS, METRICS, MODELS, POOL, TABLES, TOPICS, calendar_inputs,
    choose_groups, model_comparison, read_manifest, read_table, sample_training_order,
    timestamp_for_sample, topic_data,
)
from src.streamlit_core.ui_insights import group_insight, model_insight, prediction_rate
from src.streamlit_core.ui_explanation import (
    DECREASE_COLOR, DIRECTION_LABELS, INCREASE_COLOR, NEUTRAL_COLOR, fitted_medians, order_explanation,
)
from src.streamlit_core.ui_locale import (
    CSV_LABELS, OUTPUT_LABELS, PREDICTION_LABELS, WEEKDAYS, check_missing_physical, decimal_input, excel_csv, group_label, normalize_csv,
    number, parse_calendar, percent, prediction_export, prediction_presentation, user_error,
)

ROOT = Path(__file__).resolve().parent
TEAL = "#176455"
MINT = "#87bda8"
RUST = "#a96045"
PHYSICAL = tuple(name for name in CANDIDATES if name not in CONFIRMED)
PARTITIONS = {"validation": "Xác thực", "test": "Kiểm thử"}
AXIS_NUMBER = "replace(replace(replace(datum.label, ',', '_'), '.', ','), '_', '.')"
OUTCOME_STYLES = {
    PREDICTION_LABELS[False]: "color:#146044;background-color:#e8f5ee;font-weight:700",
    PREDICTION_LABELS[True]: "color:#a22732;background-color:#fbeded;font-weight:700",
}


def context():
    try:
        return read_manifest(ROOT)
    except (OSError, ValueError) as exc:
        raise ArtifactError("Thiếu manifest dữ liệu giao diện. Xem hướng dẫn chuẩn bị local.") from exc


def download(label, frame, name):
    st.download_button(label, excel_csv(frame, {}),
                       file_name=name, mime="text/csv", icon=":material/download:", on_click="ignore")


def page_heading(title, caption):
    st.html(f'<header class="olist-title"><h1>{title}</h1><p>{caption}</p></header>')


def chart_style(chart):
    return chart.configure(
        font="Segoe UI", background="transparent", padding=4,
    ).configure_axis(
        gridColor="#e6eee7", domainColor="#aebfb4", tickColor="#aebfb4",
        labelColor="#36524a", titleColor="#274139", labelFontSize=11, titleFontSize=11,
        labelPadding=6, titlePadding=10,
    ).configure_legend(
        labelColor="#36524a", titleColor="#274139", labelFontSize=11,
        symbolSize=75, padding=3,
    ).configure_view(stroke=None)


def site_navigation(pages, active_page):
    with st.sidebar:
        st.html('<div class="olist-brand"><span class="olist-symbol" aria-hidden="true">'
                '<i></i><i></i><i></i></span>Olist Analytics</div>')
        with st.container(key="olist_nav"):
            for index, page in enumerate(pages):
                active = page.url_path == active_page.url_path
                with st.container(key="olist_active" if active else f"olist_nav_{index}"):
                    st.page_link(page, label=page.title, icon=page.icon, width="stretch")


def overview():
    manifest = context()
    cohort = manifest["cohort"]
    all_b = model_comparison(ROOT, manifest, "B").set_index("model_id")
    all_a = model_comparison(ROOT, manifest, "A").set_index("model_id")
    main, control, baseline = all_b.loc["LR-B"], all_a.loc["LR-A"], all_b.loc["BASELINE"]
    st.html(
        '<header class="olist-title olist-intro"><span class="olist-route" aria-hidden="true"></span>'
        '<h1>Dự báo giao hàng trễ</h1>'
        '<p>Đề tài so sánh các mô hình học máy dự báo nguy cơ giao trễ khi tiếp nhận đơn hàng. '
        'Mục tiêu là phát hiện sớm đơn có nguy cơ và đánh giá hiệu suất trên dữ liệu ở giai đoạn sau.</p>'
        '<p class="olist-source"><strong>Nguồn dữ liệu</strong> · '
        'Brazilian E-Commerce Public Dataset by Olist (Kaggle, phiên bản 2)</p></header>'
    )
    with st.container(key="overview_kpis"):
        for column, (label, value) in zip(st.columns([1, 1, 1, 1.35]), [
            ("Đơn hàng nghiên cứu", number(cohort["orders"])),
            ("Thuật toán thực nghiệm", cohort["algorithms"]),
            ("Đặc trưng đầu vào", cohort["features"]),
            ("Mô hình chính", main.algorithm),
        ], strict=True):
            column.metric(label, value)
    with st.container(border=True, key="model_comparison"):
        st.subheader("Hiệu suất mô hình")
        a, b = st.columns(2)
        feature_set = a.segmented_control("Tập đặc trưng", ["A", "B"], default="B", required=True)
        metric = b.selectbox("Chỉ số đánh giá", METRICS, format_func=METRICS.__getitem__)
        st.html('<div class="olist-feature-guide">'
                '<div><strong>Tập A · 2 đặc trưng:</strong> giờ đặt và cờ cuối tuần.</div>'
                '<div><strong>Tập B · 7 đặc trưng:</strong> giữ 2 biến của tập A và thêm khoảng cách, '
                'phí vận chuyển, số dòng mặt hàng, trọng lượng và thể tích.</div></div>')
        summary = (all_a if feature_set == "A" else all_b).reset_index()
        chart_data = summary[["algorithm", f"validation_{metric}", f"test_{metric}"]].melt(
            id_vars="algorithm", var_name="partition", value_name="value")
        chart_data["partition"] = chart_data["partition"].map({f"{key}_{metric}": label for key, label in PARTITIONS.items()})
        chart_data["value_view"] = chart_data["value"].map(lambda value: number(value, 5))
        chart = alt.Chart(chart_data).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("algorithm:N", title=None, sort=list(MODELS.values()), axis=alt.Axis(labelAngle=0, labelLimit=165)),
            xOffset=alt.XOffset("partition:N", sort=list(PARTITIONS.values())),
            y=alt.Y("value:Q", title=METRICS[metric], axis=alt.Axis(labelExpr=AXIS_NUMBER)),
            color=alt.Color("partition:N", title=None, sort=list(PARTITIONS.values()),
                            scale=alt.Scale(domain=list(PARTITIONS.values()), range=[TEAL, MINT]),
                            legend=alt.Legend(orient="top", direction="horizontal")),
            tooltip=[alt.Tooltip("algorithm:N", title="Thuật toán"), alt.Tooltip("partition:N", title="Tập"),
                     alt.Tooltip("value_view:N", title=METRICS[metric])],
        ).properties(height=275)
        st.altair_chart(chart_style(chart), width="stretch", theme=None)
        with st.expander("Kết quả chi tiết và thời gian xử lý"):
            measures = ["candidate_id", "threshold", *(f"{part}_{key}" for key in METRICS for part in ("validation", "test")),
                        "training_seconds_saved", "seconds", "seconds_per_order", "model_bytes"]
            detail = summary[measures]
            headers = {"candidate_id": "Mô hình đã khóa", "threshold": "Ngưỡng", "training_seconds_saved": "Huấn luyện đã lưu (giây)",
                       "seconds": "Dự báo 14.471 đơn (giây)", "seconds_per_order": "Dự báo mỗi đơn (giây)",
                       "model_bytes": "Dung lượng mô hình (byte)"}
            headers.update({f"{part}_{key}": f"{PARTITIONS[part]} · {label}" for key, label in METRICS.items()
                            for part in ("validation", "test")})
            detail = detail.rename(columns=headers)
            download_slot = st.columns([5, 1])[1]
            with download_slot:
                download("Tải CSV", detail, f"model_results_set_{feature_set}.csv")
            view = detail.copy()
            for key in measures[1:]:
                places = 0 if key == "model_bytes" else 9 if key == "seconds_per_order" else 5
                view[headers[key]] = view[headers[key]].map(lambda value: number(value, places))
            st.dataframe(view, hide_index=True)
    with st.container(key="research_conclusion"):
        st.markdown(f"**LR-B-before** đạt AP **{number(main.validation_ap, 5)}** trên tập xác thực và giảm "
                    f"**{percent(abs(main.relative_ap_test_vs_validation))}** trên tập kiểm thử.")
    with st.expander("Vì sao chọn LR-B-before?"):
        st.write(f"Trên tập xác thực đủ điều kiện, AP của mô hình chính vượt mốc đối chiếu ({number(baseline.validation_ap, 5)}) "
                 f"và mô hình đối chứng tập A ({number(control.validation_ap, 5)}). Trên tập kiểm thử, AP là "
                 f"{number(main.test_ap, 5)}, thấp hơn cả hai đối chứng.")


def ordered_bins(values):
    def lower_bound(label):
        if label in ("Ngày thường", "Cuối tuần"):
            return -2 if label == "Ngày thường" else -1
        if label.startswith("≤"):
            return float("-inf")
        if label.startswith("("):
            return float(label.split(",", 1)[0][1:])
        if ":" in label:
            return int(label.split(":", 1)[0])
        return float("inf")

    return sorted(values.unique(), key=lower_bound)


def chart_selection():
    return alt.selection_point(name="nhom", fields=["group_key"], on="click", clear="dblclick",
                               toggle=False, empty=False)


def group_chart(frame, fields, selection, focus):
    axes = dict(zip(("group_x", "group_y"), fields))
    order = {key: [group_label(value) for value in ordered_bins(frame[key])] for key in axes}
    position = max(axes, key=lambda key: len(order[key]))
    series = next((key for key in axes if key != position), None)
    tooltip = [alt.Tooltip(f"{key}_view:N", title=CSV_LABELS[field]) for key, field in axes.items()]
    tooltip.extend([alt.Tooltip("n_view:N", title="Số đơn"), alt.Tooltip("flagged_view:N", title="Đơn được cảnh báo"),
                    alt.Tooltip("prediction_view:N", title="Tỷ lệ dự báo giao trễ")])
    aligned = alt.Chart(frame).encode(
        x=alt.X(f"{position}_view:N", title=CSV_LABELS[axes[position]], sort=order[position],
                axis=alt.Axis(labelAngle=0, labelLimit=160, labelPadding=7)),
        y=alt.Y("prediction_rate:Q", title="Tỷ lệ dự báo giao trễ", axis=alt.Axis(format="%", tickCount=5),
                scale=alt.Scale(domainMax=min(1, max(.01, frame["prediction_rate"].max() * 1.15)))),
    )
    if series is not None:
        aligned = aligned.encode(xOffset=alt.XOffset(f"{series}_view:N", sort=order[series]))
        color = alt.Color(f"{series}_view:N", title=CSV_LABELS[axes[series]], sort=order[series],
                          scale=alt.Scale(range=[TEAL, "#6d94b3", "#dab374", RUST, "#786393"]),
                          legend=alt.Legend(orient="top", direction="horizontal", columns=len(order[series]), labelLimit=160))
        slots = len(order[position]) * len(order[series])
    else:
        color = alt.condition(alt.datum.group_key == focus, alt.value(RUST), alt.value(TEAL))
        slots = len(order[position])
    opacity = alt.condition(selection, alt.value(1), alt.value(.28), empty=True)
    marks = aligned.encode(
        color=color, tooltip=tooltip, opacity=opacity,
        stroke=alt.condition(alt.datum.group_key == focus, alt.value("#87462a"), alt.value("transparent")),
        strokeWidth=alt.condition(alt.datum.group_key == focus, alt.value(2), alt.value(0)),
    )
    bars = marks.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
    zeros = marks.transform_filter(alt.datum.prediction_rate == 0).mark_tick(size=8, thickness=3, clip=False)
    average = prediction_rate(frame)
    rule = alt.Chart(pd.DataFrame({"average": [average], "view": [percent(average)]})).mark_rule(
        color="#526d86", strokeWidth=1.5, strokeDash=[5, 4],
    ).encode(y="average:Q", tooltip=alt.Tooltip("view:N", title="Tỷ lệ dự báo trung bình toàn tập"))
    chart = bars + zeros + rule
    if slots <= 25:
        labels = aligned.transform_filter(f"width >= {slots * 43}").mark_text(dy=-8, color="#152e47", fontSize=11).encode(
            text="prediction_view:N", tooltip=tooltip, opacity=opacity)
        chart += labels
    return chart.add_params(selection).properties(height=275)


def feature_checkboxes():
    keys = {field: f"ui_analysis_{field}" for field in CANDIDATES}
    for field, key in keys.items():
        st.session_state.setdefault(key, field == CANDIDATES[2])
    selected = [field for field, key in keys.items() if st.session_state[key]]
    st.caption("Chọn một hoặc hai đặc trưng")
    return [
        field
        for fields in (CANDIDATES[:4], CANDIDATES[4:])
        for cell, field in zip(st.columns(4)[:len(fields)], fields, strict=True)
        if cell.checkbox(LABELS[field], key=keys[field], disabled=len(selected) >= 2 and field not in selected,
                         width="stretch")
    ]


def confusion_chart(frame, selection):
    frame = frame.assign(share_view=frame["row_share"].map(percent))
    tooltip = [alt.Tooltip("group_x:N", title="Kết quả"), alt.Tooltip("actual:N", title="Thực tế"),
               alt.Tooltip("predicted:N", title="Dự báo"), alt.Tooltip("value_view:N", title="Số đơn"),
               alt.Tooltip("share_view:N", title="Tỷ lệ trong lớp thực tế")]
    cells = alt.Chart(frame).encode(
        x=alt.X("predicted:N", title="Dự báo", sort=list(DELIVERY_CLASSES), axis=alt.Axis(labelAngle=0)),
        y=alt.Y("actual:N", title="Thực tế", sort=list(DELIVERY_CLASSES)),
        opacity=alt.condition(selection, alt.value(1), alt.value(.34), empty=True),
        tooltip=tooltip,
    )
    tiles = cells.mark_rect(cornerRadius=7, stroke="white", strokeWidth=4).encode(
        color=alt.condition(alt.datum.correct, alt.value("#dcefe0"), alt.value("#f5e3d8")))
    codes = cells.mark_text(dy=-14, fontSize=13, fontWeight="bold", color=TEAL).encode(text="code:N")
    counts = cells.mark_text(dy=13, fontSize=25, fontWeight="bold", color="#102942").encode(text="value_view:N")
    return (tiles + codes + counts).add_params(selection).properties(height=215)


def metric_trend_chart(frame, topic, selection, focus):
    is_month = topic == "months"
    metric = "AP" if is_month else "F1"
    labels = [metric, "Tỷ lệ phát hiện đơn trễ"]
    series = frame.rename(columns={"value": metric, "recall": labels[1]}).melt(
        id_vars=["group_x", "group_key", "comment"], value_vars=labels, var_name="metric", value_name="score")
    series["score_view"] = [number(value, 5) if label == metric else percent(value)
                            for value, label in zip(series["score"], series["metric"], strict=True)]
    marks = alt.Chart(series).encode(
        x=alt.X("group_x:N", title="Tháng kiểm thử" if is_month else "Ngưỡng phân loại",
                sort=frame["group_x"].tolist(), axis=alt.Axis(labelAngle=0, labelLimit=145)),
        y=alt.Y("score:Q", title="Giá trị chỉ số (0–1)", axis=alt.Axis(labelExpr=AXIS_NUMBER, tickCount=6)),
        color=alt.Color("metric:N", title=None, sort=labels, scale=alt.Scale(domain=labels, range=[TEAL, RUST]),
                        legend=alt.Legend(orient="top", direction="horizontal")),
    )
    lines = marks.mark_line(strokeWidth=2.5).encode(order=alt.Order("group_key:O"))
    points = marks.mark_point(filled=True).encode(
        size=alt.condition(alt.datum.group_key == focus, alt.value(125), alt.value(75)),
        opacity=alt.condition(selection, alt.value(1), alt.value(.28), empty=True),
        tooltip=[alt.Tooltip("group_x:N", title="Tháng" if is_month else "Ngưỡng"),
                 alt.Tooltip("metric:N", title="Chỉ số"), alt.Tooltip("score_view:N", title="Giá trị"),
                 alt.Tooltip("comment:N", title="Chi tiết")],
    )
    return (lines + points.add_params(selection)).properties(height=215)


def topic_chart(frame, topic, axis, selection, focus):
    if topic == "errors":
        return confusion_chart(frame, selection)
    if topic in {"months", "sensitivity"}:
        return metric_trend_chart(frame, topic, selection, focus)
    aligned = alt.Chart(frame).encode(
        y=alt.Y("group_x:N", title=None, sort=frame["group_x"].tolist(), axis=alt.Axis(labelLimit=190)),
        opacity=alt.condition(selection, alt.value(1), alt.value(.28), empty=True),
        tooltip=[alt.Tooltip("group_x:N", title="Nhóm"), alt.Tooltip("value_view:N", title=axis),
                 alt.Tooltip("comment:N", title="Chi tiết")],
    )
    marks = aligned.encode(
        x=alt.X("value:Q", title=axis, axis=alt.Axis(labelExpr=AXIS_NUMBER, tickCount=8)),
        color=alt.condition(alt.datum.group_key == focus, alt.value(RUST), alt.value(TEAL)),
    )
    bars = marks.mark_bar(cornerRadius=3)
    zeros = marks.transform_filter(alt.datum.value == 0).mark_tick(orient="vertical", thickness=4, size=15)
    chart = bars + zeros
    if "lower" in frame:
        chart += aligned.mark_rule(color="#526d86", strokeWidth=2).encode(x=alt.X("lower:Q", title=axis, axis=alt.Axis(
            labelExpr=AXIS_NUMBER, tickCount=8)), x2="upper:Q")
    return chart.add_params(selection).properties(height=max(190, min(290, 27 * len(frame))))


def insight_panel(insight, *, selected):
    scope = "Nhóm đã chọn" if selected else "Toàn bộ biểu đồ"
    cards = "".join(
        f'<div class="olist-insight-kpi"><span>{escape(name)}</span><strong>{escape(value)}</strong></div>'
        for name, value in insight.kpis
    )
    copy = "".join(
        f'<div><strong>{name}</strong><p>{escape(value)}</p></div>'
        for name, value in (("Phát hiện", insight.finding), ("Diễn giải", insight.interpretation),
                            ("Đề xuất giải pháp", insight.action))
    )
    detail = f'<div class="olist-insight-top">{cards}</div><div class="olist-insight-copy">{copy}</div>'
    if insight.comparison:
        maximum = max((value for _, value, _ in insight.comparison if value is not None), default=0) or 1
        rows = []
        for name, value, size in insight.comparison:
            count = f'{number(size)} đơn' if size else "Không có đơn"
            view = percent(value) if value is not None else "Không có đơn"
            track = (f'<span class="olist-insight-track" aria-hidden="true">'
                     f'<i style="width:{100 * value / maximum:.2f}%"></i></span>' if value is not None else "")
            rows.append(f'<div class="olist-insight-rate" title="{count}">'
                        f'<span>{escape(name)}</span><b>{view}</b>{track}</div>')
        detail = (f'<div class="olist-insight-with-rates"><div class="olist-insight-compare">'
                  f'<strong class="olist-insight-rate-heading">Tỷ lệ dự báo giao trễ</strong>{"".join(rows)}</div>'
                  f'<div class="olist-insight-copy">{copy}</div></div>')
    caution = f'<p class="olist-insight-caution">{escape(insight.caution)}</p>' if insight.caution else ""
    mode = "selection" if selected else "overview"
    st.html(
        f'<section class="olist-insight" data-scope="{mode}" aria-label="Kết luận phân tích">'
        f'<div class="olist-insight-header"><strong class="olist-insight-title">Kết luận phân tích</strong>'
        f'<span class="olist-insight-scope">{scope}</span></div>{detail}{caution}</section>'
    )


def analysis():
    manifest = context()
    page_heading("Phân tích và nhận xét", "Tỷ lệ dự báo giao trễ theo nhóm và kết quả của mô hình chính.")
    with st.container(border=True, key="analysis_controls"):
        mode = st.segmented_control("Chế độ phân tích", ["Phân tích dữ liệu", "Phân tích mô hình chính"],
                                    default="Phân tích dữ liệu", required=True, label_visibility="collapsed")
        if mode == "Phân tích dữ liệu":
            features = feature_checkboxes()
        else:
            topic = st.selectbox("Nội dung · LR-B-before", TOPICS, format_func=TOPICS.__getitem__)
    selection = chart_selection()
    if mode == "Phân tích dữ liệu":
        if not features:
            st.info("Chọn một hoặc hai đặc trưng để xem tỷ lệ dự báo giao trễ theo nhóm.")
            return
        features, frame = choose_groups(read_table(ROOT, manifest, GROUPS), features)
        frame["group_key"] = frame["group_key"].astype(str)
        frame["group_x_view"], frame["group_y_view"] = frame["group_x"].map(group_label), frame["group_y"].map(group_label)
        frame["n_view"] = frame["n"].map(number)
        frame["prediction_view"], frame["flagged_view"] = frame["prediction_rate"].map(percent), frame["flagged"].map(number)
        overview_insight = group_insight(frame, features)
        chart = group_chart(frame, features, selection, overview_insight.focus)
        title = " × ".join(LABELS[name] for name in features)
        description = (f"LR-B-before · Xác thực đủ điều kiện · {number(frame['n'].sum())} đơn "
                       f"· đường đứt: trung bình dự báo {percent(prediction_rate(frame))}"
                       " · viền nâu: nhóm đáng chú ý · thận trọng với nhóm dưới 30 đơn")
        frame["mean_score_100"] = frame["mean_score"] * 100
        group_export = ["group_x_view", "n", "late", "flagged", "late_rate", "prediction_rate", "mean_score_100", "imputed"]
        if len(features) == 2:
            group_export.insert(1, "group_y_view")
        export = frame[group_export].rename(columns={"group_x_view": CSV_LABELS[features[0]],
                                                     "group_y_view": CSV_LABELS[features[-1]], "n": "Số đơn",
                                                     "late": "Số đơn trễ thực tế", "flagged": "Số đơn được cảnh báo",
                                                     "late_rate": "Tỷ lệ giao trễ thực tế", "prediction_rate": "Tỷ lệ dự báo giao trễ",
                                                     "mean_score_100": "Điểm rủi ro trung bình (0–100)",
                                                     "imputed": "Số đơn có giá trị được điền"})
        signature = "_".join(features)
    else:
        source = read_table(ROOT, manifest, TABLES[topic])
        frame, _, axis = topic_data(ROOT, manifest, topic, source=source)
        frame["value_view"] = frame["value"].map(lambda value: number(value, 0 if topic == "errors" else 5))
        overview_insight = model_insight(topic, source, frame)
        chart = topic_chart(frame, topic, axis, selection, overview_insight.focus)
        export = frame[["group_x", "value", "comment"]].rename(columns={"group_x": "Nhóm", "value": axis, "comment": "Nhận xét"})
        title = TOPICS[topic]
        descriptions = {
            "errors": "Tập kiểm thử · Ma trận nhầm lẫn tại ngưỡng chính thức",
            "months": "Tập kiểm thử · AP và tỷ lệ phát hiện đơn trễ theo tháng",
            "importance": "Tập xác thực đủ điều kiện · Permutation Importance · đoạn thẳng: ±1 độ lệch chuẩn",
            "ablation": "Tập xác thực đủ điều kiện · Ablation Study · mốc so sánh: tập B đủ đặc trưng",
            "what_if": "Tập xác thực đủ điều kiện · What-if Analysis · đoạn thẳng: phân vị 10–90",
            "sensitivity": "Tập xác thực đủ điều kiện · F1 và tỷ lệ phát hiện theo từng ngưỡng đã thử",
        }
        description = f"LR-B-before · {descriptions[topic]} · kết quả đã lưu"
        signature = topic
    reset_key = f"reset_{signature}"
    with st.container(border=True, key="analysis_chart"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
            st.subheader(title, width="content")
            with st.container(horizontal=True, width="content", gap="small"):
                download("Tải CSV", export, "ket_qua_phan_tich.csv")
                if st.button("Bỏ chọn", key=reset_key, icon=":material/backspace:"):
                    st.session_state[f"rev_{signature}"] = st.session_state.get(f"rev_{signature}", 0) + 1
        st.caption(description)
        revision = st.session_state.get(f"rev_{signature}", 0)
        event = st.altair_chart(chart_style(chart), width="stretch", theme=None, key=f"chart_{signature}_{revision}",
                                on_select="rerun", selection_mode="nhom")
        keys = [str(item["group_key"]) for item in event.selection.get("nhom", []) if "group_key" in item]
    insight = overview_insight
    if keys:
        insight = (group_insight(frame, features, keys) if mode == "Phân tích dữ liệu"
                   else model_insight(topic, source, frame, keys))
    insight_panel(insight, selected=bool(keys))


def invalidate_single():
    st.session_state.pop("ui_single", None)


def randomize(manifest):
    invalidate_single()
    order = sample_training_order(read_table(ROOT, manifest, POOL))
    day, clock = timestamp_for_sample(order, date.today())
    st.session_state["ui_date"], st.session_state["ui_time"] = day.strftime("%d/%m/%Y"), clock.strftime("%H:%M")
    for field in PHYSICAL:
        value = str(order[field]).replace(".", ",")
        st.session_state[f"ui_{field}"] = str(int(order[field])) if FIELDS[field].integer else value


def contribution_chart(result):
    frame = result.explanation.copy()
    frame["label"] = frame["feature"].map(LABELS)
    frame["absolute"] = frame["log_odds_contribution"].abs()
    frame["filled"] = frame["imputed"].map({True: "Có", False: "Không"})
    frame["direction_label"] = frame["direction"].map(DIRECTION_LABELS)
    frame["contribution_view"] = frame["log_odds_contribution"].map(lambda value: number(value, 5, signed=True))
    return alt.Chart(frame).mark_bar(cornerRadius=2).encode(
        y=alt.Y("label:N", title=None, sort=alt.SortField(field="absolute", order="descending")),
        x=alt.X("log_odds_contribution:Q", title="Đóng góp log-odds", axis=alt.Axis(labelExpr=AXIS_NUMBER, tickCount=7)),
        color=alt.Color("direction_label:N", title=None, legend=alt.Legend(orient="top"),
                        scale=alt.Scale(domain=list(DIRECTION_LABELS.values()),
                                        range=[INCREASE_COLOR, DECREASE_COLOR, NEUTRAL_COLOR])),
        tooltip=[alt.Tooltip("label:N", title="Đặc trưng"), alt.Tooltip("direction_label:N", title="Chiều thay đổi điểm"),
                 alt.Tooltip("contribution_view:N", title="Đóng góp"),
                 alt.Tooltip("filled:N", title="Điền bằng trung vị")],
    ).properties(height=194)


def explain_prediction(predictor, detail, order):
    st.altair_chart(chart_style(contribution_chart(detail)), width="stretch", theme=None)
    medians = fitted_medians(predictor.pipeline.named_steps["preprocess"])
    insight = order_explanation(detail.explanation, order, medians)
    factors = []
    for title, items, color in (
        ("Yếu tố làm tăng điểm rủi ro", insight.increases, INCREASE_COLOR),
        ("Yếu tố làm giảm điểm rủi ro", insight.decreases, DECREASE_COLOR),
    ):
        values = ("<ul>" + "".join(f"<li>{escape(value)}</li>" for value in items) + "</ul>"
                  if items else "<p>Không có đặc trưng nổi bật.</p>")
        factors.append(f'<div class="olist-order-factor" style="--factor-color:{color}">'
                       f'<strong>{title}</strong>{values}</div>')
    imputed = (f'<p>{escape(" · ".join(insight.other_imputed))}</p>' if insight.other_imputed else "")
    st.html(
        f'<section class="olist-order-note" aria-label="Nhận xét dự báo">'
        f'<div class="olist-order-factors">{"".join(factors)}</div>'
        f'{imputed}<p><strong>Kết luận</strong> {escape(insight.classification)}</p>'
        f'<p><strong>Đề xuất giải pháp</strong> {escape(insight.action)}</p></section>'
    )


def show_imputed_inputs(scores, *, batch=False):
    missing = scores[list(PHYSICAL)].isna()
    incomplete = missing.loc[missing.any(axis=1)]
    if incomplete.empty:
        return
    details = [
        {
            "Dòng dữ liệu": scores.at[index, "row_number"],
            "Đặc trưng thiếu": ", ".join(CSV_LABELS[field] for field in PHYSICAL if flags[field]),
            "Đã cung cấp": f"{len(CANDIDATES) - int(flags.sum())}/7",
        }
        for index, flags in incomplete.iterrows()
    ]
    if len(details) == 1:
        detail = details[0]
        prefix = f"Dòng dữ liệu {detail['Dòng dữ liệu']} thiếu" if batch else "Thiếu"
        st.warning(f"{prefix} {detail['Đặc trưng thiếu']}. Đã cung cấp {detail['Đã cung cấp']} đặc trưng. "
                   "Pipeline đã điền bằng trung vị của tập huấn luyện.")
    else:
        fields = ", ".join(CSV_LABELS[field] for field in PHYSICAL if incomplete[field].any())
        supplied = sorted({len(CANDIDATES) - int(count) for count in incomplete.sum(axis=1)})
        supplied_view = " hoặc ".join(f"{count}/7" for count in supplied)
        st.warning(f"{number(len(details))} dòng có {supplied_view} đặc trưng đã cung cấp, "
                   "các ô thiếu được điền bằng trung vị của tập huấn luyện. "
                   f"Các trường có ô thiếu: {fields}.")
        with st.expander("Đặc trưng thiếu và số đã cung cấp theo dòng"):
            st.dataframe(pd.DataFrame(details), hide_index=True)


def single_order(predictor, manifest):
    with st.container(border=True, key="single_form"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
            st.subheader("Thông tin đơn hàng", width="content")
            st.button("Tạo dữ liệu ngẫu nhiên", icon=":material/shuffle:", on_click=randomize, args=(manifest,))
        columns = st.columns(3)
        with columns[0]:
            d, h = st.columns([1.35, 1])
            day_text = d.text_input("Ngày đặt hàng", placeholder="DD/MM/YYYY", key="ui_date", on_change=invalidate_single)
            time_text = h.text_input("Giờ đặt", placeholder="HH:MM", key="ui_time", on_change=invalidate_single)
            try:
                day, _ = parse_calendar(day_text, "00:00")
            except InputError:
                pass
            else:
                st.caption(WEEKDAYS[day.weekday()])
        row = [*columns[1:], *st.columns(3)]
        physical = {field: decimal_input(cell.text_input(CSV_LABELS[field], key=f"ui_{field}",
                                                        help=FIELDS[field].domain, on_change=invalidate_single))
                    for field, cell in zip(PHYSICAL, row, strict=True)}
        signature = (day_text, time_text, *physical.values())
        if st.button("Dự báo đơn hàng", type="primary", icon=":material/arrow_forward:"):
            invalidate_single()
            try:
                required = {"Ngày đặt hàng": day_text, "Giờ đặt": time_text}
                missing = [label for label, value in required.items() if not value.strip()]
                if missing:
                    raise InputError(f"Thiếu thông tin bắt buộc: {', '.join(missing)}.")
                day, clock = parse_calendar(day_text, time_text)
                check_missing_physical(physical)
                result = predictor.predict_one(calendar_inputs(day, clock, physical))
                st.session_state["ui_single"] = (signature, result)
            except InputError as exc:
                st.error(user_error(exc).removeprefix("Dòng dữ liệu 1, cột "))
    saved = st.session_state.get("ui_single")
    if saved and saved[0] != signature:
        invalidate_single()
    elif saved:
        _, result = saved
        show_imputed_inputs(result.scores)
        score, detail = st.columns([1, 1.85])
        with score.container(border=True, key="single_result"):
            item = result.scores.iloc[0]
            conclusion = PREDICTION_LABELS[bool(item.flagged_at_official_threshold)]
            st.html(f'<div class="olist-outcome" role="status" style="{OUTCOME_STYLES[conclusion]}">'
                    f'<span>Kết quả dự báo</span><strong>{conclusion}</strong></div>'
                    f'<div class="olist-score"><span>Điểm rủi ro<b>{number(item.risk_score, 5)}</b></span>'
                    f'<span>Ngưỡng khóa<b>{number(item.official_threshold, 8)}</b></span></div>')
        with detail.container(border=True, key="single_detail"):
            st.subheader("Giải thích dự báo")
            explain_prediction(predictor, result, item)


def reset_batch_table():
    st.session_state["ui_batch_table_revision"] = st.session_state.get("ui_batch_table_revision", 0) + 1


def select_batch_row(key, line_numbers):
    rows = st.session_state[key]["selection"]["rows"]
    st.session_state["ui_batch_row"] = int(line_numbers[rows[0]]) if rows else None


def clear_batch():
    st.session_state.pop("ui_batch", None)
    st.session_state.pop("ui_batch_row", None)
    st.session_state.pop("ui_batch_page", None)
    reset_batch_table()


def multiple_orders(predictor):
    with st.container(border=True, key="batch_form"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
            st.subheader("Tệp đầu vào", width="content")
            with st.container(horizontal=True, width="content", gap="small"):
                for language, file in (("tiếng Việt", "du_bao_mau_vi.csv"), ("tiếng Anh", "prediction_sample_en.csv")):
                    st.download_button(f"CSV mẫu {language}", (ROOT / "examples" / file).read_bytes(), file_name=file,
                                       mime="text/csv", icon=":material/download:", on_click="ignore")
        upload = st.file_uploader("Chọn CSV", type="csv", on_change=clear_batch,
                                  help="CSV tiếng Việt hoặc tiếng Anh. Mỗi dòng cần ngày và giờ đặt hàng. "
                                       "Có thể thiếu tối đa 2 đặc trưng còn lại.")
        if st.button("Dự báo CSV", type="primary", disabled=upload is None, icon=":material/arrow_forward:"):
            clear_batch()
            try:
                result = predictor.predict_csv(normalize_csv(upload.getvalue(), require_order_time=True))
                st.session_state["ui_batch"] = (upload.file_id, result)
            except InputError as exc:
                st.error(user_error(exc))
    saved = st.session_state.get("ui_batch")
    if saved and (upload is None or saved[0] != upload.file_id):
        clear_batch()
    elif saved:
        _, result = saved
        show_imputed_inputs(result.scores, batch=True)
        with st.container(border=True, key="batch_result"):
            export = prediction_presentation(result.scores)
            with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
                st.subheader("Kết quả dự báo", width="content")
                st.download_button("Xuất CSV", prediction_export(result.scores), file_name="ket_qua_du_bao.csv",
                                   mime="text/csv", icon=":material/download:", on_click="ignore")
            view = export[["row_number", "prediction_outcome", "risk_score", "flagged_at_official_threshold",
                           *CANDIDATES, "official_threshold"]].copy()
            page = 1
            if view.size > pd.get_option("styler.render.max_elements"):
                page_size = 500
                pages = (len(view) + page_size - 1) // page_size
                page = st.number_input("Trang kết quả", min_value=1, max_value=pages, step=1, key="ui_batch_page")
                view = view.iloc[(page - 1) * page_size:page * page_size].copy()
            for field in [*CANDIDATES, "risk_score", "official_threshold"]:
                places = 5 if field == "risk_score" else 8 if field == "official_threshold" else 0 if FIELDS[field].integer else 2
                view[field] = view[field].map(lambda value: number(value, places))
            styled = view.rename(columns=OUTPUT_LABELS).style.map(OUTCOME_STYLES.get, subset=["Kết quả dự báo"])
            st.caption("Chọn một dòng trong bảng để xem giải thích, hoặc nhập số dòng bên dưới.")
            table_key = f"ui_batch_table_{st.session_state.get('ui_batch_table_revision', 0)}_{page}"
            table_height = 205 if st.session_state.get("ui_batch_row") else 270
            st.dataframe(styled, hide_index=True, height=table_height, key=table_key, selection_mode="single-row", lazy=False,
                         on_select=lambda: select_batch_row(table_key, view["row_number"].tolist()),
                         column_config={"Kết quả dự báo": st.column_config.TextColumn(width=160)})
            line = st.number_input("Dòng cần giải thích", min_value=1, max_value=len(result.scores),
                                   step=1, value=None, key="ui_batch_row", width=260, on_change=reset_batch_table)
            if line is not None:
                try:
                    order = result.scores.iloc[line - 1]
                    detail = predictor.predict_one({name: order[name] for name in CANDIDATES})
                    st.markdown(f"**Giải thích dự báo · Dòng {number(line)}**")
                    explain_prediction(predictor, detail, order)
                except InputError as exc:
                    st.error(user_error(exc))


def prediction():
    manifest = context()
    predictor = load_predictor(ROOT)
    page_heading("Dự báo nguy cơ", "Dự báo giao trễ cho một đơn hàng hoặc tệp CSV.")
    mode = st.segmented_control("Chế độ dự báo", ["Một đơn hàng", "Nhiều đơn hàng"],
                                default="Một đơn hàng", required=True, label_visibility="collapsed")
    if mode == "Một đơn hàng":
        single_order(predictor, manifest)
    else:
        multiple_orders(predictor)


def main():
    st.set_page_config(page_title="Olist · Dự báo giao trễ", layout="wide", initial_sidebar_state="expanded")
    st.html(ROOT / "assets/olist_dashboard.html")
    pages = [
        st.Page(overview, title="Tổng quan", icon=":material/dashboard:", default=True),
        st.Page(analysis, title="Phân tích", icon=":material/monitoring:", url_path="phan-tich"),
        st.Page(prediction, title="Dự báo", icon=":material/local_shipping:", url_path="du-bao"),
    ]
    page = st.navigation(pages, position="hidden")
    site_navigation(pages, page)
    try:
        page.run()
    except ArtifactError as exc:
        st.error(user_error(exc))


if __name__ == "__main__":
    main()
