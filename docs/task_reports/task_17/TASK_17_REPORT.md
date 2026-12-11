# TASK 17 — Kiểm thử và hoàn thiện kỹ thuật toàn hệ thống

**Nghiệm thu 11/12/2026 · CLOSED khi xác minh đồng bộ theo DEC-032**

TASK 16 đã **CLOSED_LOCAL** sau khi sinh viên duyệt giao diện cuối của cả ba trang. DEC-071 ghi nhận thiết kế, nguồn số liệu hiển thị và hành vi nhập liệu đã duyệt. Đã kiểm tra 40 tham chiếu artifact của giao diện và tái sử dụng bằng chứng kiểm thử chức năng. [Hồ sơ đóng TASK 16](../task_16/approval.json) · [DEC-071](../../decisions/DECISION_LOG.md)

## Kết quả kiểm thử

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| 01. Cấu trúc, mã, dữ liệu và hồ sơ | PASS | Kiểm kê chín tệp Olist gốc, dữ liệu xử lý, split, mã nguồn, tài liệu và các manifest nghiên cứu. Kiểm tra cú pháp 81 tệp Python và xác minh SHA-256 của 426 tệp, cùng 2.548 tệp nhật ký tuning. |
| 02. Mô hình và giao thức đã khóa | PASS | LR-B-before, preprocessing và ngưỡng `0.07923154557075505` khớp Final Selection Manifest. Result Manifest, Test Guard, Analysis Manifest và manifest hậu kiểm khớp SHA-256 đã lưu. |
| 03. Ba trang Streamlit | PASS | Kiểm thử trên Microsoft Edge ở 1.440 × 1.000. Tổng quan hiển thị giới thiệu, bốn KPI, so sánh và lý do chọn mô hình. Phân tích giữ giới hạn 1–2 đặc trưng, chọn/bỏ cột và sáu chuyên mục. Dự báo kiểm tra tạo dữ liệu ngẫu nhiên, kết luận, giải thích, chọn đơn trong bảng, tải CSV và xuất CSV tiếng Việt. |
| 04. Suy luận và kiểm tra đầu vào | PASS | Hai CSV mẫu Việt/Anh trả đúng 20 kết quả trùng điểm và nhãn. Dự báo đơn lẻ và hàng loạt khớp nhãn, sai khác điểm tối đa `4,16 × 10⁻¹⁷` ở phép đối chiếu trực tiếp. Đã kiểm tra thiếu tối đa hai biến, trường bắt buộc, dữ liệu không hợp lệ, xóa kết quả cũ và gợi ý theo bối cảnh. |
| 05. Số liệu hiển thị | PASS | 28 tổ hợp và 687 dòng nhóm khớp dữ liệu giao diện. Đối chiếu AP và Recall của mô hình chính với bảng đã lưu. Tỷ lệ giao trễ thực tế, tỷ lệ được gắn cờ và điểm rủi ro dùng các đại lượng riêng. |
| 06. Môi trường, phụ thuộc và tái lập | PASS | Python 3.12.10 x64, Streamlit 1.68.0 và 46 phiên bản pin đã xác minh. Môi trường ảo tạo mới đạt `pip check`, 34/34 kiểm thử ứng dụng và HTTP 200 khi khởi động. Hai tệp dữ liệu giao diện được tái tạo trong bộ nhớ và khớp từng byte. |
| 07. README và hướng dẫn | PASS | Đã bổ sung điều kiện chạy từ bản clone, lệnh kiểm thử, cấu trúc dự án và nguồn Olist. |
| 08. Dọn dẹp có kiểm tra | PASS | Xóa 10 tệp bytecode Python bị ignore, giải phóng 135.156 byte. Giữ 13 cụm tệp giống nội dung vì các tệp thuộc hồ sơ thực nghiệm riêng. Giữ toàn bộ nhật ký, kể cả bốn trial tuning hết thời gian. |
| 09. Tệp dự kiến công khai | PASS | Quét tên tệp, mẫu credential, đường dẫn cá nhân, cột và định danh cấp bản ghi trong CSV. Kiểm tra 114 artifact riêng tư đang bị ignore. Tệp lớn nhất trong danh sách rà soát khoảng 5,19 MB. |
| 10. Bộ kiểm thử tổng hợp | PASS | 112/112 unittest, kịch bản Edge và audit toàn hệ thống đều đạt. |

**Tổng hợp 10 PASS, 0 FAIL, 0 BLOCKED.** [Kết quả kiểm thử](test_results.json) · [Chi tiết audit](verification.json) · [Danh sách dọn dẹp](cleanup.json) · [Manifest](manifest.json)

