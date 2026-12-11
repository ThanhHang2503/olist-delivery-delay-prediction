# Báo cáo TASK 02 — Thu thập và khảo sát dữ liệu Olist

- **Ngày kiểm tra** 2026-12-09 (Asia/Saigon).
- **Nghiệm thu** PASS — APPROVED ngày 2026-12-09.
- **Trạng thái cuối** CLOSED_LOCAL.
- **Quy trình** TASK 02–17 đóng local theo `PASS → APPROVED → CLEANED → VERIFIED → CLOSED_LOCAL`. DEC-030–DEC-032 thay phần Git theo từng TASK trong prompt TASK 02.

## 1. Môi trường, Git và kết quả TASK 02.1–02.14

Workspace `D:\olist-delivery-delay-prediction`, nhánh `main`, Python **3.12.10 x64** trong `.venv` độc lập. `pip check` thành công. Khi khảo sát, HEAD local, ref theo dõi và `main` ở GitHub cùng SHA đóng TASK 01 `e38646219d793c2c2570862c7571c23557b51c15`. Sau kiểm thử đóng local, HEAD và ref theo dõi giữ cùng SHA đó. TASK 00 và TASK 01 đã CLOSED. Có **33 quyết định LOCKED**, mã tiếp theo là DEC-034. W09–W16 và W18–W23 giữ DEFERRED.

| Mục | Kết quả | Minh chứng |
| --- | --- | --- |
| 02.1 — Trạng thái | Kiểm tra workspace, Python, Git, báo cáo TASK 01, tài liệu quản lý và hai tài liệu căn cứ. Có thống nhất mốc dự báo, sáu bảng và phạm vi kỹ thuật. | [TASK 01](../task_01/TASK_01_REPORT.md) · [Decision Log](../../decisions/DECISION_LOG.md) |
| 02.2 — Nguồn và tải | Xác minh chủ Olist, phiên bản 2, nguồn Kaggle, giấy phép, ngày cập nhật, hash và CRC gói tải. | [Data Card](../../data_card.md) |
| 02.3 — Bảo vệ bản gốc | Giải nén đúng tên và so SHA-256 từng CSV với ZIP. Bản gốc giữ nguyên ở `data/raw_data/`. Git bỏ qua 9 CSV, theo dõi hướng dẫn. | [Data Manifest](../../../results/data_profile/dataset_manifest.csv) · [Thư mục raw](../../../data/raw_data/README.md) |
| 02.4 — Kiểm kê | Đếm trực tiếp 9 bảng, 6 bảng trong phạm vi và 3 bảng kiểm kê. Ghi dòng, cột, dung lượng, đơn vị, khóa và câu hỏi nghiên cứu. | [Table Profile](../../../results/data_profile/table_profile.csv) |
| 02.5 — Schema | Kiểm tra đủ 38 cột của sáu bảng. Ghi kiểu CSV, cách biểu diễn, kiểu nghiệp vụ, số hợp lệ/thiếu, distinct, min/max khi phù hợp và ví dụ có kiểm soát quyền riêng tư. | [Column Profile](../../../results/data_profile/column_profile.csv) · [Data Dictionary](../../data_dictionary.md) |
| 02.6 — Khóa | Kiểm tra khóa đơn/ghép, thiếu/trùng, định danh lặp và các khóa tra cứu. Đo đối sánh khóa ngoại của sáu cặp. | [Key Integrity](../../../results/data_profile/key_integrity.csv) · [Join Cardinality](../../../results/data_profile/join_cardinality.csv) |
| 02.7 — Chất lượng | Kiểm tra thiếu, trùng, mốc sai thứ tự, giá trị âm/0, ZIP, miền tọa độ, thiếu tham chiếu và đơn nhiều item/người bán. Gắn cờ, giữ nguyên dữ liệu nguồn. | [Data Quality](../../../results/data_profile/data_quality_summary.csv) |
| 02.8 — Quan hệ | Kiểm tra sáu cặp bằng phép ghép thử trên khóa và tính số dòng/đơn, mất đơn khi INNER, mức nhân dòng khi LEFT. Có ERD Mermaid chỉnh sửa được. | [Quan hệ dữ liệu](../../data_relationships.md) |
| 02.9 — Target | Đếm trạng thái, độ phủ mốc và cờ chronology; ghi điều kiện kỹ thuật trước bước gán nhãn. Khảo sát độ trễ quan sát được của kết quả giao. | [Target Availability](../../../results/data_profile/target_availability.csv) |
| 02.10 — Feature | Đủ bảy biến dự kiến. Ghi nguồn, công thức, khóa, đơn vị, độ phủ kỹ thuật, khả năng tại cutoff và nguy cơ leakage/tổng hợp. | [Feature Availability](../../../results/data_profile/feature_availability.csv) |
| 02.11 — Data Card | Có nguồn, giấy phép, provenance, phạm vi, sơ đồ, chất lượng, target/feature availability, quyền riêng tư và giới hạn. | [Data Card](../../data_card.md) |
| 02.12 — Data Dictionary | Định nghĩa và vai trò của toàn bộ 38 cột, với khả năng dùng tại cutoff và ghi chú leakage. | [Data Dictionary](../../data_dictionary.md) |
| 02.13 — Tái lập | Script chuẩn Python đọc tệp gốc, sinh tám CSV và Data Dictionary. Lần chạy lại cho đầu ra khớp SHA-256 và bản gốc không đổi. | [Script](../../../src/data_processing/profile_raw_data.py) · mục 8 |
| 02.14 — Kiểm tra | Rà tài liệu, kết quả, trạng thái DEFERRED, phạm vi Git, tệp nhạy cảm và khả năng tái lập. Cập nhật trạng thái rủi ro bằng bằng chứng. | [Risk Register](../../risk_register.md) · mục 8–10 |

