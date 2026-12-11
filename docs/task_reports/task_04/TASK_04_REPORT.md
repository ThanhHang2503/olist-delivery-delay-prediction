# Báo cáo TASK 04 — Làm sạch, tích hợp và xây dựng target

**CLOSED_LOCAL. Sinh viên đã nghiệm thu PASS — APPROVED.** `clean_orders.csv` có **96.470 đơn**, gồm **6.534 giao trễ (6,77%)** và **89.936 giao đúng hoặc sớm hạn** theo ngày lịch. Có 2.971 đơn ngoài cohort giám sát. Tệp có 18 cột, 18.287.202 byte và lưu cục bộ.

## 1. Môi trường và phạm vi

TASK 00–01 CLOSED, TASK 02–03 CLOSED_LOCAL. Nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`. Tại thời điểm bắt đầu TASK 04 có 34 quyết định LOCKED và 14 mục DEFERRED. Sau đóng, có 40 quyết định LOCKED, 4 mục chuyển sang RESOLVED và 10 mục còn DEFERRED. Python 3.12.10 x64 trong `.venv`, 13 phiên bản phụ thuộc khớp `requirements.txt` và `pip check` đạt. Dùng đúng sáu bảng đã đăng ký. Đã đối chiếu bản đăng ký, hình yêu cầu giảng viên, tài liệu quản lý, khảo sát và EDA hiện có. [Giao thức](../../data_cleaning_protocol.md)

## 2. Công việc TASK 04.1–04.14

| Mã | Kết quả | Bằng chứng |
| --- | --- | --- |
| 04.1 | Xác minh trạng thái, môi trường, khóa nguồn, tám CSV TASK 02, 13 CSV, bảy PNG và 14 phát hiện EDA. | Mục 8 |
| 04.2 | B dùng ngày lịch theo snapshot. A so timestamp để đối chiếu. | [Target Summary](../../../results/data_preparation/tables/target_summary.csv) |
| 04.3 | Kiểm tra khóa, mốc tạo đơn, trạng thái giao, hai mốc giao và chronology nghiêm trọng. | [Cohort Funnel](../../../results/data_preparation/tables/cohort_funnel.csv) |
| 04.4 | Kiểm tra trùng hoàn toàn và khóa trùng khác nội dung ở sáu bảng. | [Duplicate Audit](../../../results/data_preparation/tables/duplicate_audit.csv) |
| 04.5 | Tách thiếu gây mất nhãn và thiếu thuộc tính có thể giữ. Đo ảnh hưởng theo lớp, tháng và bang. | [Missing Audit](../../../results/data_preparation/tables/missing_value_audit.csv) · [Phân bố](../../../results/data_preparation/tables/selection_bias_by_group.csv) |
| 04.6 | Tách chronology làm nhãn vô hiệu và bất thường mốc trung gian. | [Chronology Audit](../../../results/data_preparation/tables/chronology_audit.csv) |
| 04.7 | Giữ phí bằng 0 và giá trị hiếm. Đổi giá trị vật lý không dùng được thành thiếu. | [Outlier Audit](../../../results/data_preparation/tables/outlier_audit.csv) |
| 04.8 | Chuẩn hóa ZIP, so mean và median, đối chiếu bang. | [Geolocation Audit](../../../results/data_preparation/tables/geolocation_audit.csv) |
| 04.9 | Tích hợp sáu bảng, lưu item–seller và ZIP làm hỗ trợ cho TASK 05. | [Quan hệ dữ liệu](../../data_relationships.md) |
| 04.10 | Kiểm tra grain sau mỗi join và kiểm tra schema chặn dùng trực tiếp cột làm X. | [Join Audit](../../../results/data_preparation/tables/join_audit.csv) · [Column Roles](../../../results/data_preparation/tables/column_roles.csv) |
| 04.11 | Target đã nghiệm thu 0/1, đủ nguồn kiểm chứng cho từng đơn. | [Target Summary](../../../results/data_preparation/tables/target_summary.csv) |
| 04.12 | Xuất tệp cấp đơn và hai bảng hỗ trợ. Kiểm tra manifest và Data Dictionary. | [Manifest](../../../results/data_preparation/tables/clean_dataset_manifest.csv) · [Data Dictionary](../../data_dictionary.md) |
| 04.13 | Đối soát trước/sau về lớp, thiếu, trùng, tỷ lệ giữ, thời gian và địa lý. | [Before/After](../../../results/data_preparation/tables/before_after_quality.csv) · [Độ phủ](../../../results/data_preparation/tables/feature_coverage.csv) |
| 04.14 | Chạy unit test, hai lần chạy toàn bộ và kiểm chứng độc lập từ raw CSV. | Mục 8 |

## 3. Nhãn chính thức và funnel loại đơn

Mọi ngày giao dự kiến trong raw ở 00:00:00. Cách gọi “ngày giao dự kiến” và “ngày giao thực tế” trong bản đăng ký phù hợp phương án B. Tài liệu nguồn mô tả ngày dự kiến được thông báo khi mua, còn giờ hết hạn trong ngày chưa có bằng chứng. Vì vậy dùng ngày lịch theo snapshot, giữ giờ như ghi nhận và không chuyển timezone. Đây là giả định của nghiên cứu. [Nguồn Olist](https://www.kaggle.com/olistbr/brazilian-ecommerce/home/) · [Mô tả trường ORDERS](https://d1.awsstatic.com/events/Summits/reinvent2022/PRT069_Automated-data-discovery-Break-free-from-hours-of-manual-data-hunting-sponsored-by-Select-Star.pdf#page=10)

| Bước | Trước | Loại ở bước | Còn lại |
| --- | ---: | ---: | ---: |
| Xác minh khóa và mốc đặt | 99.441 | 0 | 99.441 |
| Giữ `delivered` | 99.441 | 2.963 | 96.478 |
| Có hai mốc giao hợp lệ | 96.478 | 8 | 96.470 |
| Kiểm tra thứ tự giữa mốc đặt và hai mốc giao | 96.470 | 0 | 96.470 |

Tỷ lệ giữ chung **97,01%**. Có 2.965 đơn thiếu giao thực tế toàn kỳ, gồm tám đơn `delivered` và phần trùng với bước loại trạng thái. Sáu đơn có đủ hai mốc nhưng trạng thái khác `delivered` vẫn ở ngoài cohort. Các trường hợp thiếu hoặc chronology có thể chồng lấn. [Funnel đầy đủ](../../../results/data_preparation/tables/cohort_funnel.csv)

| Phương án trên cùng cohort | Có nhãn | Trễ | Đúng/sớm | Tỷ lệ trễ |
| --- | ---: | ---: | ---: | ---: |
| A · timestamp | 96.470 | 7.826 | 88.644 | 8,11% |
| B · ngày lịch | 96.470 | 6.534 | 89.936 | 6,77% |
| A nếu loại mọi cờ chronology | 95.097 | 7.793 | 87.304 | 8,19% |
| B nếu loại mọi cờ chronology | 95.097 | 6.510 | 88.587 | 6,85% |

Có 1.292 đơn giao cùng ngày đổi từ trễ A sang đúng hạn B, chiều ngược lại bằng 0. Quy tắc lọc đã duyệt giữ đủ 96.470 đơn EDA vì không có lỗi chronology trực tiếp làm sai nhãn. Chênh lệch 1,34 điểm phần trăm giữa A/B do định nghĩa trễ, còn hợp đồng cohort giống nhau. [Bảng đối chiếu](../../../results/data_preparation/tables/target_summary.csv)

## 4. Chất lượng, chronology và giá trị bất thường

- Năm bảng có khóa chính hoặc khóa ghép đều không thiếu khóa, không trùng. Có 2.997 `customer_unique_id` lặp và 9.803 đơn nhiều dòng hàng, đều hợp lệ. Geolocation có 261.831 dòng trùng hoàn toàn ngoài bản đầu. Sau khử trùng trong bộ nhớ, các ZIP có nhiều bản ghi khác nội dung vẫn được xem là dữ liệu tra cứu nhiều quan sát. [Duplicate Audit](../../../results/data_preparation/tables/duplicate_audit.csv)
- Có 775 đơn không có item, đều ở ngoài cohort vì thiếu điều kiện nhãn. Pipeline vẫn giữ item và các tổng hợp ở dạng thiếu nếu một đơn có nhãn nhưng không có item. Không có dòng item ghép thiếu khóa Products hoặc Sellers trên nguồn hiện tại. Tổng thể tích thiếu ở 16 đơn có nhãn vì thiếu ít nhất một chiều. Tổng cân nặng thiếu ở 22 đơn có nhãn, gồm 16 đơn vốn thiếu và sáu đơn có giá trị 0 được đánh dấu thiếu. [Missing Audit](../../../results/data_preparation/tables/missing_value_audit.csv)
- Không có timestamp sai định dạng và không có giao thực tế trước đặt hoặc ngày dự kiến trước ngày đặt. Flag toàn kỳ gồm 166 bàn giao trước đặt, 1.359 bàn giao trước duyệt, 61 giao trước duyệt và 23 giao trước bàn giao. Hợp các cờ là 1.382 đơn, trong đó 1.373 có nhãn, được giữ để kiểm tra. Thiếu mốc duyệt ở 160 đơn và thiếu bàn giao ở 1.783 đơn toàn kỳ, tương ứng 14 và 1 trong cohort. [Chronology Audit](../../../results/data_preparation/tables/chronology_audit.csv)
- Giữ 383 dòng phí bằng 0 trên toàn nguồn, trong đó 381 thuộc cohort. Tám dòng item từ sáu đơn mang cân nặng danh mục 0 không dùng được để tính tổng khối lượng. Pipeline đã nghiệm thu chuyển các giá trị đó sang thiếu, không kết luận sản phẩm lỗi. Không thấy giá trị âm ở phí/cân nặng/kích thước hoặc kích thước 0. Một số tổng hợp có đuôi dài, chẳng hạn 13.804 đơn có cân nặng vượt cận IQR mô tả. Các giá trị dương hữu hạn vẫn được giữ. [Outlier Audit](../../../results/data_preparation/tables/outlier_audit.csv)

## 5. Geolocation, tích hợp và kiểm soát rò rỉ

Từ 1.000.163 dòng và 19.015 ZIP phân biệt, sàng lọc được 31 dòng ngoài hộp Brazil, tương ứng 27 dòng sau khử trùng hoàn toàn. Có 17.781 ZIP có nhiều tọa độ hợp lệ về toán học và tám ZIP xuất hiện ở nhiều bang. Mean và median không kiểm tra bang đều cho 19.011 ZIP. Khoảng dịch giữa hai đại diện có trung vị 0,11 km, P95 1,89 km và cực đại 1.120,23 km trên tập ZIP so sánh. Khoảng dịch đo chênh giữa phương pháp, không xác nhận tọa độ thật. Bảng ZIP đã nghiệm thu dùng median trên cặp phân biệt và để trống tám ZIP có bang xung đột. Còn **19.003 ZIP** đại diện, 12 chưa xác định. [Geolocation Audit](../../../results/data_preparation/tables/geolocation_audit.csv)

Raw ZIP không khớp ở 278 khách và bảy người bán. Sau sàng lọc và kiểm tra bang, còn 99.088/99.441 khách và 3.052/3.095 người bán có đại diện dùng được. Có 35 người bán tra được ZIP nhưng bang không khớp. Việc giữ địa chỉ chưa xác minh ở dạng thiếu làm giảm đầu vào khoảng cách đủ hai phía, từ 95.989 xuống 95.342 trong cohort. Phép ghép giữ 99.441 đơn trước lọc và 112.650 dòng mặt hàng trước tổng hợp. Khớp khóa Products và Sellers cho toàn bộ item. Ghép tổng hợp vào Orders chỉ để thiếu trên đúng 775 đơn vốn không có item. Không có đơn bị mất hoặc bị nhân bản do ghép. [Join Audit](../../../results/data_preparation/tables/join_audit.csv)

Prediction Cutoff vẫn là `order_purchase_timestamp`. Timestamp giao thực tế giữ vai trò nguồn nhãn và metadata cho TASK 06. Nhãn chưa được giả định có tại lúc đặt. Các mốc duyệt, bàn giao và trạng thái snapshot chỉ phục vụ kiểm tra. Tất cả cột xuất dùng `allowed_direct_model_input = NO`. TASK 04 chưa sinh X hoặc khoảng cách cấp đơn. [Column Roles](../../../results/data_preparation/tables/column_roles.csv)

## 6. Độ phủ và giới hạn đại diện

| Ứng viên | Nguồn/tổng hợp có mặt | Thiếu | Khả dụng tại cutoff |
| --- | ---: | ---: | --- |
| Giờ đặt | 96.470 | 0 | CONFIRMED |
| Cuối tuần | 96.470 | 0 | CONFIRMED |
| Khoảng cách, chỉ tính đầu vào khách và toàn bộ người bán | 95.342 | 1.128 | UNKNOWN |
| Phí vận chuyển | 96.470 | 0 | UNKNOWN |
| Số dòng mặt hàng | 96.470 | 0 | ASSUMED |
| Tổng cân nặng | 96.448 | 22 | ASSUMED |
| Tổng thể tích | 96.454 | 16 | ASSUMED |

Lọc đủ đầu vào cả bảy ứng viên chỉ là đối chứng. Nếu áp dụng, còn 95.320 đơn với 6.464 trễ (6,78%), mất 1.150 đơn và 70 ca trễ. Pipeline giữ các đơn có nhãn bị thiếu đầu vào để TASK 05–06 đánh giá. Cohort đại diện cho đơn đã giao có đủ mốc. Riêng tháng 09–10/2018 có 20 đơn tạo và không đơn nào đủ nhãn, nên không có tỷ lệ trễ cho hai tháng đó. Tỷ lệ giữ ở SP là 97,00%, RJ 96,09% và RR 89,13% trên chỉ 46 đơn. Geo dùng snapshot tĩnh và không chứng minh địa chỉ hay thông tin sản phẩm đã có ở cutoff. [Độ phủ](../../../results/data_preparation/tables/feature_coverage.csv) · [Tháng, bang, trạng thái và giá trị thiếu](../../../results/data_preparation/tables/selection_bias_by_group.csv)

## 7. Tệp mới và cập nhật

| Nhóm | Tệp |
| --- | --- |
| Pipeline | [run_data_preparation.py](../../../src/data_processing/run_data_preparation.py), [clean_data.py](../../../src/data_processing/clean_data.py), [integrate_data.py](../../../src/data_processing/integrate_data.py), [build_target.py](../../../src/data_processing/build_target.py), [preparation_audit.py](../../../src/data_processing/preparation_audit.py), [preparation_schema.py](../../../src/data_processing/preparation_schema.py) |
| Cấu hình và kiểm thử | [data_preparation.json](../../../configs/data_preparation.json), [test_data_preparation.py](../../../tests/test_data_preparation.py), [.gitignore](../../../.gitignore) |
| CSV local | [clean_orders.csv](../../../data/processed/clean_orders.csv) 96.470 × 18, [order_item_support.csv](../../../data/interim/order_item_support.csv) 110.189 × 12, [zip_reference.csv](../../../data/interim/zip_reference.csv) 19.003 × 4 |
| Bằng chứng | 12 CSV tổng hợp và [manifest](../../../results/data_preparation/tables/clean_dataset_manifest.csv). Dùng bảng để đối soát số liệu chính xác. |
| Tài liệu thêm hoặc cập nhật | Giao thức, báo cáo này, README dự án và hai README dữ liệu, MASTER CONTEXT, TASK ROADMAP, Decision Log, Data Card, Data Dictionary, Data Relationships, Risk Register, Requirements Traceability, AI Use Log và Contribution Log. |

## 8. Kiểm thử và tái lập

- **Môi trường và đầu vào.** Phiên bản Python, pandas 2.3.3, NumPy 2.2.6, Matplotlib 3.10.8 và các phụ thuộc khớp phiên bản đã ghim. Chín CSV gốc khớp Data Manifest trước và sau pipeline. Tám CSV khảo sát TASK 02, 13 CSV và bảy PNG EDA giữ nguyên SHA-256.
- **Unit test.** 14 test đạt về giao trước, cùng và sau ngày hẹn, mốc thiếu/sai, chronology, đơn nhiều mặt hàng/nhiều người bán, ZIP đa tọa độ/không khớp, khóa xung đột, sản phẩm thiếu và giá trị số 0/không hợp lệ. Kiểm tra schema từ chối cột ngoài danh mục.
- **Kiểm tra độc lập.** Đọc raw bằng `csv` và `datetime` để kiểm chứng toàn bộ 96.470 đơn, lớp nhãn, mốc nguồn và số cờ. Dùng `Decimal` đối chiếu toàn bộ khóa item, phí, cân nặng và thể tích với tệp cấp đơn. Kiểm tra bằng `statistics.median` trên 31 ZIP, cùng cờ đối chiếu bang và độ phủ đầu vào khoảng cách.
- **Tái lập.** Hai lần chạy cùng cấu hình cho SHA-256 giống nhau ở cả **16 tệp** gồm ba CSV dữ liệu, 12 bảng audit và một manifest. SHA-256 của `clean_orders.csv` là `400a654ba8a384530a7c48708f38c297eff7694fa3814dbdd4b796995daa29de`. [Manifest](../../../results/data_preparation/tables/clean_dataset_manifest.csv)

## 9. Quyết định đã khóa và phương án đối chứng

| Mã | Phương án đã khảo sát và phương án được duyệt | Bằng chứng và đánh đổi |
| --- | --- | --- |
| DEC-035 · LOCKED | So timestamp A hoặc ngày lịch B. Đã chốt B cho target, giữ A đối chứng. | B phù hợp điều kiện ghi nhận theo ngày và tránh phân loại 1.292 ca cùng ngày thành trễ chỉ do mốc 00:00. Tỷ lệ B 6,77% so với A 8,11%. Đã duyệt cách so ngày theo snapshot và giả định về độ phân giải, trong khi SLA theo giờ chưa xác minh. |
| DEC-036 · LOCKED | Dùng mọi cặp mốc, dùng trạng thái `delivered` với mốc hợp lệ, hoặc đòi mọi đầu vào feature. Đã chốt phương án thứ hai và kiểm tra khóa, cutoff, chronology trực tiếp. | Giữ 96.470/99.441. Loại 2.963 đơn theo trạng thái và tám đơn thiếu giao. Giữ tối đa mẫu có nhãn. Đã duyệt cohort giám sát, với giới hạn đại diện cho đơn đã giao có mốc hợp lệ. |
| DEC-037 · LOCKED | Loại tất cả cờ, giữ toàn bộ hoặc chỉ loại lỗi chronology làm nhãn mất ý nghĩa. Đã chốt lựa chọn cuối. | Giữ 1.373 đơn có cờ trung gian có nhãn và loại 0 đơn vì lỗi trực tiếp trên snapshot này. Nếu bỏ toàn bộ cờ, B thành 6,85% trên 95.097 đơn. Đã duyệt định nghĩa lỗi nghiêm trọng và giữ cờ trung gian để rà độ nhạy. |
| DEC-038 · LOCKED | Giữ nguyên cả giá trị vật lý 0, bỏ dòng/đơn hoặc chỉ đặt thiếu ở đại lượng không hợp lệ. Đã chốt giữ đơn, giữ phí 0 và giá trị hiếm hợp lệ, chỉ đặt thiếu tại đại lượng lỗi. | Tám dòng cân nặng 0 ở sáu đơn làm thiếu tổng cân nặng, không làm mất nhãn. Quy tắc tổng đủ dòng tránh báo thiếu thành 0 hoặc thành số tổng thấp giả tạo. Đã duyệt quy tắc miền giá trị và chính sách giữ thiếu, chưa duyệt imputation. |
| DEC-039 · LOCKED | Mean/median trên mọi ZIP qua sàng lọc, hoặc median cặp phân biệt và kiểm tra bang. Đã chốt phương án median kiểm tra bang. | 19.003 thay vì 19.011 ZIP, độ phủ đầu vào ở cohort 98,83% thay vì 99,50%. Đổi độ phủ lấy sự nhất quán bang. Median là proxy, chưa xác minh thời điểm có sẵn. Đã duyệt bảng ZIP ứng viên, chưa duyệt công thức khoảng cách. |
| DEC-040 · LOCKED | Ghép geo thô, chọn ngẫu nhiên một người bán hoặc ghép bảng ZIP duy nhất, tổng hợp item trước và giữ từng người bán. Đã chốt lựa chọn cuối. | Không nhân bản Orders. Giữ 110.189 dòng item trong cohort. Cần đọc cả ba bảng để tái tạo nguồn khoảng cách, nên tốn thêm dung lượng local. Đã duyệt hợp đồng ghép, schema và phương thức lưu cục bộ. |

## 10. Trạng thái và nội dung chuyển tiếp

W09 và W18 đã **RESOLVED** theo DEC-035. W22 đã **RESOLVED** theo DEC-036 và DEC-038. W23 đã **RESOLVED** theo DEC-037. Có **10 mục DEFERRED**. W10, W11, W19, W20 và W21 thuộc TASK 05. W12–W14 thuộc TASK 06, W15 thuộc TASK 13 và W16 thuộc TASK 16. Với W11 và W19, phần tích hợp và chuẩn hóa thuộc TASK 04 đã hoàn tất. DEC-001–DEC-034 giữ LOCKED. Quyết định tiếp theo bắt đầu từ DEC-041. [Decision Log](../../decisions/DECISION_LOG.md)

Working Tree chứa các thay đổi local TASK 02–04. Index trống. Dữ liệu raw, dữ liệu dẫn xuất cấp đơn/dòng hàng/ZIP và hai tài liệu căn cứ được Git bỏ qua. Không stage, commit, push, tạo checkpoint hoặc triển khai TASK 05. TASK 04 đã đóng trên local.

## 11. Nghiệm thu, dọn dẹp và xác minh cuối

Sinh viên nghiệm thu **PASS — APPROVED**, chốt DEC-035–DEC-040 và duyệt ba bảng dữ liệu, 12 bảng audit, manifest và kết quả kiểm thử. Hoàn tất quy trình `PASS → APPROVED → CLEANED → VERIFIED → CLOSED_LOCAL`. [Decision Log](../../decisions/DECISION_LOG.md)

### Dọn dẹp và bảo toàn

Quét workspace, gồm các thư mục ẩn và khu vực Git bỏ qua. Kiểm tra 54 CSV và PNG, không thấy cặp trùng nội dung. Không phát hiện cache có thể dọn ngoài môi trường được bảo vệ, tệp log, script thử nghiệm dư thừa, thư mục rỗng hay thư mục kiểm chứng còn sót. **Đã xóa 0 tệp, giải phóng 0 byte**. Thư mục tạm do phép tái lập tạo đã được thu hồi sau khi đối chiếu.

Giữ chín CSV nguồn, Data Manifest, toàn bộ bằng chứng TASK 00–03, ba CSV dữ liệu TASK 04, 12 bảng audit và manifest. Giữ pipeline, cấu hình, unit test, `requirements.txt`, tài liệu quản lý, báo cáo TASK, DOCX, PNG căn cứ, Python runtime và `.venv`. Ba CSV dữ liệu và 12 bảng audit giữ nguyên từng byte.

### Kiểm thử và tính toàn vẹn

- **Môi trường.** Python 3.12.10 x64 từ `.venv`. Đủ 13 phụ thuộc đúng phiên bản đã ghim, gồm pandas 2.3.3, NumPy 2.2.6 và Matplotlib 3.10.8. `pip check` đạt.
- **Unit test.** Chạy lại toàn bộ 14 test đã nghiệm thu, tất cả đạt. Mã pipeline, cấu hình và test giữ nguyên.
- **Nguồn và kết quả trước TASK 04.** Cả chín CSV raw khớp SHA-256 trong Data Manifest. Tám CSV TASK 02, 13 CSV và bảy PNG EDA giữ nguyên SHA-256. Đủ 14 phát hiện EDA, giữ nguyên báo cáo TASK 00–03 và hai tài liệu căn cứ.
- **Tái lập 16 đầu ra.** Chạy entrypoint đã nghiệm thu vào thư mục riêng, dùng đúng cấu hình gốc. Trước cập nhật trạng thái, cả 16 đầu ra tái lập đều trùng SHA-256 với bộ đã nghiệm thu. Kiểm tra lại bằng thư viện chuẩn trên toàn bộ cohort, nhãn từng đơn, khóa item, các tổng cân nặng, thể tích và phí. Đối chiếu thêm 31 ZIP.
- **Metadata có chủ đích.** Sau kiểm tra, cập nhật duy nhất ba trường `status` trong manifest từ `PROPOSED` sang `APPROVED`. SHA-256 manifest từ `0166142cf24d8a5a1bad32b4e8234666de8d8ebb7c3c93eef9fd276ea6a0080d` thành `70d832779e6c52bd165a5c3100cc3a30706cf0bae0e8c2b9455738b183a5e902`. Mọi trường khác và hash của 15 tệp dữ liệu, audit giữ nguyên. [Manifest đã nghiệm thu](../../../results/data_preparation/tables/clean_dataset_manifest.csv)

### Số liệu đã đối soát

| Hạng mục | Kết quả |
| --- | ---: |
| Tổng đơn nguồn / đơn ngoài cohort | 99.441 / 2.971 |
| Cohort chính thức / số cột | 96.470 / 18 |
| Trễ / đúng hoặc sớm hạn / tỷ lệ trễ | 6.534 / 89.936 / 6,77% |
| Mất cân bằng lớp đúng hoặc sớm : trễ | 13,76:1 |
| Đổi nhãn từ A sang B / giữ cờ chronology trung gian | 1.292 / 1.373 |
| ZIP đại diện / đơn đủ đầu vào khoảng cách | 19.003 / 95.342 |
| Thiếu tổng cân nặng / thiếu tổng thể tích | 22 / 16 |
| Dòng bảng hỗ trợ item / dòng phí 0 trong cohort | 110.189 / 381 |

`clean_orders.csv` giữ **18.287.202 byte** và SHA-256 `400a654ba8a384530a7c48708f38c297eff7694fa3814dbdd4b796995daa29de`. Đã xác minh `order_id` duy nhất, target chỉ có 0/1 và không thiếu. Các phép ghép giữ đúng grain. Bảy đặc trưng ứng viên và trạng thái CONFIRMED, UNKNOWN, ASSUMED giữ như mục 6. Giữ toàn bộ 96.470 đơn, kể cả các đơn thiếu đầu vào. Các cột sạch giữ `allowed_direct_model_input = NO`.

### Git và trạng thái đóng

Nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`. Index trống. Working Tree giữ các thay đổi TASK 02–04 chưa commit. Dữ liệu raw, ba bảng dẫn xuất và hai tài liệu căn cứ vẫn được Git bỏ qua. Không stage, commit, push, tạo checkpoint, tag hoặc nhánh. TASK 05 chưa bắt đầu. Trạng thái cuối **CLOSED_LOCAL**.

