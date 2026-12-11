# Feature Specification và Feature Contract — TASK 05

Feature Contract đã LOCKED. Feature Dataset ở trạng thái **APPROVED**, xây từ ba bảng TASK 04 đã nghiệm thu. Cohort 96.470 đơn, 6.534 nhãn trễ, quy tắc nhãn ngày lịch theo DEC-035. Tệp có 11 cột gồm 7 ứng viên và 4 trường metadata hoặc nhãn. Dữ liệu cấp đơn lưu local. [Manifest](../results/feature_engineering/tables/feature_dataset_manifest.csv)

| Đặc trưng | Nhóm | Công thức và nguồn | Kiểu, đơn vị và miền | Quy tắc thiếu | Cutoff |
| --- | --- | --- | --- | --- | --- |
| `purchase_hour` · Giờ đặt hàng | Thời gian | Lấy giờ từ `Orders.order_purchase_timestamp` theo giờ ghi trong snapshot | Int8, giờ 0–23 | Dừng nếu thiếu hoặc mốc không hợp lệ | CONFIRMED |
| `is_weekend_order` · Đơn cuối tuần | Thời gian | Từ cùng timestamp, thứ Bảy/Chủ nhật = 1, ngày thường = 0 | Int8, 0/1 | Dừng nếu thiếu hoặc mốc không hợp lệ | CONFIRMED |
| `seller_customer_distance_km` · Khoảng cách người bán – khách | Vận chuyển | Tra ZIP khách và từng người bán theo DEC-039, kiểm tra bang và lấy max Haversine trên các người bán phân biệt | float64, km, từ 0 đến πR | Thiếu một cặp thì để thiếu cả đơn | UNKNOWN |
| `freight_value` · Phí vận chuyển | Vận chuyển | Tổng `Order Items.freight_value` đã làm sạch trên toàn bộ dòng hàng trong đơn | float64, BRL, hữu hạn ≥0 | Chỉ tổng khi đủ thành phần, giữ 0 hợp lệ | UNKNOWN |
| `item_count` · Số dòng mặt hàng | Hàng hóa | Số dòng theo khóa `(order_id, order_item_id)` | Int64, dòng, ≥1 nếu có dữ liệu | Thiếu dữ liệu item thì giữ thiếu | ASSUMED |
| `order_weight_g` · Tổng trọng lượng | Hàng hóa | Tổng `Products.product_weight_g` trên từng dòng hàng hợp lệ, kể cả sản phẩm lặp ở nhiều dòng | float64, g, hữu hạn >0 | Thiếu một thành phần thì để thiếu tổng, giữ quy tắc DEC-038 | ASSUMED |
| `order_volume_cm3` · Tổng thể tích | Hàng hóa | Tổng tích `length × height × width` danh mục trên từng dòng | float64, cm³, hữu hạn >0 | Thiếu một chiều trên một dòng thì để thiếu tổng | ASSUMED |

Bốn tổng hợp cấp đơn tái sử dụng trực tiếp từ `clean_orders.csv`. Đối soát độc lập bằng số thập phân từ từng dòng `order_item_support.csv` cho toàn cohort. Trọng lượng và thể tích là số đo danh mục. Số dòng là proxy cho lượng hàng theo cấu trúc Olist, vì nguồn không có trường quantity độc lập. [Audit tổng hợp item](../results/feature_engineering/tables/item_aggregation_audit.csv) · [Điều kiện sử dụng theo từng cột](feature_availability.md)

### Khoảng cách

Với vĩ độ φ và kinh độ λ tính bằng radian, tính `a = sin²(Δφ/2) + cos(φ1)cos(φ2)sin²(Δλ/2)` và `d = 2R arcsin(√a)`, với R = 6.371,0088 km. Tái sử dụng hàm Haversine của dự án và chặn sai số số học của `a` trong [0,1]. Kiểm tra miền vĩ độ/kinh độ, ZIP duy nhất và nhất quán bang. Không làm tròn trước khi tổng hợp. Tọa độ trùng cho 0 km hợp lệ. Khoảng cách đường tròn lớn từ điểm đại diện ZIP là proxy địa lý, không đo quãng đường vận chuyển.