## 2. Nguồn và quy mô thực tế

Nguồn là bộ dữ liệu *Brazilian E-Commerce Public Dataset by Olist* do `olistbr` công bố. API ghi phiên bản 2 và ngày cập nhật `2021-10-01T19:08:27.97Z`, giấy phép **CC BY-NC-SA 4.0**. Đã tải công khai qua GET API Kaggle ngày 2026-12-09. ZIP 44.717.580 byte, SHA-256 `967E41E04FC306FE604E2A693F488995A8B41E5047418F8A5C8E4ABD6DECA784`. Chín CSV giải nén là **126.186.995 byte**, **1.550.922 dòng cộng qua các bảng**, trong đó Orders có 99.441 đơn. [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [API metadata](https://www.kaggle.com/api/v1/datasets/view/olistbr/brazilian-ecommerce) · [Giấy phép CC](https://creativecommons.org/licenses/by-nc-sa/4.0/)

| Bảng | Dòng | Cột | Phạm vi |
| --- | ---: | ---: | --- |
| Orders | 99.441 | 8 | Sáu bảng chính |
| Order Items | 112.650 | 7 | Sáu bảng chính |
| Products | 32.951 | 9 | Sáu bảng chính |
| Sellers | 3.095 | 4 | Sáu bảng chính |
| Customers | 99.441 | 5 | Sáu bảng chính |
| Geolocation | 1.000.163 | 5 | Sáu bảng chính |
| Order Payments | 103.886 | 5 | Kiểm kê, ngoài phạm vi biến đăng ký |
| Order Reviews | 99.224 | 7 | Kiểm kê, thông tin hậu kết quả |
| Product Category Name Translation | 71 | 2 | Kiểm kê, bản dịch tên ngành hàng |

Phạm vi thời gian tạo đơn là **2016-09-04 21:15:19 – 2018-10-17 17:30:18** theo mốc ghi trong nguồn. Dữ liệu đến từ nhiều marketplace tại Brazil. Customers có 27 mã bang/đơn vị liên bang, Sellers có 23 và Geolocation có 27. Đây là độ phủ của dataset tại snapshot, chưa xác nhận đại diện cho quần thể bên ngoài Olist. [Data Card](../../data_card.md) · [Data Manifest](../../../results/data_profile/dataset_manifest.csv)

## 3. Schema, khóa và quan hệ

- **Schema.** Đọc CSV dạng chuỗi và kiểm tra kiểu nghiệp vụ trong bộ nhớ. Timestamp quan sát theo mẫu `YYYY-MM-DD HH:MM:SS`. ZIP giữ dạng chuỗi, cân nặng theo g và kích thước theo cm theo schema Olist. Cột giá/phí dùng đơn vị tiền của nguồn, chưa xác nhận mốc tính phí. Tên gốc `product_name_lenght` và `product_description_lenght` được bảo toàn.
- **Khóa.** Orders, Customers, Products và Sellers có khóa đơn đầy đủ, duy nhất. Khóa `(order_id, order_item_id)` đầy đủ và duy nhất, còn `order_item_id` đứng riêng lặp giữa các đơn. `customer_unique_id` nhận biết khách mua lặp với 96.096 giá trị phân biệt, khác vai trò của `customer_id`.
- **Tham chiếu.** Orders → Customers 1:1 và Item → Products/Sellers N:1 đều khớp 100%. Orders → Items 1:N khớp 98.666/99.441 đơn, INNER mất 775 đơn. LEFT từ Customers → Geolocation tạo 15.083.733 dòng từ 99.441 dòng và INNER làm mất 278 đơn. LEFT Sellers → Geolocation tạo 435.094 dòng từ 3.095 dòng, INNER làm mất 216 đơn có liên kết qua item.
- **ZIP.** Customers có 278 dòng với 157 ZIP phân biệt không khớp geo. Sellers có 7 dòng với 7 ZIP không khớp. Phép ghép kỹ thuật dùng tần suất khóa, đã đối chiếu độc lập số dòng của cạnh Customers → Geolocation bằng SQLite. Chưa ghép geo vào dataset chính thức. [Sơ đồ Mermaid và bảng đối soát](../../data_relationships.md)

## 4. Chất lượng, target availability và feature availability

| Điểm phát hiện | Bằng chứng | Ý nghĩa kỹ thuật |
| --- | --- | --- |
| Trùng và vị trí đáng ngờ | Geo có 261.831 dòng trùng thừa; trong 19.015 ZIP có 17.781 ZIP nhiều cặp lat/lon hợp lệ về toán học và 8 ZIP nhiều mã bang. Có 31 dòng ngoài hộp địa lý sàng lọc. | Trùng dòng là quan sát đã kiểm chứng. Cờ địa lý chờ xác minh, chưa loại dòng hay chọn tọa độ đại diện. |
| Thiếu hoặc số 0 | Hai giá trị thiếu ở mỗi cột khối lượng và ba kích thước, 4 cân nặng bằng 0, 383 phí vận chuyển bằng 0. | Phân biệt thiếu dữ liệu, ngoại lệ và số 0 có thể hợp lý nghiệp vụ. |
| Cấu trúc đơn | 775 đơn không có item, 9.803 đơn nhiều item, 1.278 đơn nhiều người bán. Không thiếu tham chiếu khách hàng từ Orders hoặc người bán từ các dòng item quan sát. | Tách độ phủ theo đơn khỏi tỷ lệ khớp theo item. W11 vẫn mở. |
| Thời gian | 1.382 đơn có tối thiểu một cờ chronology. Hai mốc target đều parse được cho 96.476 đơn; có 2.965 thiếu giao thực tế và 0 thiếu dự kiến. | Các cờ không tự động biến thành tiêu chí loại. Không coi thiếu là giao đúng hạn. |
| Phân bố trạng thái | 96.478 `delivered`, 2.963 trạng thái khác (gồm 625 `canceled`). 8 đơn `delivered` thiếu thời điểm giao thực tế. | Số trạng thái giao thành công khác số dòng có cả hai mốc hợp lệ. |
| Biên quy tắc nhãn | 99.441/99.441 mốc dự kiến ở 00:00:00; 1.292 giao trong cùng ngày lịch với dự kiến trong các cặp parse được. | W09 DEFERRED tới TASK 04. Chưa sinh nhãn `is_delayed` hay tỷ lệ trễ. |

[Chất lượng dữ liệu](../../../results/data_profile/data_quality_summary.csv) · [Độ phủ target](../../../results/data_profile/target_availability.csv)

### Bảy ứng viên đặc trưng

| Đặc trưng | Đủ đầu vào cấu trúc trên 99.441 đơn | Trạng thái cutoff |
| --- | ---: | --- |
| `purchase_hour` | 99.441 | CONFIRMED từ cutoff |
| `is_weekend_order` | 99.441 | CONFIRMED từ cutoff, múi giờ chờ xác minh |
| `seller_customer_distance_km` | 98.173 | UNKNOWN về phân công người bán/địa chỉ tại cutoff; Haversine khả thi nếu chốt tọa độ đại diện |
| `freight_value` | 98.666 | UNKNOWN về thời điểm phí được xác lập hoặc chỉnh sửa |
| Số lượng mặt hàng | 98.666 | ASSUMED, cần xác nhận snapshot dòng hàng |
| `order_weight_g` | 98.650 | ASSUMED, kiểm tra danh mục tại cutoff |
| `order_volume_cm3` | 98.650 | ASSUMED, kiểm tra danh mục và đơn vị |

Độ phủ cấu trúc bao gồm giá trị số 0 hoặc tọa độ hợp lệ toán học đang có cờ. Không hàm ý độ phủ tính được sau xử lý. Trường phát sinh sau cutoff, như thời điểm giao thực tế, được ghi UNAVAILABLE khi xét đầu vào. [Nguồn, công thức và rủi ro từng ứng viên](../../../results/data_profile/feature_availability.csv)

## 5. Data Card, Dictionary và phạm vi công khai

[Data Card](../../data_card.md) ghi provenance, license, chất lượng, rủi ro lựa chọn mẫu và giới hạn quyền riêng tư. [Data Dictionary](../../data_dictionary.md) và CSV hỗ trợ bao phủ toàn bộ 38 cột. Hai tài liệu căn cứ và dữ liệu nguồn tiếp tục lưu local. Kết quả khảo sát dùng các giá trị tổng hợp, không xuất bản định danh, tọa độ theo dòng hoặc nội dung review.

## 6. Rủi ro cập nhật

- **RISK-002/003.** Không quan sát trực tiếp thời điểm nhãn được ghi nhận. Khoảng cách và phí vẫn UNKNOWN tại cutoff.
- **RISK-005/006/017.** Đã định lượng sơ bộ độ phủ và thiếu mốc. 1.292 trường hợp giao cùng ngày cần giám sát ảnh hưởng quy tắc gán nhãn.
- **RISK-008/009/010.** Đã đo ZIP nhiều–nhiều, số dòng nhân sau join, 31 cờ địa lý và số đơn nhiều người bán. Các quy tắc xử lý vẫn chưa chốt. [Risk Register](../../risk_register.md)

## 7. Tệp tạo và chỉnh sửa

| Nhóm | Tệp |
| --- | --- |
| Dữ liệu lưu local | 9 CSV tại `data/raw_data/`; tên và hash trong [manifest](../../../results/data_profile/dataset_manifest.csv) |
| Mã và hướng dẫn | [profile_raw_data.py](../../../src/data_processing/profile_raw_data.py) · [README raw](../../../data/raw_data/README.md) |
| Kết quả CSV | `dataset_manifest.csv`, `table_profile.csv`, `column_profile.csv`, `key_integrity.csv`, `join_cardinality.csv`, `data_quality_summary.csv`, `target_availability.csv`, `feature_availability.csv` tại `results/data_profile/` |
| Tài liệu mới | [Data Card](../../data_card.md), [Data Dictionary](../../data_dictionary.md), [quan hệ dữ liệu](../../data_relationships.md) và báo cáo TASK 02 này |
| Cập nhật quy trình | [README](../../../README.md), [MASTER CONTEXT](../../MASTER_CONTEXT.md), [TASK ROADMAP](../../TASK_ROADMAP.md), [Decision Log](../../decisions/DECISION_LOG.md) |
| Cập nhật theo khảo sát | [Risk Register](../../risk_register.md), [Requirements Traceability](../../requirements_traceability.md), [AI Use Log](../../ai_use_log.md), [Contribution Log](../../contribution_log.md) |

`.gitignore` hiện có đã bao phủ CSV trong thư mục raw và vẫn cho phép văn bản hướng dẫn cùng các bảng khảo sát tổng hợp.

## 8. Kiểm thử và tái lập

- Chạy lại với `.\.venv\Scripts\python.exe -I -B -X utf8 src/data_processing/profile_raw_data.py --collected-on 2026-12-09 --source-version 2`. Không cài thêm thư viện. Dùng Python 3.12.10 x64, thư viện chuẩn.
- Hai lần chạy độc lập cho 8 CSV và Data Dictionary giống nhau theo SHA-256. Chín CSV nguồn khớp hash khi giải nén trước và sau chạy. Thử đầu vào thiếu bảng và thư mục xuất trùng raw, script dừng với thông báo rõ.
- Đối chiếu độc lập số dòng thực tế của cả 9 CSV, khóa ghép và các trường hợp trạng thái/target. SQLite trong bộ nhớ cho 15.083.733 dòng LEFT JOIN Customers → Geolocation, trùng kết quả từ phép thử theo bội số khóa. Kiểm tra 31 cờ tọa độ ngoài hộp địa lý trên CSV nguồn.
- Soát giá trị báo cáo, **121 liên kết Markdown cục bộ**, 14 tệp mới và 8 tệp sửa dự kiến quản lý bằng Git. Chín CSV gốc và hai tài liệu căn cứ bị Git bỏ qua. Pipeline tích hợp, tiền xử lý chính thức, huấn luyện và giao diện nằm ngoài TASK 02.

## 9. Nghiệm thu, quyết định và các mục DEFERRED

Sinh viên nghiệm thu **PASS — APPROVED** và duyệt **DEC-033 · LOCKED**. Bản nghiên cứu là **Olist Kaggle Version 2, CC BY-NC-SA 4.0**, cùng bộ SHA-256 trong Data Manifest. Sáu bảng đăng ký giữ nguyên phạm vi, ba bảng còn lại chỉ kiểm kê. Bảy ứng viên được giữ đến TASK 05 với hai CONFIRMED, hai UNKNOWN và ba ASSUMED như bằng chứng đã nghiệm thu. Tổng số quyết định LOCKED là **33**. Mã tiếp theo là **DEC-034**. [Decision Log](../../decisions/DECISION_LOG.md) · [Manifest](../../../results/data_profile/dataset_manifest.csv)

| Mã | Nội dung | TASK | Trạng thái |
| --- | --- | --- | --- |
| W09 | Quy tắc ngày lịch hoặc timestamp | TASK 04 | DEFERRED |
| W10 | Feature Set chính thức | TASK 05 | DEFERRED |
| W11 | Khoảng cách và đơn nhiều người bán | TASK 02–05, TASK 02 mới cung cấp bằng chứng khảo sát | DEFERRED |
| W12 | Label Availability | TASK 06 | DEFERRED |
| W13 | Tiêu chí lựa chọn mô hình | TASK 06 | DEFERRED |
| W14 | Thứ tự thực nghiệm và khóa Test | TASK 06 | DEFERRED |
| W15 | Thiết kế thí nghiệm do sinh viên tự thiết kế | TASK 13, theo giao thức TASK 06 | DEFERRED |
| W16 | Thiết kế giao diện Streamlit | TASK 16 | DEFERRED |
| W18 | So sánh ngày lịch và timestamp trong 1.292 trường hợp giao cùng ngày dự kiến | TASK 04 | DEFERRED |
| W19 | Chọn tọa độ đại diện theo ZIP Code và kiểm soát nhân dòng khi ghép Geolocation | TASK 04–05 | DEFERRED |
| W20 | Xác định cách tính khoảng cách cho 1.278 đơn nhiều người bán | TASK 05 | DEFERRED |
| W21 | Xác minh khả năng có sẵn tại cutoff của năm ứng viên chưa CONFIRMED | TASK 05 | DEFERRED |
| W22 | Xử lý đơn thiếu mặt hàng và thiếu mốc giao hàng | TASK 04 | DEFERRED |
| W23 | Kiểm tra và xử lý các timestamp có cờ bất thường | TASK 04 | DEFERRED |

## 10. Dọn dẹp, kiểm thử lại và đóng local

| Hạng mục | Kết quả |
| --- | --- |
| Dọn dẹp | Quét toàn bộ workspace, gồm khu vực Git, Python runtime, `.venv`, dữ liệu, mã, tài liệu và kết quả. Không phát hiện tệp rác cần xóa, bản sao CSV khảo sát hay thư mục dự án rỗng. **Xóa 0 tệp, giải phóng 0 byte.** |
| Tệp giữ lại | Chín CSV gốc, Data Manifest, tám CSV khảo sát, script profiler, Data Card, Data Dictionary, sơ đồ quan hệ, quy trình, các nhật ký và báo cáo, hai tài liệu căn cứ, Python runtime và `.venv`. Danh sách tệp tạo/sửa của TASK 02 ở mục 7. Data Dictionary tái sinh đúng byte đã nghiệm thu. |
| Môi trường | Python 3.12.10 x64 trong `.venv` độc lập. `pip check` trả `No broken requirements found.` |
| Tính toàn vẹn | Đủ chín CSV, trong đó sáu bảng nằm trong phạm vi. Kích thước, số dòng/cột và SHA-256 từng CSV khớp Data Manifest. Cả chín hash giữ nguyên sau chạy lại. |
| Tái lập | Chạy thử trong thư mục kiểm chứng tạm bên trong workspace, sau đó chạy đúng lệnh mục 8. Cả hai lần cho tám CSV khảo sát và Data Dictionary khớp SHA-256 bản đã nghiệm thu. Đối chiếu 38 cột, schema/khóa, sáu cạnh ghép, Data Quality, Target Availability và bảy trạng thái Feature Availability. Thư mục kiểm chứng tạm được dọn sau khi chạy. |
| Tài liệu | Có 33 LOCKED, 20 TASK trong 7 giai đoạn, W09–W16 và W18–W23 DEFERRED, sáu bảng và bảy ứng viên. Đã xác minh 135 liên kết Markdown cục bộ và rà AI Use Log cùng Contribution Log. |
| Git | HEAD giữ ở `e38646219d793c2c2570862c7571c23557b51c15` trên `main`. Không stage, commit, push, tạo checkpoint, tag hoặc branch riêng. Chín CSV gốc và hai tài liệu căn cứ vẫn bị Git bỏ qua. Working tree giữ các thay đổi local của TASK 02 theo DEC-030–DEC-032. |

Đã hoàn thành `PASS → APPROVED → CLEANED → VERIFIED → CLOSED_LOCAL`. TASK 03 chờ chỉ thị riêng.
