# Data Dictionary — Sáu bảng Olist trong phạm vi

Các giá trị CSV được đọc nguyên dạng chuỗi bằng Python. Kiểu nghiệp vụ và biểu diễn quan sát
được kiểm tra trong bộ nhớ, không ghi ngược dữ liệu. Ô trắng hoặc chỉ có khoảng trắng là thiếu.
Số giá trị phân biệt đếm trên biểu diễn nguồn, bỏ ô thiếu. Mẫu chỉ là từ vựng trạng thái hoặc mã bang.
Bảng máy đọc được gồm min/max, định dạng, giá trị hợp lệ và mẫu an toàn trong
[column_profile.csv](../results/data_profile/column_profile.csv).

**Cutoff** là thời điểm tạo đơn theo DEC-004 và DEC-021. CONFIRMED có cơ sở, ASSUMED
là giả định nghiệp vụ, UNKNOWN thiếu bằng chứng, UNAVAILABLE là thông tin phát sinh sau cutoff.
Vai trò gồm Identifier, Candidate Feature, Target Source, Post-cutoff Information, Analysis-only,
Unused và Pending Verification. Feature Set chính thức được trình tại TASK 05.

## olist_orders_dataset.csv

| Cột | Kiểu CSV → nghiệp vụ | Ý nghĩa | Đơn vị | Khóa | Thiếu | Phân biệt | Vai trò | Dùng làm feature | Cutoff | Rủi ro hoặc ghi chú |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| `order_id` | str → ID | Định danh đơn hàng | — | PK | 0 (0.0%) | 99441 | Identifier | Khóa | CONFIRMED | Chỉ dùng định danh |
| `customer_id` | str → ID | Định danh khách hàng gắn với đơn | — | FK customers | 0 (0.0%) | 99441 | Identifier | Khóa | CONFIRMED | Khóa liên kết, không dùng trực tiếp trong mô hình |
| `order_status` | str → category | Trạng thái trong snapshot | — | — | 0 (0.0%) | 8 | Post-cutoff Information | Không | UNAVAILABLE | Trạng thái cuối có thể phản ánh kết quả giao |
| `order_purchase_timestamp` | str → timestamp | Thời điểm tạo đơn và cutoff | — | — | 0 (0.0%) | 98875 | Candidate Feature | Dẫn xuất | CONFIRMED | Giờ/ngày dẫn xuất; múi giờ chưa xác minh |
| `order_approved_at` | str → timestamp | Thời điểm duyệt đơn | — | — | 160 (0.160899%) | 90733 | Post-cutoff Information | Không | UNAVAILABLE | Không thay thế cutoff đã LOCKED |
| `order_delivered_carrier_date` | str → timestamp | Bàn giao cho đơn vị vận chuyển | — | — | 1783 (1.793023%) | 81018 | Post-cutoff Information | Không | UNAVAILABLE | Mốc sau cutoff; chỉ kiểm tra kỹ thuật |
| `order_delivered_customer_date` | str → timestamp | Giao thực tế cho khách hàng | — | — | 2965 (2.981668%) | 95664 | Target Source | Không | UNAVAILABLE | Nguồn target, không dùng làm feature |
| `order_estimated_delivery_date` | str → timestamp | Cam kết giao dự kiến trong snapshot | — | — | 0 (0.0%) | 459 | Target Source | Không trong danh sách đề xuất | UNKNOWN | Nguồn target; lịch sử điều chỉnh cam kết không quan sát được |

## olist_order_items_dataset.csv

| Cột | Kiểu CSV → nghiệp vụ | Ý nghĩa | Đơn vị | Khóa | Thiếu | Phân biệt | Vai trò | Dùng làm feature | Cutoff | Rủi ro hoặc ghi chú |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| `order_id` | str → ID | Định danh đơn của dòng hàng | — | PK ghép; FK orders | 0 (0.0%) | 98666 | Identifier | Khóa | CONFIRMED | Không dùng trực tiếp trong mô hình |
| `order_item_id` | str → integer | Chỉ số dòng hàng trong đơn | chỉ số | PK ghép | 0 (0.0%) | 21 | Candidate Feature | Tổng hợp | ASSUMED | Snapshot không chứng minh danh sách dòng hàng tại cutoff |
| `product_id` | str → ID | Định danh sản phẩm | — | FK products | 0 (0.0%) | 32951 | Identifier | Khóa | ASSUMED | Chưa xác thực phiên bản dòng hàng tại cutoff |
| `seller_id` | str → ID | Định danh người bán của dòng hàng | — | FK sellers | 0 (0.0%) | 3095 | Pending Verification | Khóa | UNKNOWN | Thời điểm phân công hay đổi người bán không tồn tại trong snapshot |
| `shipping_limit_date` | str → timestamp | Hạn người bán gửi hàng | — | — | 0 (0.0%) | 93318 | Pending Verification | Không trong danh sách đề xuất | UNKNOWN | Có thể được lập hoặc chỉnh sau cutoff; không phải mốc bàn giao thực tế |
| `price` | str → decimal | Giá dòng hàng | tiền nguồn | — | 0 (0.0%) | 5968 | Analysis-only | Không trong danh sách đề xuất | UNKNOWN | Tài liệu nguồn không kèm lịch sử giá tại cutoff |
| `freight_value` | str → decimal | Phí vận chuyển của dòng hàng | tiền nguồn | — | 0 (0.0%) | 6999 | Pending Verification | Tổng hợp nếu được xác minh | UNKNOWN | Chưa chứng minh là giá báo tại cutoff, có thể có điều chỉnh sau |

