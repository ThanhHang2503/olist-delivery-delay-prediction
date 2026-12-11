# Ma trận truy vết yêu cầu đồ án

## Căn cứ và quy ước

- **H1–H9** là số mục trong hình “ĐỒ ÁN MÔN PHÂN TÍCH DỮ LIỆU” dùng để đối chiếu. Ví dụ H1 bước 5 là bước Thiết lập thực nghiệm. H8 nêu mốc thời gian ví dụ.
- **Đ1–Đ6** là mục 1–6 của bản đăng ký `DangKyDeTai.docx`.
- **DEC** là mã trong [Decision Log](decisions/DECISION_LOG.md). **MC** là [MASTER CONTEXT](MASTER_CONTEXT.md). **L** là [lộ trình dự án](TASK_ROADMAP.md).
- Trạng thái mô tả mức đáp ứng hiện tại. “Đặc tả” nghĩa là đã mô tả trong TASK 01. “Chờ thực hiện” nghĩa là chưa có minh chứng triển khai. Những mẫu đầu ra là sản phẩm dự kiến.

Hai bản gốc đã được đọc trực tiếp từ `docs/references/`. Chỉ thị TASK 00 yêu cầu giữ hai bản ở local. [Danh mục tài liệu căn cứ](references/README.md)

## Các khác biệt đã được duyệt

| Nội dung | Tài liệu căn cứ | Phương án áp dụng trong dự án |
| --- | --- | --- |
| Decision Tree | Bản đăng ký mục 4–6 liệt kê ba mô hình và một baseline. H2 đề xuất đối với phân loại có Decision Tree cùng Logistic Regression và ít nhất hai mô hình khác. | DEC-005 LOCKED, thêm Decision Tree. Cấu hình gồm Majority Class và bốn mô hình. |
| Streamlit | Bản đăng ký mục 3 và 6 ghi Power BI. H1 bước 10 ghi ứng dụng là tùy chọn. | DEC-011 LOCKED, dùng Streamlit và giữ đây là sản phẩm của dự án. DEC-012 giao thiết kế giao diện cho TASK 16 sau phê duyệt riêng. |
| Ablation, What-if, Sensitivity | H1 bước 8 nêu Ablation/What-if và độ nhạy. H4 yêu cầu ít nhất một thí nghiệm do nhóm tự thiết kế. Bản đăng ký mục 5 tập trung vào so sánh và phân tích lỗi. | DEC-009 LOCKED, đưa cả ba vào phạm vi. Sinh viên xác nhận giả thuyết và thiết kế thí nghiệm tại TASK 13. |
| Giao thức và AP | Bản đăng ký mục 5 mô tả tinh chỉnh tham số trên Validation và ưu tiên PR-AUC, Recall, Precision, F1. | DEC-007 dùng Time-series CV trên Train để tuning, Validation chọn mô hình/ngưỡng. DEC-008 chốt AP là chính. TASK 06 ghi cách báo cáo AP và PR-AUC riêng. |
| Video demo | H5 xếp video demo là sản phẩm tùy chọn trong đề bài. | DEC-029 LOCKED (W17): video demo bắt buộc của dự án, thực hiện tại TASK 19 cùng slide PPTX, kịch bản và chuẩn bị vấn đáp. |

## Yêu cầu và minh chứng

