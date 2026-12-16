# TASK ROADMAP

Dự án gồm các TASK 00–20 thuộc 7 giai đoạn. TASK 19 được chia thành các bước riêng theo DEC-072.

Từ TASK 02 đến TASK 17, nghiệm thu, dọn dẹp và kiểm thử sau mỗi TASK để đóng `CLOSED_LOCAL` theo DEC-030–DEC-032. Chỉ commit và push tổng hợp sau khi TASK 17 được nghiệm thu. TASK 00–01 đã CLOSED. TASK 18–19 có quy trình đồng bộ riêng khi triển khai.

Từ TASK 08, một chỉ thị có thể gộp đóng TASK đã được duyệt và triển khai TASK tiếp theo. Việc xác minh ưu tiên bằng chứng đã có và các kiểm tra liên quan đến thay đổi theo DEC-062–DEC-064. [Decision Log](decisions/DECISION_LOG.md)

### GIAI ĐOẠN 1 — KHỞI TẠO VÀ XÁC ĐỊNH BÀI TOÁN

**TASK 00 — Khởi tạo dự án**

PRE-00 đã được nghiệm thu và đóng. TASK 00 đã được giao triển khai. Kết quả và trạng thái nghiệm thu xem tại [báo cáo TASK 00](task_reports/TASK_00_REPORT.md).

- Kiểm tra môi trường làm việc.
- Kiểm tra repository và Git.
- Thiết lập cấu trúc thư mục.
- Thiết lập môi trường Python.
- Xây dựng quy định thực hiện dự án.
- Khởi tạo AI Use Log, Contribution Log và Decision Log.

**TASK 01 — Xác định bài toán nghiên cứu**

Sinh viên đã nghiệm thu đặc tả và phê duyệt DEC-027–DEC-029. Xem [báo cáo TASK 01](task_reports/task_01/TASK_01_REPORT.md) để theo dõi việc đóng TASK.

- Xác định bối cảnh, mục tiêu và câu hỏi nghiên cứu.
- Xác định Target và thời điểm dự báo.
- Xác định phạm vi, đối tượng sử dụng và giới hạn nghiên cứu.
- Đối chiếu bản đăng ký với yêu cầu giảng viên.

### GIAI ĐOẠN 2 — THU THẬP VÀ PHÂN TÍCH DỮ LIỆU

**TASK 02 — Thu thập và khảo sát dữ liệu**

