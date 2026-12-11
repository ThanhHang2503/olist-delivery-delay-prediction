"""Minimal local harness for the TASK 15 services."""

from pathlib import Path

import streamlit as st

from src.streamlit_core.inputs import FIELDS, InputError
from src.streamlit_core.model import (
    MODEL_ID, RISK_NOTICE, SNAPSHOT_NOTICE, ArtifactError, load_predictor,
)
from src.streamlit_core.research import ResearchArchive

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples/prediction_input.csv"


def clear_batch():
    st.session_state.pop("batch_result", None)
    st.session_state.pop("batch_explanation_row", None)


def show_explanation(result):
    st.caption(f"Đóng góp theo log-odds · Intercept {result.intercept:.6f}")
    st.dataframe(result.explanation, hide_index=True)


def main():
    st.title("Olist — dự báo giao trễ")
    st.caption(RISK_NOTICE)
    st.warning(SNAPSHOT_NOTICE)
    try:
        predictor = load_predictor(ROOT)
    except ArtifactError as exc:
        st.error(str(exc))
        return
    st.caption(f"{MODEL_ID} · Ngưỡng chính thức {predictor.threshold:.17g}")

    st.header("Dự báo một đơn")
    st.caption("Nhập giờ và cờ cuối tuần. Có thể bỏ trống năm đặc trưng còn lại nếu chưa biết.")
    with st.form("single_order"):
        order = {name: st.text_input(field.label, help=f"{name} · {field.domain}", key=name)
                 for name, field in FIELDS.items()}
        submitted = st.form_submit_button("Dự báo đơn hàng")
    if submitted:
        st.session_state.pop("single_result", None)
        try:
            st.session_state["single_result"] = predictor.predict_one(order)
        except InputError as exc:
            st.error(str(exc))
    single = st.session_state.get("single_result")
    if single is not None:
        row = single.scores.iloc[0]
        st.metric("Điểm rủi ro", f"{row.risk_score:.9f}")
        st.write("Cảnh báo theo ngưỡng chính thức" if row.flagged_at_official_threshold else
                 "Dưới ngưỡng cảnh báo chính thức")
        show_explanation(single)

    st.header("Dự báo hàng loạt")
    st.download_button("Tải CSV mẫu", SAMPLE.read_bytes(), file_name="prediction_input.csv", mime="text/csv")
    upload = st.file_uploader("CSV đầu vào", type="csv", on_change=clear_batch)
    if st.button("Dự báo CSV", disabled=upload is None):
        clear_batch()
        try:
            st.session_state["batch_result"] = predictor.predict_csv(upload.getvalue())
        except InputError as exc:
            st.error(str(exc))
    batch = st.session_state.get("batch_result")
    if batch is not None:
        st.dataframe(batch.scores, hide_index=True)
        st.download_button("Tải kết quả CSV", batch.as_csv(), file_name="prediction_results.csv", mime="text/csv")
        line = st.number_input("Dòng CSV cần giải thích", min_value=1, max_value=len(batch.scores),
                               step=1, value=None, key="batch_explanation_row")
        if line is not None:
            inputs = {field: batch.scores.at[line - 1, field] for field in FIELDS}
            try:
                show_explanation(predictor.predict_one(inputs))
            except InputError as exc:
                st.error(str(exc))

    st.header("Kết quả nghiên cứu đã lưu")
    try:
        archive = ResearchArchive(ROOT)
        labels = {item.key: item.label for item in archive.items}
        key = st.selectbox("Chọn bảng hoặc biểu đồ", list(labels), format_func=labels.__getitem__, index=None)
        if key is not None:
            result = archive.read(key)
            if isinstance(result, bytes):
                st.image(result)
            else:
                st.dataframe(result, hide_index=True)
    except ArtifactError as exc:
        st.error(str(exc))


if __name__ == "__main__":
    main()
