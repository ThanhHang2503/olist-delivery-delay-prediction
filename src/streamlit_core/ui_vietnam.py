"""Single-order Vietnam presentation on the existing prediction page."""

from datetime import date
from html import escape

import pandas as pd
import streamlit as st

from src.feature_engineering.features import DISTANCE, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND
from .inputs import InputError, validate_feature_value
from .ui_explanation import DECREASE_COLOR, DIRECTION_LABELS, INCREASE_COLOR, feature_value
from .ui_locale import decimal_input, excel_csv, number, percent
from .vietnam_csv import LINE, OUTCOME, SCORE, predict_vietnam_csv, sample_csv
from .vietnam_input import LABELS, VietnamOrder, normalize_vnd_input, predict_vietnam_order, prepare_vietnam_order
from .vietnam_reference import load_vietnam_references

NOTICE = "Kết quả mô phỏng từ mô hình Olist Brazil, chưa được kiểm chứng bằng dữ liệu giao hàng thực tế tại Việt Nam."
CLASSIFICATION = {True: "Có nguy cơ giao trễ", False: "Không được gắn cờ nguy cơ giao trễ"}
METHODS = {"province": "Theo tỉnh thành", "manual": "Nhập thủ công"}
CHART_LABELS = {**LABELS, FREIGHT: "Phí vận chuyển", DISTANCE: "Khoảng cách", WEEKEND: "Ngày đặt",
                WEIGHT: "Trọng lượng", VOLUME: "Thể tích"}
TEXT_FIELDS = (
    ("freight_vnd", "Phí vận chuyển (VND)", "Ví dụ 45000"),
    ("item_count", "Số dòng mặt hàng", "Ví dụ 2"),
    ("order_weight_g", "Tổng trọng lượng (g)", "Ví dụ 750"),
    ("order_volume_cm3", "Tổng thể tích (cm³)", "Ví dụ 3200"),
)
UNITS = {DISTANCE: " km", WEIGHT: " g", VOLUME: " cm³", FREIGHT: " VND", ITEM_COUNT: " dòng"}
MODEL_DIRECTIONS = {label: key for key, label in DIRECTION_LABELS.items()}
# Fictional orders exercise both route selection and manual distance entry.
VIETNAM_DEMOS = (
    VietnamOrder("12/12/2026", "10:30", "province", "01", "79", freight_vnd=45000,
                 item_count=2, order_weight_g=750, order_volume_cm3=3200),
    VietnamOrder("11/12/2026", "19:30", "province", "96", "04", freight_vnd=160000,
                 item_count=1, order_weight_g=9000, order_volume_cm3=35000),
    VietnamOrder("12/12/2026", "08:25", "province", "79", "75", freight_vnd=35000,
                 item_count=2, order_weight_g=650, order_volume_cm3=2800),
    VietnamOrder("11/12/2026", "19:30", "manual", distance_km=1200, freight_vnd=205000,
                 item_count=1, order_weight_g=12000, order_volume_cm3=52000),
)


def clear_vietnam_prediction():
    st.session_state.pop("vn_prediction", None)


def clear_vietnam_batch():
    st.session_state.pop("vn_batch", None)
    st.session_state["vn_batch_revision"] = st.session_state.get("vn_batch_revision", 0) + 1


def clear_vietnam_results():
    clear_vietnam_prediction()
    clear_vietnam_batch()


def clear_vietnam_order():
    clear_vietnam_prediction()
    st.session_state.update({
        "vn_date": "", "vn_time": "", "vn_distance_method": "province",
        "vn_origin": None, "vn_destination": None, "vn_local_km": "", "vn_manual_km": "",
        **{f"vn_{field}": "" for field, _, _ in TEXT_FIELDS},
    })


def fill_vietnam_demo():
    index = st.session_state.get("vn_demo_index", 0)
    order = VIETNAM_DEMOS[index]
    clear_vietnam_order()
    st.session_state.update({
        "vn_date": order.purchase_date, "vn_time": order.purchase_time,
        "vn_distance_method": order.distance_method, "vn_origin": order.origin_code,
        "vn_destination": order.destination_code,
        **{f"vn_{field}": str(getattr(order, field)) for field, _, _ in TEXT_FIELDS},
    })
    if order.distance_method == "manual":
        st.session_state["vn_manual_km"] = str(order.distance_km)
    st.session_state["vn_demo_index"] = (index + 1) % len(VIETNAM_DEMOS)


