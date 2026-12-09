# Decision Log

Bùi Thị Thanh Hằng xác nhận DEC-001–DEC-026 là **LOCKED** trong chỉ thị triển khai TASK 00 ngày 2026-12-09. Nguồn phê duyệt bên dưới là văn bản giao việc trong chat dự án ngày đó. W08 được thực hiện theo DEC-016–DEC-019. Các mục “Lý do” tóm lược mục tiêu trong [MASTER CONTEXT](../MASTER_CONTEXT.md) và chỉ thị TASK 00.

| Decision ID | Nội dung | Lý do | Trạng thái | Nguồn phê duyệt | Ngày phê duyệt | TASK liên quan |
| --- | --- | --- | --- | --- | --- | --- |
| DEC-001 | Thực hiện quy trình 20 TASK. | Gắn từng sản phẩm với một mốc kiểm tra và nghiệm thu. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00–19 |
| DEC-002 | Giữ nguyên đề tài trong DangKyDeTai.docx. | Giữ mục tiêu nghiên cứu đã đăng ký. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 01 |
| DEC-003 | Sử dụng bộ dữ liệu Olist. | Dữ liệu công khai có thông tin về đơn và các mốc giao hàng. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 02 |
| DEC-004 | Dự báo ngay tại thời điểm tạo đơn hàng. | Đánh giá khả năng cảnh báo sớm. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 01, 05–06 |
| DEC-005 | Dùng Majority Class Baseline, Logistic Regression, Decision Tree, Random Forest và LightGBM. | Đáp ứng cấu hình đề xuất cho phân loại và so sánh các phương pháp trên cùng giao thức. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 07–11 |
| DEC-006 | Chia theo thời gian 70/15/15. | Đánh giá khả năng tổng quát trên các đơn được tạo ở giai đoạn sau. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 06 |
| DEC-007 | Dùng Time-series Cross-validation. | Tuning trên Train theo trật tự thời gian. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 06, 09 |
| DEC-008 | Dùng Average Precision làm chỉ số đánh giá chính. | Đánh giá khả năng xếp hạng lớp giao trễ trong bài toán mất cân bằng. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 06, 10–11 |
| DEC-009 | Thực hiện Ablation Study, What-if và Sensitivity Analysis. | Đo đóng góp nhóm đặc trưng và phản ứng của mô hình trước các thay đổi. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 12–13 |
| DEC-010 | Bổ sung Data Card, AI Use Log và Contribution Log. | Truy vết dữ liệu và đóng góp, đáp ứng quy định sử dụng AI. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00, 02, 18 |
| DEC-011 | Sử dụng Streamlit thay Power BI. | Thống nhất công cụ trình bày phân tích và dự báo trong hệ sinh thái Python. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 15–16 |
| DEC-012 | Hoãn thiết kế giao diện Streamlit đến TASK 16 và yêu cầu riêng đã duyệt. | Cho phép chuẩn bị logic nghiệp vụ trước khi chốt giao diện. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 15–16 |
| DEC-013 | Kiểm thử khả năng tái lập trên máy cá nhân. | Xác nhận người dùng chạy lại được dự án theo hướng dẫn. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 17 |
| DEC-014 | Hoàn thiện đầy đủ báo cáo, mã nguồn, dữ liệu và kết quả. | Bảo đảm bộ sản phẩm nộp có đủ tài liệu và bằng chứng nghiên cứu. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 18 |
| DEC-015 | Thực hiện từng TASK và nghiệm thu trước khi chuyển tiếp. | Bảo đảm có kiểm tra kết quả và phê duyệt phạm vi. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00–19 |
| DEC-016 | Dọn dẹp tệp rác sau mỗi TASK được nghiệm thu. | Giữ repo gọn và dễ đối soát. | LOCKED | Quy định đóng TASK, xác nhận lại trong chỉ thị TASK 00 | 2026-12-09 | TASK 00–19 |
| DEC-017 | Kiểm tra và bảo vệ tệp cần thiết trước khi xóa. | Bảo toàn dữ liệu, bằng chứng và khả năng tái lập. | LOCKED | Quy định đóng TASK, xác nhận lại trong chỉ thị TASK 00 | 2026-12-09 | TASK 00–19 |
| DEC-018 | Commit và push sau mỗi TASK được nghiệm thu. | Lưu lịch sử từng mốc triển khai đã được duyệt. | LOCKED | Quy định đóng TASK, xác nhận lại trong chỉ thị TASK 00 | 2026-12-09 | TASK 00–19 |
| DEC-019 | Xác minh push thành công trước khi đóng TASK. | Xác nhận commit local và remote đồng nhất. | LOCKED | Quy định đóng TASK, xác nhận lại trong chỉ thị TASK 00 | 2026-12-09 | TASK 00–19 |
| DEC-020 | W01. Khởi tạo Decision Log mới từ MASTER CONTEXT và chỉ thị TASK 00. | Duy trì nguồn quyết định chính thức của repo độc lập. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00 |
| DEC-021 | W02. Chốt `order_purchase_timestamp` làm mốc dự báo. `order_approved_at` không phải mốc dự báo. | Đồng nhất thời điểm dự báo với bản đăng ký đề tài. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00, 01, 05–06 |
| DEC-022 | W03. Khảo sát và định lượng cách gán nhãn theo ngày lịch hoặc timestamp rồi trình duyệt tại TASK 04. | Xử lý đúng các trường hợp giao trong ngày dự kiến dựa trên dữ liệu thực tế. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 04 |
| DEC-023 | W04. Sử dụng Python 3.12.x bản phát hành ổn định, 64-bit. Loại trừ alpha, beta và release candidate, kể cả Python 3.12.0rc3. | Đảm bảo môi trường đúng phiên bản đã duyệt. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00, 17 |
| DEC-024 | W05. Khởi tạo cấu trúc tối thiểu, tạo thư mục khi có nhu cầu sử dụng thực tế. | Giữ cấu trúc phù hợp với công việc đã triển khai. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00–19 |
| DEC-025 | W06. Repository Public, nhánh chính `main`. | Thống nhất cấu hình kho mã nguồn với thiết lập đã duyệt. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00 |
| DEC-026 | W07. Dự án mới, độc lập. Chỉ tái sử dụng mô hình, metrics, kết quả, mã nguồn hoặc quyết định kỹ thuật của dự án cũ khi sinh viên phê duyệt. | Bảo toàn tính độc lập và nguồn gốc của nghiên cứu. | LOCKED | Chỉ thị TASK 00, mục 2 | 2026-12-09 | TASK 00–19 |
| DEC-027 | Duyệt RQ-01–RQ-07 và M01–M09; giữ ánh xạ mục tiêu, câu hỏi, phương pháp, TASK và sản phẩm minh chứng trong đặc tả đã nghiệm thu. | Giữ khả năng truy vết từ câu hỏi đến bằng chứng thực nghiệm. | LOCKED | Nghiệm thu TASK 01, mục 1–2 | 2026-12-09 | TASK 01–19 |
| DEC-028 | Duyệt S01–S10. Giữ Average Precision là chỉ số chính. Báo số đơn, số đơn trễ, mẫu số và độ phủ nhãn khi phân tích tỷ lệ theo nhóm; báo chênh lệch AP so với Baseline và cả kết quả không cải thiện. Không tự đặt ngưỡng hiệu năng thiếu căn cứ; chốt tiêu chí định lượng lựa chọn mô hình tại TASK 06. | Đánh giá minh bạch và có thể so sánh trong cùng giao thức. | LOCKED | Nghiệm thu TASK 01, mục 1–2 | 2026-12-09 | TASK 01, 03, 06, 10–11, 17 |
| DEC-029 | W17. Video demo bắt buộc đối với dự án và được thực hiện tại TASK 19 cùng PPTX, kịch bản thuyết trình và chuẩn bị vấn đáp cá nhân. Thời lượng, kịch bản chi tiết và phương pháp quay để lại TASK 19. | Hoàn thiện sản phẩm minh họa ứng dụng theo phạm vi đã duyệt của dự án. | LOCKED | Nghiệm thu TASK 01, mục 1–2 | 2026-12-09 | TASK 19 |

## W09–W16 chờ quyết định kỹ thuật

| Mã | Nội dung | TASK xử lý | Trạng thái |
| --- | --- | --- | --- |
| W09 | Quy tắc gán nhãn theo ngày lịch hoặc timestamp | TASK 04, theo DEC-022 | DEFERRED |
| W10 | Feature Set chính thức | TASK 05 | DEFERRED |
| W11 | Khoảng cách và đơn hàng nhiều người bán | TASK 02–05 | DEFERRED |
| W12 | Label Availability | TASK 06 | DEFERRED |
| W13 | Tiêu chí lựa chọn mô hình | TASK 06 | DEFERRED |
| W14 | Thứ tự thực nghiệm và khóa Test | TASK 06 | DEFERRED |
| W15 | Thiết kế thí nghiệm tự thiết kế | TASK 13, tuân thủ giao thức TASK 06 | DEFERRED |
| W16 | Thiết kế giao diện Streamlit | TASK 16 | DEFERRED |

Các thực nghiệm có thể ảnh hưởng đến lựa chọn mô hình phải hoàn thành trên dữ liệu phát triển trước khi mở Test. TASK 06 xác định thứ tự thực hiện phù hợp.

Quyết định mới tiếp theo bắt đầu từ **DEC-030**.