Với các khoảng cách hợp lệ d₁…dₛ của s người bán phân biệt, đối chiếu max(dᵢ), Σdᵢ/s và Σ(nᵢdᵢ)/Σnᵢ, trong đó nᵢ là số dòng hàng của người bán i. Ví dụ giả lập với hai người bán cách 100 và 400 km, có lần lượt một và hai dòng hàng, cho **400**, **250** và **300 km**. Thiếu tọa độ người bán thứ hai thì cả ba kết quả cấp đơn để trống. Một người bán cho cùng trị số ở cả ba cách. [So sánh phương pháp](../results/feature_engineering/tables/distance_method_comparison.csv)

DEC-042 chốt max vì mục tiêu ở cấp đơn, và chặng xa nhất là một giả thuyết nghiệp vụ có thể giải thích từ danh sách người bán. Đặc trưng chỉ có ý nghĩa nếu biết đủ điểm xuất hàng và giao hàng tại cutoff. Mean thông thường biểu diễn khoảng cách điển hình giữa các nguồn cung. Mean có trọng số thay đổi theo cơ cấu dòng hàng, không đo số kiện hoặc tỷ lệ chi phí. Trong Streamlit sau này có thể giải thích max là khoảng cách ước tính của chặng xa nhất, kèm trạng thái thiếu và điều kiện đầu vào. Không khẳng định chặng xa quyết định thời gian hoàn tất. Không dùng target, tương quan với target hay hiệu suất để chọn công thức.

### Danh sách model input và metadata

- **Feature Set A — Confirmed, đối chứng.** `purchase_hour`, `is_weekend_order`. Hai đầu vào đều được xác nhận khả dụng tại mốc đặt.
- **Feature Set B — Extended, phạm vi nghiên cứu chính có điều kiện.** `purchase_hour`, `is_weekend_order`, `seller_customer_distance_km`, `freight_value`, `item_count`, `order_weight_g`, `order_volume_cm3`. Khi chưa xác minh đủ dữ liệu đúng cutoff, diễn giải B trên snapshot và không tự động kích hoạt làm chế độ dự báo thực tế. [Điều kiện triển khai](feature_availability.md)
- **Giao thức so sánh.** Theo DEC-044, A và B dùng cùng cohort, quy tắc chia theo thời gian, Label Availability và phương pháp đánh giá. Không bỏ riêng đơn thiếu ở B, dùng Test để chọn Feature Set/mô hình hoặc dùng EDA toàn kỳ tối ưu Test. TASK 06 trình số mô hình, đối chứng, tuning và tiêu chí lựa chọn. [Cấu hình](../configs/feature_engineering.json) · [Danh sách đầu vào đã duyệt](../results/feature_engineering/tables/feature_set_proposals.csv)

| Trường bổ sung | Vai trò | Quyền dùng làm X |
| --- | --- | --- |
| `order_id` | Identifier | NO |
| `order_purchase_timestamp` | Split Metadata và Prediction Cutoff | NO trực tiếp |
| `order_delivered_customer_date` | Label Availability Metadata, mốc giao quan sát làm proxy cận dưới | NO |
| `is_delayed` | Target | NO |

Cờ chất lượng, thông tin duyệt/bàn giao/trạng thái giao, ID liên kết, chênh ngày giao và kết quả tổng hợp thay thế không được đưa vào danh sách. CSV không có ma trận X được xuất sẵn. TASK 06 xác minh thời điểm nhãn có thể dùng, xây giao thức và chỉ sau đó mới thực hiện split hoặc fit theo dữ liệu phát triển. Các thống kê toàn kỳ hiện có chỉ để kiểm tra phân bố và độ phủ. [Data Leakage Audit](../results/feature_engineering/tables/leakage_audit.csv)

### Tái lập

Chạy từ thư mục gốc với Python 3.12.10 x64 và phụ thuộc hiện có.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m src.feature_engineering.build_features
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -X utf8 tests/verify_feature_dataset.py
```

Lệnh xác minh đầy đủ chạy pipeline hai lần trong thư mục riêng, so SHA-256 giữa hai lần và đối chiếu bộ đã nghiệm thu. Hệ thống kiểm tra manifest nguồn và SHA-256 của cả ba tệp TASK 04 trước khi đọc và trước khi công bố đầu ra. [Báo cáo TASK 05](task_reports/task_05/TASK_05_REPORT.md)