## Đối chiếu số liệu và giới hạn tái lập

- **Tổng quan.** Nghiên cứu có 96.470 đơn, bốn thuật toán, bảy đặc trưng và mô hình chính Logistic Regression. AP của LR-B-before là 0,075349 trên Effective Validation và 0,038755 theo kết quả Final Test đã lưu. Các con số phản ánh hai tập đánh giá khác nhau. [Final Selection Manifest](../../../model_selection_manifest.json) · [Báo cáo Final Test](../task_11/TASK_11_REPORT.md)
- **Phân tích.** Trên 12.541 đơn Effective Validation, 537 đơn trễ thực tế (4,28%) và 1.722 đơn được mô hình gắn cờ (13,73%). Điểm rủi ro trung bình là 6,66/100, chưa hiệu chỉnh thành xác suất thực tế. Biểu đồ nhóm dùng tỷ lệ được gắn cờ, tính từ số cảnh báo chia tổng số đơn tương ứng. Dữ liệu phân nhóm đã xử lý thiếu theo preprocessing, giữ đơn vị ban đầu. [Đối chiếu nguồn dữ liệu](verification.json)
- **Dự báo.** Cả hai chế độ dùng chung mô hình, pipeline và nhãn từ điểm chưa làm tròn. Giải thích phân biệt giá trị thực tế với trung vị imputation, và đề xuất hành động theo ngữ cảnh. Phạm vi áp dụng của Set B giữ các giả định đã ghi trong Feature Contract. [Hướng dẫn chạy](../../../README.md#chạy-olist-analytics) · [Giao thức](../../experimental_protocol.md)
- **Tái lập.** Đã kiểm chứng cài lại môi trường và tái tạo bảng nhóm cùng tập mẫu ngẫu nhiên từ dữ liệu development và dự báo đã lưu. Bản clone công khai cần các tệp local đã duyệt để chạy đầy đủ. 12 mục dữ liệu thuộc diện khóa được đối chiếu qua manifest, sự hiện diện và kích thước, giữ nguyên giới hạn đọc cấp bản ghi. Selection còn **LOCKED**, Test còn **EVALUATED_LOCKED**, quyền hậu kiểm DEC-066 còn **CLOSED**. [Chi tiết audit](verification.json)

## Xử lý phát hiện và Git

Đã đồng bộ các trạng thái và hướng dẫn cũ trong hồ sơ, cập nhật bằng chứng ảnh sau lượt Edge và tạo trình kiểm tra độc lập `tests/verify_system.py`. Chạy Matplotlib trong sandbox tạo cảnh báo thư mục mặc định không ghi được, thư viện dùng thư mục tạm và kiểm thử vẫn đạt. Qua kiểm thử chưa phát hiện lỗi cần sửa trong ứng dụng đã duyệt. Các bảng dữ liệu, mô hình và bằng chứng thực nghiệm được giữ lại.

Sinh viên đã duyệt 10 PASS, 0 FAIL, 0 BLOCKED. Để đóng TASK 17, tái sử dụng bằng chứng đã xác minh, kiểm tra lại tính toàn vẹn và rà lần cuối dữ liệu riêng tư, credential, tệp bị ignore và tệp rác. `.gitattributes` bảo toàn byte khi Git lưu và checkout tệp văn bản, để SHA-256 đã ghi vẫn tái lập trên Windows.

Mốc đồng bộ tổng hợp TASK 02–17 có message `chore(task-02-17): synchronize verified Olist project`. Branch đích là `main` của `ThanhHang2503/olist-delivery-delay-prediction`. Trước đồng bộ, HEAD và SHA đọc trực tiếp trên GitHub cùng là `e38646219d793c2c2570862c7571c23557b51c15`. Hồ sơ này nằm trong commit tổng hợp. SHA cuối và kết quả đối chiếu working tree được ghi trong xác nhận đóng sau push để giữ đúng một commit và một lần push.

Để tái lập, giữ local dữ liệu Olist gốc, dữ liệu xử lý và split theo thời gian, model và preprocessing `.joblib`, dự báo cấp đơn hàng đã lưu và pool tạo mẫu Effective Train. Giữ snapshot DEC-066 và các tệp Test cấp đơn hàng theo quyền truy cập đã khóa. Hai tài liệu căn cứ của giảng viên tiếp tục lưu local. [Hướng dẫn chạy](../../../README.md#chạy-olist-analytics) · [Chi tiết cấu hình ignore](../../../.gitignore)