Trạng thái `CLOSED_LOCAL`. Đã nghiệm thu phạm vi sáu bảng và Olist Kaggle Version 2 theo DEC-033. Xem [báo cáo TASK 02](task_reports/task_02/TASK_02_REPORT.md) và [W18–W23](decisions/DECISION_LOG.md#w09w16-và-w18w23-chờ-quyết-định-kỹ-thuật) cho phần xử lý tại các TASK sau.

- Thu thập dataset.
- Kiểm tra schema, khóa, quan hệ và chất lượng dữ liệu.
- Xây dựng Data Card và Data Dictionary.
- Phân tích nguồn gốc, giấy phép, quyền riêng tư và rủi ro đạo đức.

**TASK 03 — Exploratory Data Analysis**

Trạng thái `CLOSED_LOCAL`. Sinh viên nghiệm thu 14 phát hiện, 13 CSV và 7 biểu đồ. DEC-034 khóa ngày lịch làm tham chiếu EDA và giữ timestamp đối chiếu. Bảy đặc trưng ứng viên chuyển tiếp để xác minh tại TASK 05. [Báo cáo đóng TASK 03](task_reports/task_03/TASK_03_REPORT.md)

- Thống kê mô tả.
- Phân tích phân bố dữ liệu.
- Kiểm tra missing values, outliers và tương quan.
- Khảo sát tỷ lệ giao trễ.
- Trực quan hóa và phát hiện các vấn đề cần xử lý.
- EDA đã quan sát toàn kỳ để mô tả. Kiểm chứng lại các giả thuyết dùng cho quyết định mô hình trên dữ liệu phát triển theo TASK 06. Dành nhãn Test cho đánh giá cuối.

**TASK 04 — Tiền xử lý và tích hợp dữ liệu**

Trạng thái `CLOSED_LOCAL`. Đã nghiệm thu `clean_orders.csv` với 96.470 đơn, hai bảng hỗ trợ và các kiểm thử. DEC-035–DEC-040 đã LOCKED. W11 và W19 tiếp tục tại TASK 05 về áp dụng tọa độ và tổng hợp khoảng cách. [Giao thức](data_cleaning_protocol.md) · [Báo cáo TASK 04](task_reports/task_04/TASK_04_REPORT.md)

- Làm sạch dữ liệu.
- Kiểm tra tính hợp lệ của mốc thời gian.
- Xử lý dữ liệu trùng lặp.
- Tích hợp các bảng.
- Tổng hợp về cấp đơn hàng.
- Xây dựng Target.
- Xuất `clean_orders.csv`.

**TASK 05 — Feature Engineering**

TASK 05 đã đóng `CLOSED_LOCAL`. DEC-041–DEC-045 đã LOCKED. Set A dùng hai biến Confirmed làm đối chứng. Set B có bảy biến và là phạm vi nghiên cứu chính có điều kiện. TASK 06 đã khóa giao thức. [Báo cáo TASK 05](task_reports/task_05/TASK_05_REPORT.md)

- Xây dựng các đặc trưng.
- Kiểm tra tính khả dụng tại thời điểm dự báo.
- Kiểm tra Data Leakage.
- Xây dựng Feature Dictionary.
- Chuẩn bị Feature Dataset.

### GIAI ĐOẠN 3 — THIẾT KẾ VÀ XÂY DỰNG MÔ HÌNH

**TASK 06 — Thiết lập thực nghiệm**

TASK 06 đã đóng CLOSED_LOCAL. DEC-046–DEC-061 đã LOCKED. DEC-057 yêu cầu mô hình chính Set B vượt Baseline và đối chứng tốt nhất Set A theo AP trên Effective Validation. DEC-059 giữ một phiên Final Test chung cho tám cấu hình ML và Baseline. Test hiện LOCKED. [Giao thức](experimental_protocol.md) · [Báo cáo TASK 06](task_reports/task_06/TASK_06_REPORT.md)

- Time-based Split.
- Cross-validation.
- Kiểm soát Label Availability.
- Xây dựng preprocessing pipeline.
- Xác định metrics và tiêu chí lựa chọn mô hình.
- Thiết lập seed, phiên bản thư viện và giao thức thực nghiệm.
- Khóa tập Test.

**TASK 07 — Xây dựng Baseline**

**CLOSED_LOCAL sau PASS — APPROVED.** Sinh viên nghiệm thu Baseline dùng chung A/B, kết quả Effective Validation, hai ngưỡng, model artifact, benchmark và tái lập. TASK 08 chờ phê duyệt riêng. [Báo cáo TASK 07](task_reports/task_07/TASK_07_REPORT.md)

- Majority Class Baseline.
- Đánh giá hiệu quả tối thiểu.
- Lưu kết quả làm mốc so sánh.

**TASK 08 — Huấn luyện các mô hình**

**CLOSED_LOCAL sau PASS — APPROVED.** EXP-02 có đủ tám cấu hình mặc định trên A/B và bằng chứng Before Tuning. [Báo cáo TASK 08](task_reports/task_08/TASK_08_REPORT.md)

- Logistic Regression.
- Decision Tree.
- Random Forest.
- LightGBM.
- Lưu kết quả trước tuning.

**TASK 09 — Hyperparameter Tuning**

EXP-03–05 **APPROVED**. TASK 09 **CLOSED_LOCAL** với 188/192 trial CV hoàn thành, 4 timeout được nghiệm thu và 16/16 ứng viên After Tuning. Test vẫn LOCKED. [Báo cáo TASK 09](task_reports/task_09/TASK_09_REPORT.md)

- Thiết kế không gian tìm kiếm tham số.
- Xử lý mất cân bằng dữ liệu.
- Tối ưu hyperparameter.
- Phân tích threshold trên Validation.
- Lưu kết quả trước và sau tối ưu.

**TASK 10 — Lựa chọn mô hình chính**

**CLOSED_LOCAL sau nghiệm thu.** DEC-065 và Selection giữ LOCKED. LR-A-before là đối chứng Set A, LR-B-before là mô hình chính Set B. [Báo cáo TASK 10](task_reports/task_10/TASK_10_REPORT.md) · [Final Selection Manifest](../model_selection_manifest.json)

- So sánh các mô hình trên Validation.
- Phân tích hiệu quả, độ ổn định và chi phí tính toán.
- Xác định mô hình chính.
- Chốt hyperparameter, preprocessing pipeline và threshold.
- Khóa toàn bộ quyết định trước khi đánh giá Test.

### GIAI ĐOẠN 4 — ĐÁNH GIÁ, PHÂN TÍCH VÀ GIẢI THÍCH

**TASK 11 — Đánh giá và so sánh kết quả**

**CLOSED_LOCAL sau nghiệm thu.** EXP-10 đã đánh giá đủ chín cấu hình trên 14.471 đơn và khóa lại Test. [Báo cáo TASK 11](task_reports/task_11/TASK_11_REPORT.md)

- Đánh giá cuối cùng trên Test.
- So sánh Baseline và bốn mô hình.
- Xuất metrics CSV.
- Vẽ Confusion Matrix, PR Curve và ROC Curve.
- Phân tích thời gian, độ phức tạp và khả năng giải thích.

**TASK 12 — Phân tích lỗi và độ nhạy**

**CLOSED_LOCAL.** Sinh viên đã nghiệm thu EA-01–EA-06. Quyền hậu kiểm DEC-066 đã đóng và Test giữ EVALUATED_LOCKED. [Báo cáo TASK 12](task_reports/task_12/TASK_12_REPORT.md) · [Hồ sơ đóng TASK 12](task_reports/task_12/approval.json)

- Phân tích False Positive và False Negative.
- Phân tích các trường hợp mô hình dự báo sai.
- Phân tích độ nhạy với threshold và hyperparameter.
- Thảo luận tác động đối với hoạt động logistics.

**TASK 13 — Thí nghiệm tự thiết kế**

**CLOSED_LOCAL.** EXP-06 hoàn thành AB-01–AB-05 trên development với ba lượt fit mới. EXP-08 hoàn thành 3.256 cặp What-if dùng Main Model đã khóa. DEC-067 giải quyết W15. [Báo cáo TASK 13](task_reports/task_13/TASK_13_REPORT.md) · [Hồ sơ đóng TASK 13](task_reports/task_13/approval.json)

- Xác định giả thuyết nghiên cứu.
- Thiết kế Ablation Study.
- Thực hiện What-if Analysis nếu phù hợp.
- Kiểm soát các biến thực nghiệm.
- Phân tích và giải thích kết quả.

**TASK 14 — Giải thích mô hình và thảo luận**

**CLOSED_LOCAL.** Sinh viên đã nghiệm thu EX-01–EX-07. [Báo cáo TASK 14](task_reports/task_14/TASK_14_REPORT.md) · [Hồ sơ đóng TASK 14](task_reports/task_14/approval.json)

- Feature Importance.
- Model Explainability.
- SHAP nếu phù hợp.
- Business Insights.
- Hạn chế và rủi ro.
- So sánh nghiên cứu liên quan.
- Đề xuất hướng cải thiện.

Lưu ý: Mặc dù TASK 12–13 được trình bày sau TASK 11 theo nhóm nội dung báo cáo, các phần thực nghiệm phục vụ lựa chọn hoặc thay đổi mô hình phải được thực hiện trên dữ liệu phát triển trước khi mở Test. Phải đề xuất thứ tự thực thi chi tiết phù hợp tại TASK 06.

### GIAI ĐOẠN 5 — PHÁT TRIỂN STREAMLIT

**TASK 15 — Xây dựng chức năng ứng dụng**

**CLOSED_LOCAL.** Sinh viên đã nghiệm thu APP-01–APP-09. [Báo cáo TASK 15](task_reports/task_15/TASK_15_REPORT.md) · [Hồ sơ đóng TASK 15](task_reports/task_15/approval.json)

- Tích hợp dữ liệu.
- Tích hợp kết quả phân tích.
- Tích hợp kết quả thực nghiệm.
- Xây dựng inference pipeline.
- Chuẩn bị các chức năng nghiệp vụ độc lập với giao diện.

**TASK 16 — Thiết kế giao diện Streamlit**

**CLOSED_LOCAL.** Sinh viên đã duyệt giao diện ba trang phiên bản cuối theo DEC-071. W16 RESOLVED. Giao diện dùng lại APP-01–APP-09 và sử dụng các kết quả nghiên cứu đã lưu. [Báo cáo TASK 16](task_reports/task_16/TASK_16_REPORT.md) · [Hồ sơ đóng TASK 16](task_reports/task_16/approval.json)

### GIAI ĐOẠN 6 — KIỂM THỬ VÀ TÁI LẬP

**TASK 17 — Kiểm thử toàn bộ dự án**

**CLOSED theo DEC-032 sau xác minh đồng bộ.** Sinh viên đã nghiệm thu 10 PASS, 0 FAIL, 0 BLOCKED. Mốc tổng hợp bao gồm TASK 02–17. [Báo cáo TASK 17](task_reports/task_17/TASK_17_REPORT.md)

- Kiểm tra dữ liệu.
- Kiểm tra pipeline.
- Kiểm tra mô hình và metrics.
- Kiểm tra biểu đồ.
- Kiểm tra chức năng Streamlit.
- Kiểm tra Data Leakage.
- Kiểm tra khả năng tái lập trên môi trường mới.
- Hoàn thiện requirements.txt và hướng dẫn chạy dự án.
- Kiểm tra đầy đủ yêu cầu giảng viên.
- Sau khi sinh viên nghiệm thu TASK 17, kiểm tra tổng thể TASK 02–17, pipeline, Streamlit và khả năng tái lập. Dọn dẹp, rà bí mật/dung lượng, commit tổng hợp, push `origin/main` một lần và xác minh SHA cùng working tree.

### GIAI ĐOẠN 7 — HOÀN THIỆN VÀ BẢO VỆ ĐỒ ÁN

**TASK 18 — Hoàn thiện báo cáo và sản phẩm nộp**

**PROVISIONALLY_COMPLETED.** Bản TASK 18 đã ghi nhận 70 trang. Bản cập nhật 67 trang sau rà soát TASK 19.8 đang chờ sinh viên nghiệm thu. [Báo cáo TASK 18](task_reports/task_18/TASK_18_REPORT.md) · [Manifest bản hiện hành](task_reports/task_18/manifest.json)
- Tổng hợp kết quả nghiên cứu.
- Chuẩn hóa mã nguồn, dữ liệu và tài liệu.
- Hoàn thiện tài liệu tham khảo APA 7th.
- Hoàn thiện AI Use Log và Contribution Log.
- Chuẩn bị đầy đủ sản phẩm nộp.

**TASK 19 — Bổ sung dữ liệu và chế độ minh họa Việt Nam**

- TASK 19.1 — **APPROVED**, phương án đã chốt theo DEC-072.
- TASK 19.2 — **CLOSED_LOCAL**, đã nghiệm thu VN-DATA-01–06. [Báo cáo TASK 19.2](task_reports/task_19/TASK_19_2_REPORT.md)
- TASK 19.3 — **CLOSED_LOCAL**, đã nghiệm thu 1.122 tuyến liên tỉnh có hướng từ OSRM và tỷ giá FX-01 tháng 12/2026 theo DEC-073. [Báo cáo TASK 19.3](task_reports/task_19/TASK_19_3_REPORT.md)
- TASK 19.4 — **CLOSED_LOCAL**, đã nghiệm thu lớp chuyển đổi đầu vào và suy luận Việt Nam dùng mô hình đã khóa. [Báo cáo TASK 19.4](task_reports/task_19/TASK_19_4_REPORT.md)
- TASK 19.5 — **CLOSED_LOCAL**, đã nghiệm thu EXP11–EXP15 theo thiết kế đã khóa và xác minh tái lập. [Báo cáo TASK 19.5](task_reports/task_19/TASK_19_5_REPORT.md)
- TASK 19.6 — **CLOSED_LOCAL**, đã nghiệm thu tích hợp dự báo một đơn Việt Nam vào Trang 3 và kiểm thử trên Edge local. [Báo cáo TASK 19.6](task_reports/task_19/TASK_19_6_REPORT.md)
- TASK 19.7 — **CLOSED_LOCAL**, đã nghiệm thu kiểm thử runtime độc lập và Edge offline. Kiểm tra tắt daemon toàn máy chưa thực hiện vì còn container dự án khác. [Báo cáo TASK 19.7](task_reports/task_19/TASK_19_7_REPORT.md)
- TASK 19.8 — **READY_FOR_REVIEW**. Đã cập nhật bản Word và PDF 67 trang, xác minh EXP11–EXP15 và ghi nhận phương án kiểm thử offline đã được chấp thuận. [Hồ sơ nghiệm thu](task_reports/task_19/TASK_19_8_REPORT.md)

**TASK 20 — Slide, video demo và chuẩn bị phản biện**

- Chuẩn bị nội dung thuyết trình 10–15 phút.
- Chuẩn bị slide PowerPoint (PPTX).
- Chuẩn bị kịch bản demo Streamlit.
- Chuẩn bị video demo bắt buộc theo DEC-029, chuyển sang TASK 20 theo DEC-072.
- TASK 20.2 — **APPROVED**. Đã duyệt video demo 4 phút với giọng Nam Minh. [Phụ đề và hồ sơ nghiệm thu](task_reports/task_20/demo/TASK_20_2_REPORT.md)
- Xây dựng bộ câu hỏi và câu trả lời phục vụ vấn đáp cá nhân.

Chuyển TASK sau khi TASK hiện tại đã được nghiệm thu và đóng theo [MASTER CONTEXT](MASTER_CONTEXT.md#17-nghiệm-thu-và-đóng-task).
