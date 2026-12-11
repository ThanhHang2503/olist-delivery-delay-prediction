# Báo cáo TASK 03 — Phân tích khám phá dữ liệu Olist

- **Ngày thực hiện** 2026-12-09 (Asia/Saigon).
- **Trạng thái cuối** `CLOSED_LOCAL`. Sinh viên nghiệm thu `PASS — APPROVED` và duyệt DEC-034 cho EDA mô tả.
- **Đối tượng** 99.441 đơn của Olist Kaggle Version 2 theo DEC-033, chỉ dùng sáu bảng đã duyệt. Đơn vị là một `order_id`.
- **Git** Workspace `D:\olist-delivery-delay-prediction`, nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`. TASK 00–01 là CLOSED, TASK 02–03 là CLOSED_LOCAL. Tổng cộng 34 quyết định LOCKED và 14 mục DEFERRED. Các thay đổi lưu local theo DEC-030–DEC-032.

## 1. Kết quả TASK 03.1–03.16

| Công việc | Kết quả | Bằng chứng |
| --- | --- | --- |
| 03.1 · Trạng thái | Đọc tài liệu quản lý, báo cáo TASK 01–02, hai tài liệu căn cứ và tám hồ sơ khảo sát TASK 02. Đối chiếu môi trường, HEAD và hash. | Mục 5 · [TASK 02](../task_02/TASK_02_REPORT.md) · [DEC](../../decisions/DECISION_LOG.md) |
| 03.2 · Giao thức | Xác định trước câu hỏi, cohort, mẫu số, phạm vi, ngưỡng cảnh báo mô tả, nhóm và giới hạn. | [Giao thức](../../eda_findings.md#giao-thức-xác-định-trước-khi-chạy) |
| 03.3 · Khung EDA | Khung trong bộ nhớ có 99.441 `order_id` duy nhất. Item ghép N:1 rồi tổng hợp 98.666 đơn trước khi LEFT JOIN. Geo có một tọa độ tạm trên mỗi ZIP đủ điều kiện. | [Audit ghép](../../../results/eda/tables/join_audit.csv) |
| 03.4 · So quy tắc | Cùng 96.470 nhãn tạm. A 8,11%, B 6,77%, 1.292 đổi nhãn. B là tham chiếu trình bày, giữ A để đối chiếu. | [Tổng quan](../../../results/eda/tables/overview_rules.csv) · [Chuyển lớp](../../../results/eda/tables/label_transitions.csv) |
| 03.5 · Thực trạng | 8 trạng thái đơn; thống kê độ phủ, thời gian thực tế/dự kiến và số ngày chênh. | [Trạng thái](../../../results/eda/tables/order_status.csv) · [Phân bố thời gian](../../../results/eda/tables/duration_histograms.csv) |
| 03.6 · Thời gian | Năm, tháng-năm, tháng trong năm, thứ, cuối tuần và giờ. Có cờ tháng biên, độ phủ và số nhãn. Đo liên hệ lượng đơn–tỷ lệ theo tháng. | [Tỷ lệ theo thời gian](../../../results/eda/tables/time_geography_rates.csv) · [Hình](../../../results/eda/figures/02_time_patterns.png) |
| 03.7 · Địa lý | Bang khách, bang người bán, nội/liên bang/hỗn hợp và các nhóm Haversine, có nhóm thiếu và cờ độ phủ. | [Tỷ lệ địa lý](../../../results/eda/tables/time_geography_rates.csv) · [Người bán](../../../results/eda/tables/seller_state_counts.csv) |
| 03.8 · Bảy ứng viên | Thống kê valid/missing, distinct, mean, SD, median, phân vị, min/max, skewness, số 0 và cờ outlier. So phân bố theo hai lớp tạm B. | [Thống kê số](../../../results/eda/tables/numeric_summary.csv) · [Tần suất](../../../results/eda/tables/feature_histograms.csv) |
| 03.9 · Một yếu tố | Từng ứng viên có bảng tỷ lệ A/B, ranh giới nhóm, mẫu số và đối chiếu theo năm. | [Bảng từng yếu tố](../../../results/eda/tables/feature_group_rates.csv) |
| 03.10 · Hai yếu tố | Khoảng cách × phí, khoảng cách × số dòng hàng và thứ × ca giờ. Có số đơn, độ phủ đầu vào và cờ theo ô. | [Bảng tổ hợp](../../../results/eda/tables/combined_rates.csv) |
| 03.11 · Phụ thuộc | Spearman theo cặp hoàn chỉnh, gồm cặp ứng viên và liên hệ với A/B. Giải thích không dựa trên p-value hay nhân quả. | [CSV Spearman](../../../results/eda/tables/spearman.csv) |
| 03.12 · Lệch lớp | A có tỷ lệ lớp lớn/nhỏ 11,33:1. B là 13,76:1. Mô tả chênh theo thời gian và vai trò AP/Precision/Recall/F1. | [Tổng quan lớp](../../../results/eda/tables/overview_rules.csv) · [Nhận xét](../../eda_findings.md#mất-cân-bằng-lớp-và-giới-hạn-sử-dụng) |
| 03.13 · Missing/Outlier | Cờ theo đơn, năm, trạng thái và độ phủ nhãn. Đối chiếu IQR, dữ liệu bằng 0 và khoảng cách chưa xác định. | [Bảng chất lượng](../../../results/eda/tables/quality_by_group.csv) |
| 03.14 · Tổng hợp | 14 phát hiện EDA-001–014 với RQ, bằng chứng, độ phủ, mức tin cậy mô tả và giới hạn. | [Danh mục phát hiện](../../eda_findings.md#phát-hiện-và-nhận-xét-nghiệp-vụ) |
| 03.15 · Phương án | Đối chiếu các phương án cho nhãn, cohort, chronology, thiếu/0/outlier, ZIP, cardinality, cấp đơn, nhiều người bán, availability và leakage. | [Đề xuất tiền xử lý](../../preprocessing_proposals.md) |
| 03.16 · Tái lập | Script chạy từ raw. Kiểm tra mẫu số, phép ghép, nhãn tạm, biểu đồ, hash nguồn và đầu ra qua lần chạy lại. | Mục 5 · [Script](../../../src/eda/run_eda.py) |

## 2. Phạm vi và kết quả chính

**Cohort.** Mỗi đơn giữ một dòng trong bộ nhớ. Trong 99.441 đơn có 96.478 trạng thái delivered, 96.476 cặp mốc parse được trước khi lọc trạng thái và 96.470 nhãn tạm sau điều kiện chung, đạt 97,01%. Không loại tự động 1.373 đơn có cờ chronology trong cohort này. So A, dùng timestamp, với B, dùng ngày lịch ghi trong nguồn. Kết quả tái đếm xác nhận 1.292 cặp giao cùng ngày của TASK 02 đều nằm trong cohort và đổi theo A trễ → B đúng hạn. Không có trường hợp đổi ngược. Chưa có nhãn `is_delayed` chính thức.

| Nhóm kết quả | Tóm tắt mô tả, xem bảng nguồn để có toàn bộ tử số, mẫu số và độ phủ |
| --- | --- |
| Thực trạng | A: 7.826/96.470 trễ (8,11%), 88.644 đúng/sớm hạn. B: 6.534/96.470 (6,77%), 89.936 đúng/sớm hạn. 2.971 đơn không nhãn tạm. Trung vị từ mua tới giao thực tế 10,22 ngày, tới mốc hẹn 23,23 ngày. Chênh theo ngày lịch trung vị −12 ngày. |
| Thời gian | B tháng 03/2018 đạt 18,96% (1.328/7.003 nhãn, phủ 97,12%), 06/2018 là 1,16% (71/6.096, phủ 98,85%). A giữ cùng chiều. Hai tháng cuối 09–10/2018 có 0 nhãn, 11/2016 không có đơn. Ngày thường B 6,88% so với 6,40% cuối tuần; chưa có bằng chứng mùa vụ ổn định. |
| Địa lý | B ở RJ 12,11%, SP 4,49%, liên bang 8,06% và nội bang 4,52%. SP có 1.849/3.095 người bán. Tọa độ có đủ theo quy tắc tạm trên 98.172 đơn. Nhóm >1.000 km có B 10,39%, nhóm 0–100 km là 4,48%, cùng chiều ở A và ở cả 2017–2018. |
| Phân bố và từng yếu tố | Bảy biến có thống kê đầy đủ. Phí, cân nặng, thể tích lệch phải. Phí theo B tăng giữa các nhóm phí dương. Trong khi đó, nhóm số dòng hàng cao hơn có tỷ lệ thấp hơn theo B và A. Khối lượng trên 10 kg có tỷ lệ B 8,86%, còn nhóm thể tích không thể hiện xu hướng tăng đều. |
| Hai yếu tố | Phí >10–20 trong cùng nhóm phí: B 4,52% ở 0–100 km và 10,34% ở >1.000 km. So sánh riêng đơn một dòng: B 4,52% và 10,56% ở hai nhóm khoảng cách. Thứ × ca giờ: Chủ nhật 00–05 B 8,47% và Thứ 4 06–11 B 5,62%, chỉ là giả thuyết. |
| Tương quan và mất cân bằng | Spearman khối lượng–thể tích 0,780; phí–khoảng cách 0,588; số dòng–khối lượng 0,184. Liên hệ đơn biến với lớp B nhỏ, ví dụ khoảng cách 0,069. Tỷ lệ lớp lớn/nhỏ của B là 13,76:1, theo A là 11,33:1. Accuracy cần đọc cùng AP và các số Precision, Recall, F1 sau này. |
| Thiếu và ngoại lệ | 775 đơn thiếu item, 2.965 thiếu giao thực tế, 1.382 mang ít nhất một cờ chronology, 1.269 thiếu khoảng cách. Nếu giả định cần đủ bảy ứng viên và nhãn tạm, còn 95.973/96.470 đơn có nhãn. Có 31 dòng tọa độ ngoài hộp sàng lọc, không sửa hoặc xóa nguồn. |

Kết quả dùng để mô tả **toàn kỳ Olist** và hình thành giả thuyết. Không suy luận nhân quả. Việc chọn mô hình, Feature Set hoặc threshold cần lặp phân tích trên dữ liệu phát triển theo TASK 06, giữ Test khóa. Tọa độ median ZIP và khoảng cách lớn nhất của nhiều người bán là thao tác riêng trong EDA. Năm ứng viên chưa được xác nhận tại cutoff giữ UNKNOWN/ASSUMED như TASK 02. [Phát hiện EDA và giới hạn](../../eda_findings.md) · [Phương án TASK 04–06](../../preprocessing_proposals.md)

## 3. Tệp mới và tệp cập nhật

| Loại | Danh mục |
| --- | --- |
| Script | [run_eda.py](../../../src/eda/run_eda.py), [data.py](../../../src/eda/data.py), [analysis.py](../../../src/eda/analysis.py), [plots.py](../../../src/eda/plots.py) |
| Phụ thuộc | [requirements.txt](../../../requirements.txt) ghi phiên bản đã dùng trên Python 3.12.10 x64. |
| Tài liệu mới | [Giao thức và danh mục phát hiện](../../eda_findings.md), [Đề xuất tiền xử lý](../../preprocessing_proposals.md), báo cáo này. |
| Cập nhật | [README](../../../README.md), [Risk Register](../../risk_register.md), [Requirements Traceability](../../requirements_traceability.md), [AI Use Log](../../ai_use_log.md) và [Contribution Log](../../contribution_log.md). |
| Phạm vi lưu kết quả | 13 CSV tổng hợp và 7 PNG ở `results/eda/`, bên dưới. Lệnh terminal tái lập toàn bộ đầu ra, logic không lặp trong notebook. |

## 4. CSV và biểu đồ

| Phân tích | CSV | Biểu đồ (PNG, 240 dpi) |
| --- | --- | --- |
| Kiểm soát ghép và phạm vi | [Audit ghép](../../../results/eda/tables/join_audit.csv) | — |
| So sánh A/B, mất cân bằng, trạng thái và phân bố giao | [Tổng quan](../../../results/eda/tables/overview_rules.csv), [Trạng thái](../../../results/eda/tables/order_status.csv), [Chuyển lớp](../../../results/eda/tables/label_transitions.csv), [Histogram thời gian](../../../results/eda/tables/duration_histograms.csv) | [01 · Tổng quan giao hàng](../../../results/eda/figures/01_delivery_overview.png) |
| Thời gian và địa lý | [Tỷ lệ theo thời gian/bang/tuyến](../../../results/eda/tables/time_geography_rates.csv), [Người bán theo bang](../../../results/eda/tables/seller_state_counts.csv) | [02 · Thời gian](../../../results/eda/figures/02_time_patterns.png), [03 · Địa lý](../../../results/eda/figures/03_geography.png) |
| Phân bố ứng viên | [Tóm tắt số](../../../results/eda/tables/numeric_summary.csv), [Tần suất nhóm](../../../results/eda/tables/feature_histograms.csv) | [04 · Phân bố theo lớp B](../../../results/eda/figures/04_feature_distributions.png) |
| Từng yếu tố và kết hợp | [Từng yếu tố](../../../results/eda/tables/feature_group_rates.csv), [Tổ hợp](../../../results/eda/tables/combined_rates.csv) | [05 · Từng yếu tố](../../../results/eda/figures/05_factor_rates.png), [06 · Ba tổ hợp](../../../results/eda/figures/06_combined_factors.png) |
| Phụ thuộc và chất lượng | [Spearman](../../../results/eda/tables/spearman.csv), [Missing và outlier](../../../results/eda/tables/quality_by_group.csv) | [07 · Spearman](../../../results/eda/figures/07_spearman.png) |

## 5. Kiểm thử và tái lập

- Dùng Python 3.12.10 x64 trong `.venv`. Ba thư viện phân tích/biểu đồ là pandas 2.3.3, NumPy 2.2.6 và Matplotlib 3.10.8. Tệp phụ thuộc ghi phiên bản thực tế, gồm phụ thuộc chuyển tiếp. `pip check` đạt.
- Từ thư mục gốc, chạy `.\.venv\Scripts\python.exe -B -X utf8 -m src.eda.run_eda`. EDA toàn bộ cohort, không lấy mẫu ngẫu nhiên.
- Kiểm tra độc lập bằng `csv` và `datetime` khớp 99.441 đơn duy nhất, 96.470 nhãn tạm, 7.826 trễ A, 6.534 trễ B và 1.292 chuyển lớp. Các bảng nhóm đối soát `late ≤ labeled ≤ total`, tỷ lệ đúng mẫu số, 26 tháng liên tục kể cả tháng không có đơn và tính duy nhất của đơn sau khi ghép.
- Chạy ở đường dẫn mặc định và một thư mục kiểm chứng riêng, so SHA-256 **13 CSV và 7 PNG** giống nhau. Đọc được bảy PNG ở 240 dpi và kiểm tra trực quan. Chặn đầu ra trùng dữ liệu raw và từ chối manifest sai hash. Cả 9 CSV nguồn và 8 CSV khảo sát đã nghiệm thu của TASK 02 có hash giữ nguyên.

## 6. Trình nghiệm thu và nội dung còn DEFERRED

| Mục | Trạng thái | Phạm vi |
| --- | --- | --- |
| DEC-034 | LOCKED | Dùng B (ngày lịch) làm tham chiếu **EDA mô tả**, kèm A (timestamp) và độ phủ. Target và cohort chính thức chờ TASK 04. |
| W09, W18, W22–W23 | DEFERRED | TASK 04 chốt nhãn, cohort, thiếu item/mốc giao và chronology. |
| W11, W19–W21, W10 | DEFERRED | TASK 04–05 xác minh tọa độ ZIP, nhiều người bán, availability của năm ứng viên còn lại và Feature Set chính thức. |
| W12–W14 | DEFERRED | TASK 06 chốt Label Availability, lựa chọn mô hình, thứ tự chạy và điều kiện khóa Test. |
| W15–W16 | DEFERRED | Thiết kế thí nghiệm và giao diện theo các TASK phụ trách. |

**Kết quả cuối cùng `CLOSED_LOCAL`.** Sinh viên nghiệm thu theo `PASS → APPROVED → CLEANED → VERIFIED → CLOSED_LOCAL`. TASK 04 chưa bắt đầu.

## 7. Rà soát và dọn dẹp sau nghiệm thu

- Quét workspace, kể cả tệp ẩn và khu vực Git bỏ qua. Không phát hiện tệp tạm, log debug, script hoặc notebook thử nghiệm, dữ liệu trung gian dư thừa, thư mục rỗng cần dọn hay cặp CSV/PNG trùng nội dung. Tệp đã xóa khỏi repository **0**, dung lượng giải phóng **0 byte**.
- Giữ chín CSV nguồn, Data Manifest, tám CSV khảo sát và toàn bộ sản phẩm TASK 00–02. Giữ hai tài liệu căn cứ, `.python-runtime` và `.venv`, gồm bytecode đi kèm runtime. Giữ 13 CSV và bảy PNG liệt kê ở mục 4, 14 phát hiện, giao thức, đề xuất tiền xử lý, `src/eda/` và `requirements.txt`. Các tài liệu quản lý, nhật ký và báo cáo TASK tiếp tục được lưu. Thư mục tạm do lần chạy kiểm chứng tạo đã được thu hồi sau khi kiểm tra.
- Hồ sơ đóng cập nhật README, MASTER CONTEXT, TASK ROADMAP, Decision Log, hai nhật ký, Risk Register, Requirements Traceability và báo cáo này. Hai tài liệu EDA và đề xuất chỉ bổ sung ghi chú nghiệm thu, giữ nguyên giao thức, phát hiện và nội dung các phương án.

## 8. Kiểm thử sau dọn dẹp

### Môi trường

Python 3.12.10 x64 chạy từ `.venv`. pandas 2.3.3, NumPy 2.2.6, Matplotlib 3.10.8 và cả 13 phiên bản đã ghim trong `requirements.txt` đều khớp. `pip check` đạt. Không cài thêm hoặc nâng cấp thư viện.

### Tính toàn vẹn dữ liệu và tái lập EDA

- Kiểm tra SHA-256 chín CSV nguồn theo [Data Manifest](../../../results/data_profile/dataset_manifest.csv). Tám CSV khảo sát TASK 02 khớp hash đã ghi trước EDA. Data Card, Data Dictionary, hồ sơ quan hệ, báo cáo TASK 00–02 và hai tài liệu căn cứ giữ nguyên nội dung.
- Chạy lại EDA ở thư mục kiểm chứng và bằng lệnh mặc định từ thư mục gốc. Cả 13 CSV và bảy PNG đều trùng SHA-256 với bộ đã nghiệm thu. Đủ EDA-001–EDA-014. Các kết quả xuất ra là bảng tổng hợp và biểu đồ.

### Số liệu và biểu đồ

| Chỉ tiêu | Kết quả kiểm chứng |
| --- | ---: |
| Tổng số đơn / `delivered` | 99.441 / 96.478 |
| Có nhãn tạm / không có nhãn tạm | 96.470 / 2.971 |
| A trễ / đúng hoặc sớm / tỷ lệ trễ | 7.826 / 88.644 / 8,11% |
| B trễ / đúng hoặc sớm / tỷ lệ trễ | 6.534 / 89.936 / 6,77% |
| Đổi từ trễ A sang đúng hạn B | 1.292 |

- Đếm độc lập từ dữ liệu nguồn xác nhận mọi mốc dự kiến nằm tại 00:00:00. Audit ghép giữ `order_id` duy nhất. Các bảng nhóm thỏa `số trễ ≤ số có nhãn ≤ tổng số đơn` và dùng đúng mẫu số. Tháng không có nhãn để trống tỷ lệ. Hình thời gian đánh dấu các tháng bị cờ và dẫn về CSV để tra tỷ lệ có mẫu số.
- Kiểm tra trực quan cả bảy PNG ở 240 dpi. Đối chiếu tiêu đề, trục, đơn vị, chú giải, giá trị hiển thị và cờ theo bảng CSV tương ứng. Không thấy chữ bị cắt, chồng lấn hoặc lỗi cần sửa ảnh.

### Git và giới hạn đóng TASK

Nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`. Git index trống. Các thay đổi TASK 02–03 vẫn lưu trong Working Tree. Dữ liệu gốc và hai tài liệu căn cứ vẫn được Git bỏ qua. Việc đóng TASK dùng Git chỉ đọc, không stage, commit, push, tạo checkpoint, tag hay nhánh. TASK 04 chờ chỉ thị.