## olist_products_dataset.csv

| Cột | Kiểu CSV → nghiệp vụ | Ý nghĩa | Đơn vị | Khóa | Thiếu | Phân biệt | Vai trò | Dùng làm feature | Cutoff | Rủi ro hoặc ghi chú |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| `product_id` | str → ID | Định danh sản phẩm | — | PK | 0 (0.0%) | 32951 | Identifier | Khóa | ASSUMED | Chỉ dùng liên kết; bản danh mục tại cutoff chưa xác minh |
| `product_category_name` | str → category | Tên danh mục tiếng Bồ Đào Nha | — | — | 610 (1.851234%) | 73 | Analysis-only | Không trong danh sách đề xuất | ASSUMED | Danh mục snapshot có thể cập nhật |
| `product_name_lenght` | str → integer | Độ dài tên sản phẩm; chính tả cột theo nguồn | ký tự | — | 610 (1.851234%) | 66 | Unused | Không | UNKNOWN | Ngoài các biến dự kiến |
| `product_description_lenght` | str → integer | Độ dài mô tả; chính tả cột theo nguồn | ký tự | — | 610 (1.851234%) | 2960 | Unused | Không | UNKNOWN | Ngoài các biến dự kiến |
| `product_photos_qty` | str → integer | Số ảnh của sản phẩm | ảnh | — | 610 (1.851234%) | 19 | Unused | Không | UNKNOWN | Ngoài các biến dự kiến |
| `product_weight_g` | str → integer | Khối lượng danh mục sản phẩm | g | — | 2 (0.00607%) | 2204 | Candidate Feature | Tổng hợp | ASSUMED | Cần đối chiếu phiên bản danh mục tại cutoff |
| `product_length_cm` | str → integer | Chiều dài sản phẩm | cm | — | 2 (0.00607%) | 99 | Candidate Feature | Dẫn xuất | ASSUMED | Kích thước danh mục, không phải kiện thực tế |
| `product_height_cm` | str → integer | Chiều cao sản phẩm | cm | — | 2 (0.00607%) | 102 | Candidate Feature | Dẫn xuất | ASSUMED | Cần xác minh dữ liệu ghi nhận trước cutoff |
| `product_width_cm` | str → integer | Chiều rộng sản phẩm | cm | — | 2 (0.00607%) | 95 | Candidate Feature | Dẫn xuất | ASSUMED | Cần xác minh dữ liệu ghi nhận trước cutoff |

## olist_sellers_dataset.csv

| Cột | Kiểu CSV → nghiệp vụ | Ý nghĩa | Đơn vị | Khóa | Thiếu | Phân biệt | Vai trò | Dùng làm feature | Cutoff | Rủi ro hoặc ghi chú |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| `seller_id` | str → ID | Định danh người bán | — | PK | 0 (0.0%) | 3095 | Identifier | Khóa | UNKNOWN | Thời điểm phân công người bán của dòng hàng chưa rõ |
| `seller_zip_code_prefix` | str → ZIP | Tiền tố mã bưu chính người bán | mã | Tra cứu geo | 0 (0.0%) | 2246 | Candidate Feature | Dẫn xuất | UNKNOWN | Địa điểm gửi ở cutoff chưa được xác minh |
| `seller_city` | str → category | Thành phố người bán | — | — | 0 (0.0%) | 611 | Analysis-only | Không trong danh sách đề xuất | UNKNOWN | Có thể phản ánh snapshot địa chỉ |
| `seller_state` | str → category | Mã bang người bán | — | — | 0 (0.0%) | 23 | Analysis-only | Không trong danh sách đề xuất | UNKNOWN | Có thể phản ánh snapshot địa chỉ |

## olist_customers_dataset.csv