def _clear_distance(*keys):
    clear_vietnam_prediction()
    for key in keys:
        st.session_state.pop(key, None)


def _distance_widgets(references):
    method = st.segmented_control("Cách xác định khoảng cách", METHODS.keys(), format_func=METHODS.__getitem__,
                                  default="province", required=True, key="vn_distance_method",
                                  on_change=_clear_distance,
                                  args=("vn_origin", "vn_destination", "vn_local_km", "vn_manual_km"))
    start = end = km = None
    if method == "province":
        a, b = st.columns(2)
        for column, key, label in ((a, "vn_origin", "Tỉnh thành gửi"), (b, "vn_destination", "Tỉnh thành nhận")):
            column.selectbox(label, tuple(references.provinces), index=None, key=key,
                             format_func=lambda code: references.provinces[code].name, placeholder="Chọn tỉnh thành",
                             on_change=_clear_distance, args=("vn_local_km",))
        start, end = st.session_state.get("vn_origin"), st.session_state.get("vn_destination")
        if start is not None and start == end:
            km = st.text_input("Khoảng cách nội tỉnh (km)", key="vn_local_km", placeholder="Ví dụ 10",
                               help="Nhập khoảng cách địa lý vì hai địa chỉ thuộc cùng tỉnh thành.",
                               on_change=clear_vietnam_prediction)
    else:
        km = st.text_input("Khoảng cách địa lý (km)", key="vn_manual_km", placeholder="Ví dụ 300",
                           on_change=clear_vietnam_prediction)
    return method, start, end, km


def _display_value(item):
    if item.feature == FREIGHT:
        return number(item.value, 0 if item.value == int(item.value) else 2) + UNITS[FREIGHT]
    return feature_value(item.feature, item.value) + UNITS.get(item.feature, "")


def _value_source(item, route):
    if item.imputed:
        return "Điền bằng trung vị"
    if item.feature == DISTANCE and route is not None:
        return "Tra theo cặp tỉnh"
    if item.feature in (HOUR, WEEKEND):
        return "Từ ngày và giờ đặt"
    return "Người dùng nhập"


def _explain(result, render_chart):
    render_chart(pd.DataFrame([
        {"feature": item.feature, "log_odds_contribution": item.log_odds_contribution,
         "imputed": item.imputed, "direction": MODEL_DIRECTIONS[item.direction],
         "input_value": _display_value(item), "value_source": _value_source(item, result.route)}
        for item in result.explanation
    ]), CHART_LABELS)
    parts = []
    minimum = max(.005, .04 * max(abs(item.log_odds_contribution) for item in result.explanation))
    for increasing, title, color in (
        (True, "Tăng điểm nguy cơ", INCREASE_COLOR), (False, "Giảm điểm nguy cơ", DECREASE_COLOR),
    ):
        items = [item for item in result.explanation
                 if abs(item.log_odds_contribution) >= minimum and (item.log_odds_contribution > 0) == increasing][:2]
        entries = "".join(
            f"<li>{escape(CHART_LABELS[item.feature])} · {escape(_display_value(item))}"
            f"{' (điền bằng trung vị)' if item.imputed else ''}</li>" for item in items)
        body = f"<ul>{entries}</ul>" if entries else "<p>Không có đóng góp nổi bật theo chiều này.</p>"
        parts.append(f'<div class="olist-order-factor" style="--factor-color:{color}">'
                     f"<strong>{title}</strong>{body}</div>")
    st.html(f'<div class="olist-order-note"><div class="olist-order-factors">{"".join(parts)}</div></div>')
    st.caption("Các đóng góp giải thích cách mô hình tính điểm cho đầu vào này.")


