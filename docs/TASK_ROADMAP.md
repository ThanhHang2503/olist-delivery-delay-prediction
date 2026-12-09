# TASK ROADMAP

Dự án được chia thành 20 TASK, thuộc 7 giai đoạn.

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

- Thu thập dataset.
- Kiểm tra schema, khóa, quan hệ và chất lượng dữ liệu.
- Xây dựng Data Card và Data Dictionary.
- Phân tích nguồn gốc, giấy phép, quyền riêng tư và rủi ro đạo đức.

**TASK 03 — Exploratory Data Analysis**

- Thống kê mô tả.
- Phân tích phân bố dữ liệu.
- Kiểm tra missing values, outliers và tương quan.
- Khảo sát tỷ lệ giao trễ.
- Trực quan hóa và phát hiện các vấn đề cần xử lý.
- Giới hạn EDA phục vụ quyết định mô hình trong dữ liệu phát triển; không khai thác Test để lựa chọn phương pháp.

**TASK 04 — Tiền xử lý và tích hợp dữ liệu**

- Làm sạch dữ liệu.
- Kiểm tra tính hợp lệ của mốc thời gian.
- Xử lý dữ liệu trùng lặp.
- Tích hợp các bảng.
- Tổng hợp về cấp đơn hàng.
- Xây dựng Target.
- Xuất `clean_orders.csv`.

**TASK 05 — Feature Engineering**

- Xây dựng các đặc trưng.
- Kiểm tra tính khả dụng tại thời điểm dự báo.
- Kiểm tra Data Leakage.
- Xây dựng Feature Dictionary.
- Chuẩn bị Feature Dataset.

### GIAI ĐOẠN 3 — THIẾT KẾ VÀ XÂY DỰNG MÔ HÌNH

**TASK 06 — Thiết lập thực nghiệm**

- Time-based Split.
- Cross-validation.
- Kiểm soát Label Availability.
- Xây dựng preprocessing pipeline.
- Xác định metrics và tiêu chí lựa chọn mô hình.
- Thiết lập seed, phiên bản thư viện và giao thức thực nghiệm.
- Khóa tập Test.

**TASK 07 — Xây dựng Baseline**

- Majority Class Baseline.
- Đánh giá hiệu quả tối thiểu.
- Lưu kết quả làm mốc so sánh.

**TASK 08 — Huấn luyện các mô hình**

- Logistic Regression.
- Decision Tree.
- Random Forest.
- LightGBM.
- Lưu kết quả trước tuning.

**TASK 09 — Hyperparameter Tuning**

- Thiết kế không gian tìm kiếm tham số.
- Xử lý mất cân bằng dữ liệu.
- Tối ưu hyperparameter.
- Phân tích threshold trên Validation.
- Lưu kết quả trước và sau tối ưu.

**TASK 10 — Lựa chọn mô hình chính**

- So sánh các mô hình trên Validation.
- Phân tích hiệu quả, độ ổn định và chi phí tính toán.
- Xác định mô hình chính.
- Chốt hyperparameter, preprocessing pipeline và threshold.
- Khóa toàn bộ quyết định trước khi đánh giá Test.

### GIAI ĐOẠN 4 — ĐÁNH GIÁ, PHÂN TÍCH VÀ GIẢI THÍCH

**TASK 11 — Đánh giá và so sánh kết quả**

- Đánh giá cuối cùng trên Test.
- So sánh Baseline và bốn mô hình.
- Xuất metrics CSV.
- Vẽ Confusion Matrix, PR Curve và ROC Curve.
- Phân tích thời gian, độ phức tạp và khả năng giải thích.

**TASK 12 — Phân tích lỗi và độ nhạy**

- Phân tích False Positive và False Negative.
- Phân tích các trường hợp mô hình dự báo sai.
- Phân tích độ nhạy với threshold và hyperparameter.
- Thảo luận tác động đối với hoạt động logistics.

**TASK 13 — Thí nghiệm tự thiết kế**

- Xác định giả thuyết nghiên cứu.
- Thiết kế Ablation Study.
- Thực hiện What-if Analysis nếu phù hợp.
- Kiểm soát các biến thực nghiệm.
- Phân tích và giải thích kết quả.

**TASK 14 — Giải thích mô hình và thảo luận**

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

- Tích hợp dữ liệu.
- Tích hợp kết quả phân tích.
- Tích hợp kết quả thực nghiệm.
- Xây dựng inference pipeline.
- Chuẩn bị các chức năng nghiệp vụ độc lập với giao diện.

**TASK 16 — Thiết kế giao diện Streamlit**

- Chờ tôi cung cấp yêu cầu giao diện.
- Đề xuất phương án thiết kế.
- Chỉ triển khai sau khi được duyệt.
- Kiểm tra tính nhất quán giữa ứng dụng và kết quả nghiên cứu.

### GIAI ĐOẠN 6 — KIỂM THỬ VÀ TÁI LẬP

**TASK 17 — Kiểm thử toàn bộ dự án**

- Kiểm tra dữ liệu.
- Kiểm tra pipeline.
- Kiểm tra mô hình và metrics.
- Kiểm tra biểu đồ.
- Kiểm tra chức năng Streamlit.
- Kiểm tra Data Leakage.
- Kiểm tra khả năng tái lập trên môi trường mới.
- Hoàn thiện requirements.txt và hướng dẫn chạy dự án.
- Kiểm tra đầy đủ yêu cầu giảng viên.

### GIAI ĐOẠN 7 — HOÀN THIỆN VÀ BẢO VỆ ĐỒ ÁN

**TASK 18 — Hoàn thiện báo cáo và sản phẩm nộp**

- Chờ sinh viên cung cấp mẫu báo cáo của giảng viên, sau đó hoàn thiện DOCX/PDF.
- Tổng hợp kết quả nghiên cứu.
- Chuẩn hóa mã nguồn, dữ liệu và tài liệu.
- Hoàn thiện tài liệu tham khảo APA 7th.
- Hoàn thiện AI Use Log và Contribution Log.
- Chuẩn bị đầy đủ sản phẩm nộp.

**TASK 19 — Slide, Demo và vấn đáp**

- Chuẩn bị nội dung thuyết trình 10–15 phút.
- Chuẩn bị slide PowerPoint (PPTX).
- Chuẩn bị kịch bản demo Streamlit.
- Chuẩn bị video demo bắt buộc của dự án theo DEC-029. Chốt thời lượng, kịch bản chi tiết và phương pháp quay tại TASK 19.
- Xây dựng bộ câu hỏi và câu trả lời phục vụ vấn đáp cá nhân.

Chuyển TASK sau khi TASK hiện tại đã được nghiệm thu và đóng theo [MASTER CONTEXT](MASTER_CONTEXT.md#17-nghiệm-thu-và-đóng-task).