| Cột | Kiểu CSV → nghiệp vụ | Ý nghĩa | Đơn vị | Khóa | Thiếu | Phân biệt | Vai trò | Dùng làm feature | Cutoff | Rủi ro hoặc ghi chú |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| `customer_id` | str → ID | Khóa khách hàng gắn với đơn | — | PK | 0 (0.0%) | 99441 | Identifier | Khóa | CONFIRMED | Định danh của đơn theo mô tả nguồn, không dùng trực tiếp |
| `customer_unique_id` | str → ID | Định danh nhận biết khách mua lặp | — | Định danh lặp | 0 (0.0%) | 96096 | Identifier | Không | UNKNOWN | Không phải PK; tránh đưa ID vào mô hình hoặc công bố mẫu |
| `customer_zip_code_prefix` | str → ZIP | Tiền tố mã bưu chính địa chỉ giao | mã | Tra cứu geo | 0 (0.0%) | 14994 | Candidate Feature | Dẫn xuất | ASSUMED | Có thể không phản ánh lịch sử thay đổi địa chỉ |
| `customer_city` | str → category | Thành phố địa chỉ giao | — | — | 0 (0.0%) | 4119 | Analysis-only | Không trong danh sách đề xuất | ASSUMED | Snapshot không chứng minh thời điểm xác nhận địa chỉ |
| `customer_state` | str → category | Mã bang địa chỉ giao | — | — | 0 (0.0%) | 27 | Analysis-only | Không trong danh sách đề xuất | ASSUMED | Dùng mô tả phạm vi; không công bố theo cấp cá nhân |

## olist_geolocation_dataset.csv

| Cột | Kiểu CSV → nghiệp vụ | Ý nghĩa | Đơn vị | Khóa | Thiếu | Phân biệt | Vai trò | Dùng làm feature | Cutoff | Rủi ro hoặc ghi chú |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| `geolocation_zip_code_prefix` | str → ZIP | Tiền tố mã bưu chính của tọa độ | mã | Tra cứu lặp | 0 (0.0%) | 19015 | Candidate Feature | Tra cứu | ASSUMED | Nhiều dòng trên một tiền tố, tránh ghép trực tiếp |
| `geolocation_lat` | str → decimal | Vĩ độ | độ | — | 0 (0.0%) | 717372 | Candidate Feature | Dẫn xuất | ASSUMED | Dữ liệu tham chiếu, không có mốc hiệu lực lịch sử |
| `geolocation_lng` | str → decimal | Kinh độ | độ | — | 0 (0.0%) | 717615 | Candidate Feature | Dẫn xuất | ASSUMED | Không phải vị trí hoặc tuyến đường thực tế |
| `geolocation_city` | str → category | Tên thành phố theo bảng tham chiếu | — | — | 0 (0.0%) | 8011 | Analysis-only | Không trong danh sách đề xuất | ASSUMED | Khác biệt cách viết giữa nguồn |
| `geolocation_state` | str → category | Mã bang theo bảng tham chiếu | — | — | 0 (0.0%) | 27 | Analysis-only | Không trong danh sách đề xuất | ASSUMED | Cần đối chiếu đồng nhất danh mục khi dùng |

## Schema dữ liệu sạch đã nghiệm thu TASK 04

[Danh mục vai trò cột](../results/data_preparation/tables/column_roles.csv) là phần mở rộng của Data Dictionary cho các tệp dẫn xuất. Mỗi dòng ghi tên cột, kiểu dữ liệu, ý nghĩa, nguồn, đơn vị, cách xử lý, vai trò chính và phụ, số giá trị thiếu, khả dụng tại cutoff và quyền dùng trực tiếp làm đầu vào.

| Tệp đã nghiệm thu lưu local | Grain và kiểu dữ liệu cần giữ | Vai trò |
| --- | --- | --- |
| `clean_orders.csv` | Một `order_id` kiểu chuỗi. `is_delayed` nhị phân đủ 0/1. Ngày giờ theo snapshot, ZIP kiểu chuỗi giữ số 0 đầu. Các tổng đo giữ thiếu nếu một dòng không hợp lệ. | Khóa, nguồn nhãn, Label Availability, metadata kiểm tra và các tổng hợp cho TASK 05. |
| `order_item_support.csv` | Khóa ghép `order_id` chuỗi và `order_item_id` số nguyên. Khóa sản phẩm/người bán và ZIP kiểu chuỗi. | Giữ quan hệ đơn–dòng hàng–người bán và thuộc tính để kiểm chứng phép tổng hợp. |
| `zip_reference.csv` | Một `zip_prefix` chuỗi năm ký tự, hai tọa độ kiểu số và bang đối chiếu. | Bảng tham chiếu tĩnh, khả dụng tại cutoff vẫn UNKNOWN. |

Mọi cột hiện có `allowed_direct_model_input = NO`. Cờ chất lượng và các biến hậu cutoff chỉ có vai trò kiểm tra. [Giao thức](data_cleaning_protocol.md)

## Feature Dataset đã nghiệm thu TASK 05

[Feature Specification](feature_specification.md) ghi công thức, nguồn, miền, đơn vị, thiếu và danh sách ứng viên. Bốn cột ngoài X gồm khóa đơn, timestamp đặt làm mốc chia tập, timestamp giao quan sát làm metadata cho Label Availability và target nhị phân. [Danh sách đầu vào A/B đã duyệt](../results/feature_engineering/tables/feature_set_proposals.csv)