def _result(result, render_chart):
    for status, announce, heading in (
        ("outside_min_max", st.warning, "Vượt khoảng từng quan sát trong tập huấn luyện"),
        ("outside_p01_p99", st.info, "Nằm ngoài khoảng thường gặp của tập huấn luyện"),
        ("missing", st.info, "Đã điền bằng trung vị của tập huấn luyện"),
    ):
        fields = [check.label for check in result.checks if check.status == status]
        if fields:
            count = f" · Đã cung cấp {result.provided_count}/7 đặc trưng" if status == "missing" else ""
            announce(f"{heading}: {', '.join(fields)}{count}.")
    score, explanation = st.columns([1, 1.85], gap="medium")
    with score:
        colors = "color:#a22732;background:#fbeded" if result.flagged else "color:#146044;background:#e8f5ee"
        st.html(f'<div class="olist-outcome" role="status" style="{colors}">'
                f'<span>Kết quả mô phỏng</span><strong>{CLASSIFICATION[result.flagged]}</strong></div>'
                f'<div class="olist-score"><span>Điểm nguy cơ mô phỏng<b>{percent(result.risk_score, 3)}</b></span></div>')
        st.caption(NOTICE)
    with explanation:
        st.subheader("Giải thích dự báo")
        _explain(result, render_chart)


def _show_route(order, references):
    if not (order.distance_method == "province" and order.origin_code and order.destination_code
            and order.origin_code != order.destination_code):
        return
    route = references.lookup_route(order.origin_code, order.destination_code)
    if route is None:
        st.info("Chưa có dữ liệu tham chiếu cho chiều vận chuyển này.")
        return
    if route.status != "OK":
        st.info(f"Khoảng cách địa lý {number(route.haversine_km, 2)} km. Chưa có tuyến đường bộ tham chiếu.")
        return
    for column, (label, value) in zip(st.columns(4), (
        ("Khoảng cách địa lý", f"{number(route.haversine_km, 2)} km"),
        ("Khoảng cách đường bộ", f"{number(route.road_distance_km, 2)} km"),
        ("Thời gian lái xe ước tính", f"{number(route.driving_duration_hours, 2)} giờ"),
        ("Hệ số vòng đường", number(route.detour_ratio, 2)),
    ), strict=True):
        column.metric(label, value, border=False)
    st.caption("OSRM tính thời gian lái xe. Giao hàng toàn trình còn gồm lấy hàng, xử lý và bàn giao. "
               "[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · "
               "[Geofabrik](https://download.geofabrik.de/asia/vietnam.html) · "
               "[Dữ liệu ODbL 1.0](https://github.com/ThanhHang2503/olist-delivery-delay-prediction/tree/streamlit-cloud/data/processed/vietnam)")


def _carrier_cards(reference):
    for row in reference.tariffs:
        scope = f"{row['origin_scope']} · {row['route_class']} · {row['destination_class']}"
        vat = "Đã gồm VAT." if row["vat"] == "included" else "Nguồn chưa ghi rõ VAT."
        weight_cap = (f" · Nhận dưới {number(int(row['service_weight_upper_exclusive_g']))} g"
                      if row["service_weight_upper_exclusive_g"] else "")
        base = number(int(row["base_fee_vnd"]))
        extra = number(int(row["increment_fee_vnd"]))
        grams = number(int(row["base_weight_g"]))
        step = number(int(row["increment_weight_g"]))
        st.markdown(f"**{base} VND** cho mốc **{grams} g** · Cộng **{extra} VND** mỗi **{step} g** vượt mốc")
        st.caption(f"{scope}{weight_cap}. {vat} {row['condition']}")
    for row in reference.transit:
        unit = {"hour": "giờ", "day": "ngày"}[row["transit_unit"]]
        low, high = row["transit_min"], row["transit_max"]
        span = low if low == high else f"{low}–{high}"
        bound = f" · Mốc tối đa công bố {row['transit_limit']} {unit}" if row["transit_limit"] else ""
        start = " tính từ lúc lấy hàng" if row["transit_start"] == "pickup" else ""
        st.markdown(f"**{span} {unit}**{start}{bound}")
        st.caption(f"Nhóm {row['route_class']}. {row['condition']}")
    evidence = reference.tariffs or reference.transit
    if evidence:
        source = evidence[0]
        effective = date.fromisoformat(source["valid_from"]).strftime("%d/%m/%Y") if source["valid_from"] else None
        effective = f" · Hiệu lực {effective}" if effective else ""
        st.caption(f"[Biểu phí và điều kiện hãng]({source['source_url']}){effective} · Chỉ dùng tham chiếu.")
    if reference.conditions and evidence:
        st.markdown("**Điều kiện và phụ phí theo nguồn**")
        for row in reference.conditions:
            st.caption(row["condition"])


