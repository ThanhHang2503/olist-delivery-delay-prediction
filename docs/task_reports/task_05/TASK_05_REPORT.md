# Báo cáo TASK 05 — Feature Engineering và Feature Set

**CLOSED_LOCAL sau khi sinh viên nghiệm thu PASS — APPROVED.** Feature Dataset ở trạng thái `APPROVED` có **96.470 đơn, 11 cột và 6.534 nhãn trễ (6,77%)**. **Set A — Confirmed** gồm 2 biến đối chứng. **Set B — Extended** gồm 7 biến làm phạm vi nghiên cứu chính có điều kiện. Cả bảy đặc trưng và metadata được lưu cục bộ.

## 1. Trạng thái, môi trường và đầu vào

TASK 00–01 CLOSED, TASK 02–04 CLOSED_LOCAL. Khi bắt đầu TASK 05 có 40 quyết định LOCKED và 10 mục DEFERRED. Sau đóng có 45 quyết định LOCKED, 9 mục RESOLVED và 5 mục DEFERRED. Nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`. Python 3.12.10 x64 trong `.venv`, phụ thuộc khớp 13 phiên bản đã ghim và `pip check` đạt. Đã đối chiếu tài liệu nghiên cứu, bản đăng ký, hình yêu cầu giảng viên và các bằng chứng TASK 02–04. Ba bảng TASK 04 được đọc theo manifest `APPROVED` và đối chiếu SHA-256 trước và sau. Raw chỉ dùng để kiểm tra tính toàn vẹn. [Báo cáo đóng TASK 04](../task_04/TASK_04_REPORT.md) · [Manifest nguồn](../../../results/data_preparation/tables/clean_dataset_manifest.csv)

## 2. Kết quả TASK 05.1–05.15

| Mục | Kết quả | Bằng chứng |
| --- | --- | --- |
| 05.1 | Xác minh trạng thái, môi trường, nguồn và các kết quả đã nghiệm thu. | Mục 1 và 7 |
| 05.2 | Rà nguồn bảng, thời điểm phát sinh và khả dụng, mức độ kiểm chứng và nguy cơ rò rỉ của từng biến. | [Availability Audit](../../../results/feature_engineering/tables/feature_availability.csv) |
| 05.3 | Trích giờ nguyên 0–23 theo snapshot, kiểm tra hai đầu miền và phân bố 24 giờ. | [Quality Audit](../../../results/feature_engineering/tables/feature_quality_audit.csv) |
| 05.4 | Thứ Bảy/Chủ nhật thành 1, ngày còn lại thành 0. Kiểm tra đủ bảy ngày. | [Unit test](../../../tests/test_feature_engineering.py) |
| 05.5 | Dùng Haversine trên ZIP DEC-039, kiểm tra tọa độ và bang nguồn. | [Feature Specification](../../feature_specification.md) |
| 05.6 | So max, mean và item-weighted mean trên cùng tập đủ tọa độ. | [So sánh khoảng cách](../../../results/feature_engineering/tables/distance_method_comparison.csv) · [Multi-seller Audit](../../../results/feature_engineering/tables/multi_seller_audit.csv) |
| 05.7 | Giữ phí tổng TASK 04, kiểm lại tất cả thành phần, gồm phí 0. | [Item Audit](../../../results/feature_engineering/tables/item_aggregation_audit.csv) |
| 05.8 | Đếm dòng hợp lệ trên khóa ghép, đối chiếu số sản phẩm phân biệt và số thứ tự lớn nhất. | [Item Audit](../../../results/feature_engineering/tables/item_aggregation_audit.csv) |
| 05.9 | Dùng tổng trọng lượng danh mục (g), đối soát 22 đơn thiếu. | [Feature Coverage](../../../results/feature_engineering/tables/feature_coverage.csv) |
| 05.10 | Tổng tích ba chiều theo từng dòng (cm³), đối soát 16 đơn thiếu. | [Feature Coverage](../../../results/feature_engineering/tables/feature_coverage.csv) |
| 05.11 | Đo phân bố, số 0, số thiếu, miền, phân vị, skewness và tương quan mô tả giữa các biến. | [Feature Summary](../../../results/feature_engineering/tables/feature_summary.csv) |
| 05.12 | Danh sách cho phép tường minh, tách ID, target, split metadata và mốc nhãn. | [Leakage Audit](../../../results/feature_engineering/tables/leakage_audit.csv) |
| 05.13 | A — Confirmed 2 biến đối chứng, B — Extended 7 biến nghiên cứu chính có điều kiện. | [Feature Set Proposals](../../../results/feature_engineering/tables/feature_set_proposals.csv) |
| 05.14 | Xuất CSV đã nghiệm thu một dòng mỗi đơn, giữ nguyên cohort, nhãn và mốc nguồn cần thiết. | [Manifest](../../../results/feature_engineering/tables/feature_dataset_manifest.csv) |
| 05.15 | 10 test TASK 05, 14 test TASK 04, hai lần tái lập và kiểm chứng độc lập toàn cohort. | [Integration verifier](../../../tests/verify_feature_dataset.py) |

## 3. Công thức, độ phủ và chất lượng đặc trưng

| Đặc trưng | Công thức | Hợp lệ / thiếu | Min–max | Median / P95 | Cutoff |
| --- | --- | ---: | ---: | ---: | --- |
| `purchase_hour` | Giờ của mốc đặt hàng | 96.470 / 0 | 0–23 | 15 / 22 | CONFIRMED |
| `is_weekend_order` | Thứ Bảy hoặc Chủ nhật của mốc đặt = 1 | 96.470 / 0 | 0–1 | 0 / 1 | CONFIRMED |
| `seller_customer_distance_km` | Max Haversine theo người bán phân biệt, đủ mọi cặp | 95.342 / 1.128 | 0–3.398,55 km | 435,04 / 2.097,12 km | UNKNOWN |
| `freight_value` | Tổng phí các dòng đủ giá trị | 96.470 / 0 | 0–1.794,96 BRL | 17,17 / 54,78 BRL | UNKNOWN |
| `item_count` | Đếm khóa ghép dòng mặt hàng | 96.470 / 0 | 1–21 dòng | 1 / 2 | ASSUMED |
| `order_weight_g` | Tổng trọng lượng danh mục trên đủ dòng | 96.448 / 22 | 2–184.400 g | 750 / 10.500 g | ASSUMED |
| `order_volume_cm3` | Tổng tích ba kích thước danh mục theo dòng | 96.454 / 16 | 168–1.476.000 cm³ | 7.254 / 64.000 cm³ | ASSUMED |

Có **1.166 ô thiếu trên 1.150 đơn**, giữ toàn bộ đơn và không điền thiếu. Có 22 khoảng cách 0 hợp lệ, 336 đơn có tổng phí bằng 0, và 381 dòng item có phí bằng 0. Không phát hiện giá trị ngoài miền ở bảy cột ứng viên. Phí, trọng lượng và thể tích có đuôi phải dài. Spearman giữa trọng lượng và thể tích là 0,7813, giữa khoảng cách và phí là 0,5883. Đây là kiểm tra mô tả, không dùng để loại biến. [Các thống kê đầy đủ, gồm Q1, Q3, P99 và độ lệch chuẩn](../../../results/feature_engineering/tables/feature_summary.csv)

Giờ có tính chu kỳ vì 23 giờ liền trước 0 giờ. Snapshot có 2.321 đơn ở giờ 0, đỉnh quan sát 6.475 đơn ở giờ 16 và 22.187 đơn cuối tuần (23,00%). Giữ một biến giờ, chưa mã hóa sin/cos. 110.189 dòng item được đối soát đủ. Đếm theo mã sản phẩm duy nhất cho kết quả khác số dòng ở 6.834 đơn. Số thứ tự lớn nhất hiện trùng số dòng, nhưng công thức đếm khóa hợp lệ không phụ thuộc giả định thứ tự luôn liên tục. Phí, trọng lượng và thể tích đối soát lại với các tổng đã khóa tại TASK 04. [Quality Audit](../../../results/feature_engineering/tables/feature_quality_audit.csv) · [Item Audit](../../../results/feature_engineering/tables/item_aggregation_audit.csv)

## 4. Khoảng cách và nhiều người bán

DEC-042 khóa max Haversine trên các người bán phân biệt. Bán kính 6.371,0088 km và miền hợp lệ của công thức được kiểm tra bằng kiểm thử điểm trùng, 1° trên xích đạo và cặp đối cực. Khoảng cách dựa trên proxy tọa độ ZIP, không dùng dịch vụ tuyến đường. Có **1.275 đơn nhiều người bán** trong cohort chính thức, so với 1.278 đơn toàn nguồn ở TASK 02. Trong cohort nhiều người bán, **1.249 đủ tọa độ, 20 chỉ có một phần cặp hợp lệ và 6 không có cặp hợp lệ**. Giữ thiếu cho cả 26 đơn đó. Trong 95.195 đơn chỉ có một người bán, 94.093 có khoảng cách hợp lệ và 1.102 thiếu.

| Phương án trong 1.249 đơn nhiều người bán đủ tọa độ | Median | P95 | Max |
| --- | ---: | ---: | ---: |
| Max | 524,88 km | 1.810,19 km | 3.203,79 km |
| Mean theo người bán phân biệt | 432,18 km | 1.556,31 km | 3.077,03 km |
| Mean theo số dòng hàng | 430,92 km | 1.556,31 km | 3.077,03 km |

Chênh tuyệt đối max–mean có median **55,41 km** và P95 **316,21 km**. Chênh max–mean theo số dòng có median **52,59 km**, P95 **319,69 km**. Hai cách mean trùng nhau (sai số ≤10⁻¹⁰ km) ở 1.024 đơn. Ví dụ giả lập, hai người bán cách 100 và 400 km với một và hai dòng hàng cho ba kết quả lần lượt 400, 250 và 300 km. Max dễ giải thích như chặng xa nhất có thể liên quan đến thời điểm hoàn tất đơn, nhưng không chứng minh quan hệ đó. Các phương pháp được so trên cùng độ phủ, không dùng target để lựa chọn. [Phân bố và chênh lệch](../../../results/feature_engineering/tables/distance_method_comparison.csv) · [Kiểm tra tọa độ theo nhóm](../../../results/feature_engineering/tables/multi_seller_audit.csv)

## 5. Tính khả dụng, Feature Set và kiểm soát rò rỉ

Bằng chứng xác nhận hai biến thời gian vì dùng trực tiếp mốc đặt hàng. Khoảng cách và phí vẫn **UNKNOWN** do chưa xác minh thời điểm phân công người bán, địa chỉ và báo phí. Số dòng, trọng lượng và thể tích vẫn **ASSUMED** vì không quan sát được lịch sử sửa giỏ hàng và phiên bản danh mục theo thời điểm. Nguồn Olist mô tả hoạt động giao nhiều người bán, nhưng không xác định toàn bộ thông tin hệ thống đã biết tại lúc đặt. [Nguồn Olist](https://www.kaggle.com/olistbr/brazilian-ecommerce/home/) · [Feature Availability](../../feature_availability.md)

**Set A — Confirmed** gồm hai đầu vào `purchase_hour`, `is_weekend_order` để đối chứng. **Set B — Extended** gồm hai biến thời gian, khoảng cách, phí, số dòng, trọng lượng và thể tích, là phạm vi nghiên cứu chính có điều kiện. DEC-044 chỉ cho diễn giải B là dự báo lúc đặt khi các đầu vào được xác minh đúng cutoff. Rủi ro sai lệch theo thời điểm của năm biến vẫn tồn tại. Hai Set dùng cùng cohort, temporal split, Label Availability và nguyên tắc đánh giá. TASK 06 sẽ trình giao thức cụ thể.

Feature Contract tách bảy Candidate Feature và bốn trường ngoài X. `order_id` là Identifier, `order_purchase_timestamp` là Split Metadata và cutoff, `order_delivered_customer_date` là Label Availability Metadata dùng làm proxy cận dưới, và `is_delayed` là Target. Không suy ra thời điểm ghi nhận nhãn thực tế. Các trạng thái cuối, cờ chronology, timestamp duyệt/bàn giao, thời gian giao, ID và dữ liệu hậu cutoff khác không nằm trong danh sách model input. Chưa xuất X, chia tập, fit bộ biến đổi hoặc dùng kết quả toàn kỳ làm căn cứ tối ưu Test. [Feature Contract](../../feature_specification.md) · [Leakage Audit](../../../results/feature_engineering/tables/leakage_audit.csv)

## 6. Dataset và sản phẩm

- [`feature_dataset.csv`](../../../data/processed/feature_dataset.csv) có 96.470 hàng, 11 cột, 11.009.344 byte. SHA-256 `8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4`. Tệp chỉ lưu local, đã ở trạng thái APPROVED và được Git bỏ qua. [Manifest với hash ba đầu vào và cấu hình](../../../results/feature_engineering/tables/feature_dataset_manifest.csv)
- Mã triển khai ở [build_features.py](../../../src/feature_engineering/build_features.py), [features.py](../../../src/feature_engineering/features.py) và [feature_audit.py](../../../src/feature_engineering/feature_audit.py). [Cấu hình](../../../configs/feature_engineering.json), hai tệp kiểm thử, Feature Specification, Feature Availability, báo cáo này, chín bảng audit và một manifest là các tệp mới. Các bảng là số liệu tổng hợp, không xuất bản sao cấp đơn hay biểu đồ EDA lặp.
- Đồng bộ README, MASTER CONTEXT, TASK ROADMAP, Decision Log, Data Card, Data Dictionary, Risk Register, Requirements Traceability, hai nhật ký và README dữ liệu. Sửa cách đóng khối lệnh của hướng dẫn tái lập TASK 04 và thêm quy tắc ignore cho thư mục kiểm chứng TASK 05.

## 7. Kiểm thử và chữ ký đầu ra

- **Unit và integration.** 10 test TASK 05 bao phủ giờ đầu/cuối, bảy ngày, khoảng cách chuẩn, tọa độ thiếu/sai, nhiều người bán, seller nhiều dòng, totals thiếu/0, quan hệ khóa, nhãn, schema và Feature Availability. 14 test TASK 04 cũng đạt.
- **Kiểm chứng độc lập.** Đọc CSV bằng thư viện chuẩn để đối chiếu từng khóa, bốn tổng hợp đã nghiệm thu, nhãn, metadata và hai biến thời gian. Tính lại khoảng cách theo định luật cosin cầu trên từng đơn đủ đầu vào, theo dõi thiếu ở mọi đơn và đối chiếu ba công thức tổng hợp. Kiểm tra không có target thiếu, không có nhân bản khóa.
- **Tái lập.** Hai lần chạy trên cùng cấu hình cho cùng SHA-256 ở **11 tệp** gồm một dataset, chín bảng audit và một manifest. SHA-256 chín CSV raw, tám CSV khảo sát, 13 CSV và bảy PNG EDA, ba bảng dữ liệu TASK 04, 12 audit và manifest APPROVED giữ nguyên.

## 8. Quyết định đã khóa

| Mã | Quyết định đã duyệt | Bằng chứng, tác động và rủi ro |
| --- | --- | --- |
| DEC-041 · LOCKED | Duyệt giờ nguyên và cờ cuối tuần từ mốc đặt, dùng quy ước snapshot. Giữ phương án mã hóa chu kỳ cho thiết kế sau nếu được duyệt. | Hai biến đủ ở 96.470 đơn và có căn cứ tại cutoff. Hai biên giờ có tính chu kỳ. Rủi ro chính là diễn giải theo múi giờ không được chứng minh hoặc lấy nhầm ngày giao. |
| DEC-042 · LOCKED | Duyệt Haversine, R = 6.371,0088 km, max theo người bán phân biệt và thiếu nếu một cặp không tính được. Giữ mean và weighted mean để đối chiếu. | 1.249/1.275 đơn nhiều seller đủ đầu vào. Max lớn hơn mean với chênh median 55,41 km. Giải thích được chặng xa nhất, nhưng nhạy với sai số tọa độ và điểm xa. Chỉ áp dụng cho đối chứng có điều kiện khi thời điểm phân công chưa rõ. |
| DEC-043 · LOCKED | Duyệt tái sử dụng tổng đủ dòng theo DEC-038, đếm dòng thay cho số sản phẩm phân biệt hoặc số thứ tự lớn nhất, giữ g và cm³ danh mục. | Đối soát 110.189 dòng, sai khác với TASK 04 bằng 0. Giữ 22 đơn thiếu cân nặng, 16 thiếu thể tích và phí 0 hợp lệ. Lịch sử thuộc tính/dòng hàng còn thiếu. |
| DEC-044 · LOCKED | Duyệt Set A — Confirmed gồm 2 biến làm đối chứng. Set B — Extended gồm 7 biến làm phạm vi nghiên cứu chính có điều kiện. Chi tiết so sánh chờ TASK 06. | Giữ đủ bảy ứng viên và trạng thái 2 CONFIRMED, 3 ASSUMED, 2 UNKNOWN. B giữ các nhóm vận chuyển và hàng hóa. Diễn giải kết quả B trên snapshot khi chưa xác minh đủ đầu vào đúng cutoff. Chưa đo hiệu suất hay so sánh mô hình. |
| DEC-045 · LOCKED | Duyệt Feature Contract, danh sách cột tường minh và dataset local đủ 96.470 đơn có nhãn. Giữ bốn trường dành cho ID, target, split và nhãn. | Không đưa metadata vào X. Không lọc 1.150 đơn thiếu ít nhất một ứng viên. Metadata giao quan sát hữu ích cho TASK 06 nhưng chưa xác nhận thời điểm nhãn thực sự có sẵn. |

## 9. Mục DEFERRED và trạng thái Git

| Mã | Kết quả nghiệm thu | Giới hạn hiện tại |
| --- | --- | --- |
| W10 | RESOLVED theo DEC-044–DEC-045. | B đã duyệt cho nghiên cứu snapshot có điều kiện. Giao thức TASK 06 chưa chốt. |
| W11 | RESOLVED theo DEC-042, max theo người bán phân biệt và giữ thiếu. | Khoảng cách là proxy, phụ thuộc thời điểm phân công và địa chỉ. |
| W19 | RESOLVED theo DEC-042, áp dụng ZIP DEC-039 và kiểm tra bang, tọa độ. | Bảng tham chiếu tĩnh không xác nhận khả dụng tại cutoff. |
| W20 | RESOLVED theo DEC-042, dùng max và giữ hai đối chứng mô tả. | Chặng xa nhất là giả thuyết nghiệp vụ. |
| W21 | RESOLVED về chính sách dùng A/B theo DEC-044. | Năm biến chưa được xác nhận vẫn giữ UNKNOWN hoặc ASSUMED. |

Còn năm mục **DEFERRED**. W12–W14 thuộc TASK 06, W15 thuộc TASK 13 và W16 thuộc TASK 16. DEC-001–DEC-040 vẫn LOCKED. Git index trống, HEAD và nhánh giữ nguyên. Không stage, commit, push hay tạo checkpoint. TASK 06 chưa bắt đầu.

## 10. Nghiệm thu và đóng TASK 05

Sinh viên nghiệm thu **PASS — APPROVED** và duyệt DEC-041–DEC-045. Khi trình nghiệm thu, Codex đề xuất Confirmed làm phạm vi chính và Extended làm đối chứng. Sinh viên điều chỉnh quyết định cuối thành **Set A — Confirmed làm đối chứng** và **Set B — Extended làm phạm vi nghiên cứu chính có điều kiện**. Giao thức cụ thể của TASK 06 vẫn chờ duyệt, gồm số mô hình, đối chứng, ngân sách tuning và tiêu chí chọn mô hình. [Decision Log](../../decisions/DECISION_LOG.md)

### Cleanup và bảo toàn

Đã quét workspace, gồm tệp ẩn, thư mục Git bỏ qua và 65 CSV/PNG để kiểm tra trùng lặp. Không phát hiện cache cần dọn trong mã dự án, tệp tạm, debug log, script dư thừa, CSV/PNG trùng hoặc thư mục rỗng. **Xóa 0 tệp, giải phóng 0 byte.** Các thư mục do việc kiểm chứng tạo được thu hồi khi chạy xong.

Giữ dữ liệu nguồn, Data Manifest, hồ sơ TASK 00–04, hai tài liệu căn cứ, ba đầu vào TASK 04 và 11 đầu ra TASK 05. Giữ mã pipeline, cấu hình, unit test, integration verifier, tài liệu đặc tả, nhật ký, báo cáo, runtime và `.venv`. Chỉ cập nhật cấu hình, mã kiểm tra policy và metadata để áp dụng DEC-044. Công thức, cohort, nhãn, Feature Dataset và sáu bảng số liệu định lượng giữ nguyên.

### Kiểm thử và SHA-256

- **Môi trường:** Python 3.12.10 x64 chạy từ `.venv`. Đủ 13 phiên bản được ghim, `pip check` đạt.
- **Kiểm thử:** 14 test TASK 04 và 10 test TASK 05 đã nghiệm thu tiếp tục đạt. Ba test mới kiểm tra vai trò A/B, từ chối tự động kích hoạt B hoặc gỡ điều kiện cutoff, và từ chối xóa đơn riêng cho B hoặc dùng Test/EDA toàn kỳ để chọn. Tổng cộng **27/27 test đạt**.
- **Tái lập:** Hai lần chạy entrypoint với cấu hình cuối cùng trong hai thư mục riêng cho **11/11 SHA-256 giống nhau**, khớp bộ đã nghiệm thu. Kiểm chứng độc lập từng đơn, nhãn, biến thời gian, tổng hợp item và kết quả khoảng cách của cả ba cách. Bộ dữ liệu cấp đơn vẫn có SHA-256 `8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4` và dung lượng 11.009.344 byte.
- **Toàn vẹn:** Chín CSV raw khớp Data Manifest. Tám CSV TASK 02, 13 CSV và bảy PNG EDA, ba bảng và 12 bảng audit TASK 04 đều giữ SHA-256. Đủ 14 phát hiện EDA. Manifest TASK 04 vẫn APPROVED.

| Tệp quản lý thay đổi | SHA-256 trước | SHA-256 sau | Lý do |
| --- | --- | --- | --- |
| `feature_engineering.json` | `7b4d8f742b071cc963967c79911e8fd4235f6dd84a77610f88a89ecdbd48e284` | `f7da0596ddf1dd99fee1dc2aa9d63e75a894f8afa4d57e1ef217cdc248a6e5d3` | Phiên bản APPROVED, vai trò A/B, điều kiện cutoff và nguyên tắc so sánh |
| `feature_availability.csv` | `4fddd91f20c5258659c052adfc485e29fdb6102664ed7db6bc59661ad61e8dbd` | `efd26fd3c99999c45a2e5d08dcac57fdb86ed99779bc9d2b7c502760ba831682` | Trạng thái khóa và điều kiện sử dụng, giữ nguyên mức bằng chứng |
| `feature_dataset_manifest.csv` | `9da9374f45bd0beeaf9724be155c4c569e65f93717550cd7c44964bd018f175b` | `d50260e291abb34d62036834a3c86f7f8fa2d400cce8865b4f3d9f387c03a061` | Trạng thái APPROVED, phiên bản và hash cấu hình |
| `feature_set_proposals.csv` | `304c3f670e3b074871db5c50ebba5bebb94c7d178b26135b9ba225b974d49369` | `a2d4c0cb7d719b7368ef8d81791e4dacabb70fce5842dbff445a6386dbaff311` | Tên A/B, vai trò nghiên cứu và quyền dùng theo điều kiện |
| `leakage_audit.csv` | `354c22d735890607734e5d16b3b999fa501e71a94cba388131160618a26f8adc` | `5f7a4d93f72ffa1e118524e9b686dbf119ff06620a695baf8226507568bd0e10` | Vai trò Approved Feature, giới hạn sử dụng Set B và giao thức công bằng |

| Tệp giữ nguyên | SHA-256 trước và sau |
| --- | --- |
| `feature_dataset.csv` | `8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4` |
| `distance_method_comparison.csv` | `eb9ce95d8fb9e9beb337239cadf33a650fd7b80b6b84cd3c17d3d577ceb9b951` |
| `feature_coverage.csv` | `b34801ec574c491abc4846c7c0c51deb6f980db030607848b36476ffe39187d0` |
| `feature_quality_audit.csv` | `222cb82a5a90606bb53dbd6e4e31e2d17ed771eeeeccbefe8400ad99a264fa7b` |
| `feature_summary.csv` | `a06fbf1321bb034c997258c922e1b840bfa44581f5257c0b00e48cbadc80152e` |
| `item_aggregation_audit.csv` | `51fa67cd02a832736b579008cfcb918901802026d3aff4b0324286f00b195526` |
| `multi_seller_audit.csv` | `8bfab12b1d364936cdf3ad0b33701abda9d075569797affe6a5859fd9f964f27` |

### Dataset và trạng thái cuối

Dataset **APPROVED** có **96.470 dòng, 11 cột**, 6.534 đơn trễ, 89.936 đơn đúng/sớm và không thiếu target. Có 1.166 ô feature thiếu ở 1.150 đơn. Có 95.320 đơn đủ bảy feature. Số thiếu lần lượt là 1.128 khoảng cách, 22 trọng lượng và 16 thể tích. Bốn trường ngoài X giữ nguyên và không thực hiện điền khuyết, chia tập hoặc huấn luyện.

**45 quyết định LOCKED.** W10, W11, W19, W20 và W21 mới RESOLVED. Bốn mục RESOLVED từ TASK 04 giữ nguyên. Còn năm mục DEFERRED là W12–W16. W21 giải quyết chính sách dùng đặc trưng; rủi ro khả dụng của năm biến vẫn được ghi nhận. Quyết định tiếp theo từ DEC-046.

Nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`. Index trống. Raw, dữ liệu cấp đơn và hai tài liệu căn cứ vẫn được Git bỏ qua. Các thay đổi TASK 02–05 còn ở local. Không stage, commit, push, tạo checkpoint, tag hoặc nhánh. TASK 06 chưa bắt đầu.

**Trạng thái cuối: CLOSED_LOCAL.** `PASS → APPROVED → CLEANED → VERIFIED → CLOSED_LOCAL`.

