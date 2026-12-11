# Báo cáo TASK 15 — Streamlit Core

**TASK 14 — CLOSED_LOCAL. TASK 15 — PASS, CHỜ NGHIỆM THU. SELECTION — LOCKED. TEST — EVALUATED_LOCKED. QUYỀN HẬU KIỂM DEC-066 — CLOSED. W16 — DEFERRED.**

Sinh viên nghiệm thu TASK 14 và duyệt APP-01–APP-09. Đã xác minh SHA-256 và kích thước của 9 artifact cùng các tham chiếu trong manifest TASK 14. Tái sử dụng bằng chứng kiểm thử 7/7. Cleanup xóa 0 tệp. Manifest, báo cáo gốc và kết quả Explainability được bảo toàn. [Hồ sơ đóng TASK 14](../task_14/approval.json)

## Phạm vi và kết quả

| Mã | Kết quả bàn giao và kiểm chứng |
| --- | --- |
| APP-01 | Tải LR-B-before, preprocessing và threshold từ bản Selection Manifest đã khóa. Xác minh SHA-256 trước khi giải tuần tự model. Test thay đổi từng tệp xác nhận ứng dụng từ chối artifact sai hash. |
| APP-02 | Kiểm tra đúng bảy tên trường, kiểu số, số nguyên theo hợp đồng và miền giá trị. Thông báo sai schema hoặc ô không hợp lệ theo số dòng và tên cột. |
| APP-03 | Dự báo một đơn, trả điểm rủi ro và cờ cảnh báo với điều kiện score ≥ **0,07923154557075505**. |
| APP-04 | Dự báo hàng loạt từ CSV UTF-8, hỗ trợ BOM, giữ thứ tự. Cung cấp CSV mẫu ba đơn giả lập, gồm trường hợp thiếu biến. |
| APP-05 | Dùng `explain_log_odds()` của TASK 14 để trình bày intercept, chiều và đóng góp log-odds của từng biến, kèm cờ imputation. Có giải thích cho dự báo đơn và từng dòng được chọn trong kết quả CSV. |
| APP-06 | Truy xuất 12 CSV/PNG tổng hợp đã lưu từ EDA, Final Test, hậu kiểm, Sensitivity, Ablation, What-if và Explainability. Danh mục xác minh SHA-256 của từng tệp. Chức năng dùng giá trị đã lưu. |
| APP-07 | Xuất CSV kết quả gồm `row_number`, bảy trường đầu vào, `risk_score`, `flagged_at_official_threshold`, `official_threshold`. |
| APP-08 | Giờ và cờ cuối tuần bắt buộc theo Feature Contract. Ô trống ở năm trường còn lại giữ missing đến preprocessing đã fit. Một dòng sai làm ứng dụng từ chối cả tệp và báo vị trí lỗi. |
| APP-09 | Kiểm tra dự báo đơn/hàng loạt nhất quán, giải thích tái tạo score, phiên Streamlit mô phỏng hiển thị dữ liệu và lỗi, tải lên và xuất CSV, server thật trên loopback trả HTTP 200 cho trang gốc và health endpoint. |

Score của ứng dụng là **điểm rủi ro của mô hình**, chưa được calibration thành xác suất giao trễ thực tế. Set B là conditional snapshot với 2 CONFIRMED, 3 ASSUMED và 2 UNKNOWN. Kết quả dựa trên Olist Brazil lịch sử và có giới hạn tổng quát hóa. Ứng dụng giữ các cảnh báo này cùng ngưỡng gốc. [Feature Contract](../../feature_specification.md) · [Decision Log](../../decisions/DECISION_LOG.md)

## Chạy local trên Windows

Chạy tại thư mục gốc `D:\olist-delivery-delay-prediction`. Cần Python **3.12.10 x64** trong `.venv` và các artifact LR-B-before đã xác minh. Layer Streamlit khóa **1.68.0** với 27 phụ thuộc bổ sung. `pip check` báo không có phụ thuộc lỗi. Bộ pin nghiên cứu tiếp tục được dùng qua `-r requirements.txt`. [Lock môi trường Streamlit](../../../requirements-streamlit.txt) · [Streamlit trên PyPI](https://pypi.org/project/streamlit/1.68.0/)

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-streamlit.txt
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address=127.0.0.1 --server.headless=true --browser.gatherUsageStats=false
```

Mở `http://127.0.0.1:8501`. Có thể nhập một đơn hoặc tải CSV mẫu lên, chọn dự báo rồi tải kết quả. CSV dùng dấu phẩy phân cột và dấu chấm thập phân. Đơn vị lần lượt dùng giờ 0–23, cờ 0/1, km, BRL, số dòng mặt hàng, g và cm³. Chiều dài tuyến hoặc số đo ở đơn vị khác cần quy đổi hoặc xác định đúng đặc trưng trước khi nhập. Cột hợp lệ có thể đổi thứ tự. [CSV mẫu](../../../examples/prediction_input.csv) · [Danh mục kết quả](../../../configs/streamlit_research_catalog.json)

## Kiểm thử và bàn giao

**13/13 kiểm thử đạt, bao phủ APP-01–APP-09.** Với ba đơn từ CSV mẫu, score lần lượt khoảng 0,054301, 0,057749 và 0,085722. Chỉ dòng 3 đạt ngưỡng cảnh báo. Dự báo từng đơn khớp dự báo hàng loạt trong dung sai `1e-14`. Các test dùng dữ liệu đầu vào giả lập, artifact đã khóa và bảng tổng hợp. [Kết quả kiểm tra](../../../results/streamlit_core/verification.json) · [Manifest TASK 15](../../../results/streamlit_core/manifest.json)

Logic nằm trong `src/streamlit_core/` và độc lập với harness `streamlit_app.py`. Harness chỉ kiểm chứng các chức năng local. W16 vẫn DEFERRED và TASK 16 chưa bắt đầu. [Điểm vào Streamlit](../../../streamlit_app.py) · [Kiểm thử](../../../tests/test_streamlit_core.py)