def _clear_carrier(*keys):
    for key in keys:
        st.session_state.pop(key, None)


def _carrier_lookup(order, references):
    with st.expander("Tra cứu phí và thời gian GHN/GHTK"):
        st.caption("Chọn nhóm đã xác nhận theo biểu phí hãng. Thông tin tham chiếu không thay đổi phí của đơn.")
        services = tuple(dict.fromkeys((r["carrier"], r["service"]) for r in references.carriers))
        selected = st.selectbox("Hãng và dịch vụ", services, index=None, key="vn_carrier",
                                format_func=lambda pair: " · ".join(pair), placeholder="Chọn hãng và dịch vụ",
                                on_change=_clear_carrier, args=("vn_scope", "vn_carrier_route", "vn_carrier_destination"))
        if selected is None:
            st.caption("Chưa có điều kiện tra cứu phù hợp.")
            return
        records = [r for r in references.carriers if (r["carrier"], r["service"]) == selected]
        a, b, c = st.columns(3)
        scopes = tuple(dict.fromkeys(r["origin_scope"] for r in records if r["origin_scope"]))
        scope = a.selectbox("Nhóm nơi gửi", scopes, index=None, key="vn_scope", placeholder="Chọn nhóm nơi gửi",
                            on_change=_clear_carrier, args=("vn_carrier_route", "vn_carrier_destination"))
        if scope is None:
            st.caption("Chưa có điều kiện tra cứu phù hợp.")
            return
        routes = tuple(dict.fromkeys(r["route_class"] for r in records if r["route_class"]
                                     and (r["origin_scope"] == scope or not r["origin_scope"])))
        route = b.selectbox("Nhóm tuyến theo hãng", routes, index=None, key="vn_carrier_route", placeholder="Chọn nhóm tuyến",
                            on_change=_clear_carrier, args=("vn_carrier_destination",))
        destinations = tuple(dict.fromkeys(r["destination_class"] for r in records if r["destination_class"]
                                           and (r["origin_scope"], r["route_class"]) == (scope, route)))
        destination = c.selectbox("Địa bàn nhận", destinations, index=None, key="vn_carrier_destination",
                                  placeholder="Chọn địa bàn nhận",
                                  disabled=not destinations)
        try:
            weight = validate_feature_value(decimal_input(order.order_weight_g), WEIGHT)
        except InputError:
            weight = None
        if not route or weight is None or (destinations and destination is None):
            st.caption("Chưa có tham chiếu phù hợp. Bổ sung nhóm tuyến, địa bàn cần thiết và trọng lượng hợp lệ của đơn.")
            return
        reference = references.lookup_carrier(*selected, origin_scope=scope, route_class=route,
                                              destination_class=destination, weight_g=weight)
        if reference.status != "available":
            st.caption("Chưa có tham chiếu phù hợp với các điều kiện đã chọn.")
        else:
            _carrier_cards(reference)