| Mã | Nội dung yêu cầu | Nguồn | Mức độ | TASK | Minh chứng dự kiến | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-001 | Bối cảnh, mục tiêu, câu hỏi và loại bài toán | H1 bước 1; H7; Đ1; DEC-027 | Bắt buộc | 01 | Đặc tả M01–M09, RQ-01–RQ-07 | Đặc tả · đã nghiệm thu |
| REQ-002 | Nguồn Olist, sáu bảng đã duyệt, đơn vị `order_id` và xác minh khóa/phạm vi | Đ2; H1 bước 2; DEC-033 | Theo đăng ký và nghiệm thu TASK 02 | 02, 04 | [Data Card](data_card.md), [Data Dictionary](data_dictionary.md) và [bảng kiểm khóa](../results/data_profile/key_integrity.csv) | Khảo sát và quy tắc tích hợp đã nghiệm thu tại TASK 02 và TASK 04 |
| REQ-003 | Data Card, đặc điểm/biến số, nguồn gốc, quyền riêng tư và đạo đức | H1 bước 2; H5; DEC-010; DEC-033 | Bắt buộc | 02 | [Data Card](data_card.md) và [Data Manifest](../results/data_profile/dataset_manifest.csv) | Đã nghiệm thu trong phạm vi TASK 02 |
| REQ-004 | EDA, thống kê mô tả, trực quan và kiểm tra thiếu, ngoại lệ, phân bố, tương quan | H1 bước 3; H6; H7; Đ3 | Bắt buộc | 03 | [Script EDA](../src/eda/run_eda.py), 13 CSV, 7 biểu đồ và kiểm thử tái lập trong [báo cáo TASK 03](task_reports/task_03/TASK_03_REPORT.md) | Đã nghiệm thu · CLOSED_LOCAL |
| REQ-005 | Tiền xử lý, xử lý missing/outlier, mã hóa, chuẩn hóa khi phù hợp | H1 bước 4; H7; Đ2–4 | Bắt buộc | 04–06 | [Giao thức](data_cleaning_protocol.md) và [so sánh chất lượng](../results/data_preparation/tables/before_after_quality.csv) | Làm sạch đã nghiệm thu · pipeline theo fold ở TASK sau |
| REQ-006 | Tổng hợp nhiều mặt hàng/người bán về cấp đơn và tạo `clean_orders.csv` | Đ2; Đ6 | Theo đăng ký | 04 | [Manifest đã nghiệm thu](../results/data_preparation/tables/clean_dataset_manifest.csv) và [Join Audit](../results/data_preparation/tables/join_audit.csv) | Đã nghiệm thu · CLOSED_LOCAL |
| REQ-007 | Nhãn `is_delayed` từ hai mốc hợp lệ và mốc dự báo `order_purchase_timestamp` | Đ2; Đ4; DEC-004, DEC-021–022 | Theo đăng ký và đã duyệt | 04–06 | [Đối chiếu nhãn A/B](../results/data_preparation/tables/target_summary.csv) và [vai trò timestamp](../results/data_preparation/tables/column_roles.csv) | Nhãn đã khóa theo DEC-035 · Label Availability ở TASK 06 |
| REQ-008 | Bảy ứng viên đã duyệt và kiểm tra tính khả dụng tại thời điểm tạo đơn | Đ2; Đ4; H1 bước 4; nghiệm thu TASK 02, mục 4 | Theo đăng ký | 02, 04–05 | [Feature Availability](feature_availability.md), [Feature Specification](feature_specification.md) và [audit độ phủ](../results/feature_engineering/tables/feature_coverage.csv) | Đã nghiệm thu theo DEC-041–DEC-045 · A đối chứng, B nghiên cứu chính có điều kiện |
| REQ-009 | Thiết kế split, CV, metrics, seed và phiên bản theo giao thức tái lập. Chia theo thời gian 70/15/15 | H1 bước 5; H9; Đ4–5; DEC-006–008 | Bắt buộc và đã duyệt chi tiết | 06, 17 | [Giao thức TASK 06](experimental_protocol.md), split/fold, metrics và cấu hình | Đã nghiệm thu thiết kế và membership theo DEC-046–DEC-049 |
| REQ-010 | Kiểm soát label/feature availability, khóa Test; fit các biến đổi trên Train tương ứng | Đ4–5; MC mục 7 | Theo đăng ký và dự án | 04–06, 10–11, 17 | [Purging](../results/experimental_design/tables/development_label_purge_summary.csv), kiểm thử fit theo partition và [Test Lock](experimental_protocol.md#thứ-tự-phân-tích-bổ-sung-và-test-lock) | Đã nghiệm thu purge và guard · Test vẫn khóa |
| REQ-011 | Majority Class Baseline | H1 bước 5; H2 phân loại; Đ4–5; DEC-005 | Bắt buộc có baseline, loại đã duyệt | 07 | [Mã huấn luyện](../src/training/train_baseline.py), [bảng điểm](../results/baseline/tables/baseline_metrics.csv), [báo cáo](task_reports/task_07/TASK_07_REPORT.md) | EXP-01 APPROVED, dùng chung A/B |
| REQ-012 | Nhiều phương pháp, cấu hình gợi ý của phân loại gồm Logistic Regression, Decision Tree và ít nhất hai mô hình khác. Dự án dùng Random Forest và LightGBM | H1 bước 6; H2 phân loại; Đ4–5; DEC-005 | Bắt buộc đa phương pháp; cấu hình gợi ý đã duyệt | 08–11 | [Tám cấu hình Before Tuning](../results/default_models/tables/model_configuration.csv), [so sánh Baseline](../results/default_models/tables/baseline_comparison.csv) | EXP-02 có đủ tám cấu hình, chờ nghiệm thu |
| REQ-013 | Hyperparameter Tuning và giao thức công bằng, cùng ngân sách so sánh hoặc ghi rõ sai khác | H1 bước 6; H7; Đ4–5 | Bắt buộc | 06, 09–10 | [Lịch và cấu hình](../results/tuning/trial_schedule.json), [kết quả CV](../results/tuning/tables/trial_results.csv), shortlist CV trước Holdout | Đã chạy đủ lịch 192 trial. TASK 09 chờ nghiệm thu |
| REQ-014 | Class weight và phân tích threshold trên dữ liệu phát triển | Đ4–5; MC mục 6–8 | Theo đăng ký và dự án | 07, 09–10, 12 | [Weight cùng tham số trong CV](../results/tuning/tables/class_weight_paired_cv.csv), [hai ngưỡng After Tuning](../results/tuning/tables/threshold_comparison.csv) | Đã có đối chiếu trên development |
| REQ-015 | AP chính. Báo chênh lệch AP so với Baseline, kể cả khi không cải thiện. Phân biệt PR-AUC hình thang nếu dùng | H3 phân loại (chỉ số phổ biến); Đ5; DEC-008, DEC-028; MC mục 7 | AP và khung tiêu chí đã duyệt; chỉ số bổ sung theo giao thức | 06–07, 10–11 | [Metric và chính sách ngưỡng](experimental_protocol.md#class-weight-chỉ-số-và-threshold), [AP và PR-AUC Baseline](../results/baseline/tables/baseline_metrics.csv) | Có AP tham chiếu trên Effective Validation · so sánh ML theo roadmap |
| REQ-016 | So sánh kết quả, biểu đồ, thời gian, độ phức tạp và khả năng giải thích | H1 bước 7; H7; Đ5–6 | Bắt buộc | 08, 10–11, 14 | [Benchmark mặc định](../results/default_models/tables/runtime_comparison.csv) và đối chiếu kết quả/giải thích về sau | Có mốc Before Tuning |
| REQ-017 | Error Analysis, trường hợp sai, FP/FN và thảo luận ảnh hưởng | H1 bước 8; H7; Đ5 | Bắt buộc | 11–12, 14 | Confusion Matrix, bảng lỗi theo nhóm và phân tích nghiệp vụ | Chờ thực hiện |
| REQ-018 | Sensitivity Analysis đối với ngưỡng và tham số | H1 bước 8; DEC-009 | Yêu cầu quy trình; đã duyệt phạm vi dự án | 09, 12 | Biểu đồ độ nhạy và bảng so sánh cùng giao thức | Chờ thực hiện |
| REQ-019 | Ablation Study theo nhóm đặc trưng | H1 bước 8; DEC-009; MC mục 8 | Dạng phân tích được nêu; bổ sung đã duyệt | 06, 13 | Bảng cấu hình Full Model và từng biến thể, kết quả kiểm soát | Chờ thực hiện |
| REQ-020 | What-if Analysis cho kịch bản có ý nghĩa, khả thi | H1 bước 8; DEC-009 | Dạng phân tích được nêu; bổ sung đã duyệt | 13, 15–16 | Bảng đầu vào kịch bản và thay đổi điểm dự báo nếu phù hợp | Chờ thực hiện |
| REQ-021 | Có ít nhất một thí nghiệm do nhóm tự thiết kế | H4; MC mục 8, 15 | Bắt buộc | 13 | Giả thuyết, thiết kế do sinh viên xác nhận và bằng chứng chạy | Chờ thực hiện · sinh viên xác nhận thiết kế tại TASK 13 |
| REQ-022 | Giải thích mô hình và kết quả. Dùng hệ số, importance hoặc phương pháp phù hợp | H1 bước 9; H7; Đ6 | Bắt buộc; SHAP tùy tính phù hợp | 14 | Hình/bảng giải thích theo mô hình và phân tích giới hạn | Chờ thực hiện |
| REQ-023 | Ý nghĩa thực tiễn, hạn chế, rủi ro và đối chiếu nghiên cứu liên quan | H1 bước 9; H6; H7; Đ1, Đ6 | Bắt buộc | 12–14, 18 | Thảo luận có dẫn chứng và tài liệu tham khảo | Chờ thực hiện |
| REQ-024 | Ứng dụng phân tích/trình bày/dự báo dùng Streamlit thay Power BI | H1 bước 10; Đ3, Đ6; DEC-011–012 | Tùy chọn trong đề bài; bắt buộc theo dự án | 15–16 | Pipeline suy luận, ứng dụng Streamlit và kiểm tra đồng nhất | Giao diện đã nghiệm thu, ba trang đạt kiểm thử Edge |
| REQ-025 | Tái lập trên máy cá nhân bằng cùng split, seed, phiên bản, hướng dẫn và kết quả lưu | H1 bước 5; H5; H7; H9; DEC-013–014 | Bắt buộc | 06, 17–18 | `requirements.txt`, README, cấu hình, kết quả tái chạy | TASK 17 đã kiểm tra cài mới và tái tạo bảng giao diện từ development. Cần artifact local đã duyệt. |
| REQ-026 | Mã nguồn .py/.ipynb chạy được với hướng dẫn và tệp phụ thuộc | H5; Đ6 | Bắt buộc | 04–17, 18 | Mã nguồn, notebook, README, `requirements.txt` | Đã kiểm tra cú pháp, chạy bộ unittest và ứng dụng Streamlit |
| REQ-027 | Dữ liệu hoặc link nguồn, Data Card và mô tả tiền xử lý | H5; Đ6 | Bắt buộc | 02, 04, 18 | [Data Card và nguồn](data_card.md), [Data Dictionary](data_dictionary.md), hướng dẫn tiền xử lý | Đã có dữ liệu và giao thức TASK 04 · hoàn thiện tài liệu bàn giao ở TASK 18 |
| REQ-028 | Kết quả thực nghiệm dạng CSV, biểu đồ PNG và mô hình đã huấn luyện nếu có | H5; H9; Đ6; DEC-014 | Bắt buộc lưu kết quả; model nếu có | 07–14, 18 | [Manifest Baseline](../results/baseline/tables/baseline_manifest.csv), [Before Tuning](../results/default_models/tables/artifact_manifest.csv), [After Tuning](../results/tuning/tables/artifact_manifest.csv) | Có kết quả và artifact EXP-01–05 trên development |
| REQ-029 | AI Use Log ghi công cụ, ngày, mục đích, nội dung hỗ trợ | H4; H5; DEC-010 | Bắt buộc | 00–19, đối chiếu tại 18 | [AI Use Log](ai_use_log.md) và đối chiếu hoạt động thực tế | Đã cập nhật đến TASK 17 |
| REQ-030 | Contribution Log ghi phần đóng góp thực tế | H5; DEC-010 | Bắt buộc | 00–19, đối chiếu tại 18 | [Contribution Log](contribution_log.md) và bằng chứng đóng góp | Đã cập nhật đến TASK 17 |
| REQ-031 | Dùng AI đúng phạm vi, tự kiểm chứng; tránh sao chép, bịa đặt và giao AI thay toàn bộ lập luận | H4 | Bắt buộc | 00–19 | Nhật ký, đối chiếu nguồn và phần kiểm chứng/lập luận của sinh viên | Đang ghi nhận · cần sinh viên kiểm chứng xuyên suốt |
| REQ-032 | Báo cáo DOCX/PDF đúng cấu trúc, có hình, bảng, công thức khi cần, phân tích và kết luận | H1 bước 11; H5–7; Đ6 | Bắt buộc | 18 | Báo cáo và checklist theo cấu trúc giảng viên | Chờ thực hiện |
| REQ-033 | Tham khảo APA 7th và phụ lục bằng chứng | H6 mục 11–12; MC mục 11 | Bắt buộc theo cấu trúc báo cáo | 18 | Danh mục tham khảo và phụ lục mã, bảng, nhật ký | Chờ thực hiện |
| REQ-034 | Thuyết trình 10–15 phút và slide PowerPoint | H1 bước 12; H7; L TASK 19 | Thuyết trình bắt buộc, PPTX theo dự án | 19 | PPTX, kịch bản và kiểm tra thời lượng | Chờ thực hiện |
| REQ-035 | Video demo ứng dụng | H1 bước 12; H5; DEC-029; L TASK 19 | Tùy chọn trong đề bài; bắt buộc theo dự án | 19 | Video demo, thời lượng và phương án quay được chốt tại TASK 19 | Chờ thực hiện |
| REQ-036 | Vấn đáp cá nhân, mỗi thành viên trả lời ít nhất hai câu | H1 bước 12; H4; H7 | Bắt buộc | 19 | Bộ câu hỏi, phần trình bày và bằng chứng đánh giá cá nhân | Chờ thực hiện |

## Tiêu chí chấm điểm ghi trong hình

| Thành phần H7 | Trọng số | Minh chứng chính |
| --- | ---: | --- |
| Bài toán, câu hỏi nghiên cứu | 10% | REQ-001, REQ-007 |
| Dữ liệu, EDA và preprocessing | 15% | REQ-002–008 |
| Baseline và đa phương pháp | 20% | REQ-011–012 |
| Thiết kế thực nghiệm và tuning | 15% | REQ-009–010, REQ-013–015 |
| Đánh giá, so sánh và error analysis | 15% | REQ-016–021 |
| Diễn giải và kết luận | 10% | REQ-022–023, REQ-032 |
| Tái lập, gồm mã, dữ liệu và log | 5% | REQ-025–031 |
| Báo cáo | 5% | REQ-032–033 |
| Thuyết trình và vấn đáp cá nhân | 5% | REQ-034, REQ-036 |
| **Tổng** | **100%** | |

Cấu trúc báo cáo ở H6 gồm trang bìa/tóm tắt, giới thiệu, dữ liệu/Data Card, EDA, tiền xử lý, phương pháp và thiết kế thực nghiệm, kết quả và so sánh, phân tích lỗi và thảo luận, ứng dụng nếu có, kết luận/hướng phát triển, tài liệu tham khảo APA 7th và phụ lục. Các mốc tuần ở H8 minh họa cách tổ chức tiến độ. Dự án theo lộ trình 20 TASK đã duyệt. [Đặc tả nghiên cứu](research_design.md) · [Báo cáo TASK 01](task_reports/task_01/TASK_01_REPORT.md)