def vietnam_order(root, predictor, render_chart):
    references = load_vietnam_references(root)
    st.html(root / "assets/olist_vietnam.html")
    with st.container(border=True, key="vn_order_form"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
            st.subheader("Thông tin đơn hàng", width="content")
            with st.container(horizontal=True, horizontal_alignment="right", gap="small", width="content"):
                st.button("Điền dữ liệu mẫu", key="vn_fill_demo", icon=":material/edit_document:",
                          help="Mỗi lần nhấn sẽ điền một đơn mẫu khác.", on_click=fill_vietnam_demo)
                st.button("Xóa dữ liệu", key="vn_clear_order", icon=":material/backspace:", on_click=clear_vietnam_order)
        placement, shipping = st.columns([1, 1.2], gap="medium")
        with placement:
            day, clock = st.columns(2)
            purchase_date = day.text_input("Ngày đặt hàng", key="vn_date", placeholder="DD/MM/YYYY",
                                           on_change=clear_vietnam_prediction)
            purchase_time = clock.text_input("Giờ đặt hàng", key="vn_time", placeholder="HH:MM",
                                             on_change=clear_vietnam_prediction)
            method, origin, destination, km = _distance_widgets(references)
        with shipping:
            columns = (*st.columns(2), *st.columns(2))
            physical = {field: column.text_input(label, key=f"vn_{field}", placeholder=example,
                                                 on_change=clear_vietnam_prediction)
                        for column, (field, label, example) in zip(columns, TEXT_FIELDS, strict=True)}
        physical["freight_vnd"] = normalize_vnd_input(physical["freight_vnd"])
        order = VietnamOrder(purchase_date, purchase_time, method, origin, destination, km, **physical)
        if st.button("Dự báo đơn hàng", type="primary", icon=":material/arrow_forward:", key="vn_submit"):
            clear_vietnam_prediction()
            try:
                prepared = prepare_vietnam_order(references, order)
                st.session_state["vn_prediction"] = (order, predict_vietnam_order(predictor, prepared))
            except InputError as exc:
                st.error(str(exc))
    saved = st.session_state.get("vn_prediction")
    if saved and saved[0] == order:
        with st.container(key="vn_result"):
            _result(saved[1], render_chart)
    elif saved:
        clear_vietnam_prediction()
    with st.container(key="vn_logistics"):
        st.subheader("Logistics tham chiếu")
        _show_route(order, references)
        _carrier_lookup(order, references)


def vietnam_batch(root, predictor, render_chart):
    with st.container(border=True, key="vn_batch_form"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
            st.subheader("Tệp đầu vào", width="content")
            with st.container(horizontal=True, width="content", gap="small"):
                for language, vietnamese in (("tiếng Việt", True), ("tiếng Anh", False)):
                    st.download_button(f"CSV mẫu {language}", sample_csv(VIETNAM_DEMOS, vietnamese=vietnamese),
                                       file_name=f"du_bao_viet_nam_{'vi' if vietnamese else 'en'}.csv",
                                       mime="text/csv", icon=":material/download:", on_click="ignore")
        upload = st.file_uploader("Chọn CSV", type="csv", key="vn_batch_upload", on_change=clear_vietnam_batch)
        st.caption("Nhập phí bằng VND. Điền tên đầy đủ hoặc mã của cả hai tỉnh để tra tuyến, "
                   "hoặc để trống hai tỉnh để nhập khoảng cách thủ công. Đơn nội tỉnh cần có khoảng cách.")
        if st.button("Dự báo CSV", key="vn_batch_submit", type="primary", disabled=upload is None,
                     icon=":material/arrow_forward:"):
            clear_vietnam_batch()
            try:
                references = load_vietnam_references(root)
                st.session_state["vn_batch"] = (upload.file_id, predict_vietnam_csv(predictor, references, upload.getvalue()))
            except InputError as exc:
                st.error(str(exc))
    saved = st.session_state.get("vn_batch")
    if saved is None or upload is None or saved[0] != upload.file_id:
        return
    result = saved[1]
    with st.container(border=True, key="vn_batch_result"):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
            st.subheader(f"Kết quả dự báo · {number(len(result.orders))} đơn", width="content")
            st.download_button("Xuất CSV", excel_csv(result.table, {}), file_name="ket_qua_du_bao_viet_nam.csv",
                               mime="text/csv", icon=":material/download:", on_click="ignore")
        st.caption(NOTICE)
        st.caption("Chọn một dòng trong bảng để xem giải thích dự báo.")
        selection = st.dataframe(
            result.table, hide_index=True, height=285, key=f"vn_batch_table_{st.session_state['vn_batch_revision']}",
            column_config={SCORE: st.column_config.NumberColumn(format="%.3f"),
                           LINE: st.column_config.NumberColumn(format="%d")},
            selection_mode="single-row", on_select="rerun",
        )
    if selection.selection.rows:
        index = selection.selection.rows[0]
        with st.container(key="vn_result"):
            _result(predict_vietnam_order(predictor, result.orders[index]), render_chart)
