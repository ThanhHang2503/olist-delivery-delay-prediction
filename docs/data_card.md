# Data Card — Brazilian E-Commerce Public Dataset by Olist

## Nguồn, giấy phép và cách thu thập

| Hạng mục | Bằng chứng |
| --- | --- |
| Tên và chủ công bố | **Brazilian E-Commerce Public Dataset by Olist**, chủ sở hữu Olist, tài khoản Kaggle `olistbr`. Metadata Kaggle ghi `creatorName` là Francisco Magioli. |
| Phiên bản | `currentVersionNumber: 2` trong API metadata, cập nhật `2021-10-01T19:08:27.97Z`. Lần tải thu được đúng chín CSV trong Data Explorer của phiên bản này. |
| Mục đích công bố | Olist cung cấp dữ liệu giao dịch lịch sử đã ẩn danh từ nhiều marketplace tại Brazil để hỗ trợ các phân tích thương mại điện tử và hiệu quả giao hàng. |
| Giấy phép | **CC BY-NC-SA 4.0**. Giữ ghi công và liên kết giấy phép, sử dụng phi thương mại và tuân thủ ShareAlike khi chia sẻ phần chuyển thể chịu điều kiện giấy phép. |
| Thu thập | Ngày **2026-12-09 (Asia/Saigon)**. Dùng HTTP GET đến `https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce`. Tải công khai thành công, không dùng token. |
| Gói tải | **44.717.580 byte**. SHA-256 `967E41E04FC306FE604E2A693F488995A8B41E5047418F8A5C8E4ABD6DECA784`. |
| Kiểm tra giải nén | ZIP qua kiểm tra CRC toàn bộ thành viên. Đối chiếu tên, độ dài và SHA-256 của từng CSV giải nén với thành viên trong gói. Tổng kích thước CSV **126.186.995 byte**. |
| Bảo quản | Chín CSV nguyên gốc tại `data/raw_data/`, được Git bỏ qua. Tên, kích thước, SHA-256, ngày tải, số dòng và vai trò nằm trong manifest. |

**Bản dữ liệu đã khóa.** DEC-033 cố định Kaggle Version 2 và bộ SHA-256 trong manifest. Mọi kết quả phải truy vết về bản này. Khi công khai kết quả, tuân thủ giấy phép và bảo vệ quyền riêng tư. [Decision Log](decisions/DECISION_LOG.md)

[Nguồn công bố trên Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [API metadata Kaggle](https://www.kaggle.com/api/v1/datasets/view/olistbr/brazilian-ecommerce) · [Điều khoản CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) · [Data Manifest](../results/data_profile/dataset_manifest.csv)

## Mục đích và phạm vi dự án

Dự án khảo sát khả năng phân loại nguy cơ giao trễ của đơn Olist ngay lúc tạo đơn. **Đơn vị nghiên cứu là `order_id`**. Bảng Orders có **99.441 dòng, 99.441 khóa khác nhau**. Đây là quy mô kiểm kê, trước quyết định điều kiện nhãn hoặc mô hình. Mốc tạo đơn quan sát từ **2016-09-04 21:15:19** đến **2018-10-17 17:30:18**, theo giờ nguồn, chưa xác nhận múi giờ. Dữ liệu ghi **27 mã bang/đơn vị liên bang** trong Customers, **23** trong Sellers và **27** trong Geolocation. Phạm vi quan sát là hệ sinh thái Olist ở Brazil trong giai đoạn này. [Phạm vi thời gian](../results/data_profile/target_availability.csv) · [Số mã bang phân biệt](../results/data_profile/column_profile.csv)

| Bảng | Dòng dữ liệu | Cột | Phạm vi và vai trò |
| --- | ---: | ---: | --- |
| Orders | 99.441 | 8 | Chính. Một đơn, các mốc và trạng thái. |
| Order Items | 112.650 | 7 | Chính. Dòng hàng, khóa sản phẩm/người bán và phí vận chuyển dự kiến. |
| Products | 32.951 | 9 | Chính. Danh mục, khối lượng và kích thước. |
| Sellers | 3.095 | 4 | Chính. Định danh và thông tin vùng theo ZIP. |
| Customers | 99.441 | 5 | Chính. `customer_id`, định danh mua lặp và vùng giao. |
| Geolocation | 1.000.163 | 5 | Chính. Tra cứu tọa độ theo tiền tố ZIP, một tiền tố có thể có nhiều bản ghi. |
| Order Payments | 103.886 | 5 | Kiểm kê. Thông tin thanh toán nằm ngoài sáu bảng đăng ký, thời điểm sử dụng tại cutoff chưa được xét. |
| Order Reviews | 99.224 | 7 | Kiểm kê. Đánh giá khách hàng phát sinh về sau, ngoài phạm vi và không dùng làm đầu vào. |
| Product Category Name Translation | 71 | 2 | Kiểm kê. Bản dịch danh mục nằm ngoài sáu bảng đăng ký và không cần cho bảy biến dự kiến. |

Tên CSV, dung lượng, đơn vị quan sát, khóa dự kiến và liên kết đến câu hỏi nghiên cứu có trong [kiểm kê bảng](../results/data_profile/table_profile.csv). Schema, ý nghĩa và vai trò của cả 38 cột trong sáu bảng chính có trong [Data Dictionary](data_dictionary.md).

## Quan hệ và chất lượng ban đầu

Orders → Customers quan sát 1:1. Orders → Order Items là 1:N, 775 đơn không có dòng item. Order Items → Products và Order Items → Sellers là N:1, hai quan hệ khớp toàn bộ item. Các cạnh ZIP từ Customers hoặc Sellers vào Geolocation là N:N. LEFT JOIN thô từ Customers tăng lên **15.083.733 dòng**. Không dùng phép ghép thử này để tính tổng phí, số hàng, khối lượng hay thể tích. [Sơ đồ và đếm cardinality](data_relationships.md)

| Kiểm tra | Quan sát |
| --- | --- |
| Khóa chính | Không thiếu hoặc trùng ở `orders.order_id`, `customers.customer_id`, `products.product_id`, `sellers.seller_id` và `(order_id, order_item_id)`. |
| Trùng dòng | Geolocation có 261.831 dòng trùng thừa, khoảng 26,18%. Các bảng còn lại có 0 dòng trùng hoàn toàn theo bản tải này. |
| ZIP và tọa độ | 19.015 tiền tố geo, 17.972 có nhiều dòng và 17.781 có nhiều cặp lat/lon phân biệt. Có 8 tiền tố gắn nhiều mã bang. Không phát hiện tọa độ không parse, ngoài miền toán học hoặc cặp (0,0), nhưng có 31 tọa độ ngoài hộp sàng lọc Brazil. Hộp làm tròn rộng dựa trên cực trị IBGE và chỉ dùng để gắn cờ kiểm tra. |
| Thiếu hoặc bất thường | 2.965 đơn thiếu ngày giao thực tế, trong đó 8 mang trạng thái `delivered`. Có 2 dòng thiếu cho từng trường khối lượng và ba kích thước, 4 giá trị khối lượng bằng 0, 383 phí vận chuyển bằng 0. Khối lượng hoặc phí bằng 0 được giữ để điều tra. |
| Thứ tự thời gian | 1.382 đơn có ít nhất một cờ chronology theo các cặp đã kiểm tra. Cờ có thể trùng trên cùng đơn. Chưa kết luận nguyên nhân hay loại dòng. |
| Cấu trúc dòng hàng | 9.803 đơn có nhiều dòng item và 1.278 đơn có nhiều người bán khớp khóa. |

[Kiểm tra khóa](../results/data_profile/key_integrity.csv) · [Bảng chất lượng](../results/data_profile/data_quality_summary.csv) · [Cực trị địa lý IBGE, bảng 1.1.1.1](https://anuario.ibge.gov.br/images/aeb/2024/s1/2_pdf/s1t1101.pdf)

## Khả năng tạo nhãn và đặc trưng

**Khảo sát target tại TASK 02** `is_delayed` dùng ngày giao thực tế và ngày dự kiến. Có **96.476/99.441 đơn (97,018332%)** có cả hai mốc parse được. Trong **96.478 đơn có trạng thái delivered**, **96.470** có cả hai mốc parse được. Đây là hai phép đo độ phủ của TASK 02 trước khi áp điều kiện cohort. Có **2.963 trạng thái khác delivered**, gồm **625 canceled**. Tất cả ngày giao dự kiến mang giờ 00:00:00. Có **1.292** đơn có cả hai mốc parse được và ngày giao thực tế trùng ngày dự kiến. Quy tắc đã chốt được ghi ở mục dữ liệu sạch bên dưới. Cận trên quan sát của thời gian từ đặt đến giao trong các cặp có giá trị không âm khoảng 209,63 ngày. Mốc nhập sự kiện hay thời điểm nhãn được quan sát trong hệ thống không có bằng chứng trực tiếp. [Target Availability](../results/data_profile/target_availability.csv)

**Cutoff** `order_purchase_timestamp`. Giữ bảy ứng viên đã khảo sát để TASK 05 xác minh, chưa chốt Feature Set. `purchase_hour` và `is_weekend_order` là CONFIRMED từ cutoff, với quy ước múi giờ còn cần xác minh. Cấu trúc ZIP và tọa độ dùng được để khảo sát Haversine cho 98.173 đơn có đầu vào ở cả hai đầu cho mọi người bán, xét hợp lệ toán học trước sàng lọc địa lý. Khoảng cách và phí vận chuyển là UNKNOWN tại cutoff. Số dòng hàng, khối lượng và thể tích là ASSUMED vì snapshot chưa chứng minh thời điểm ghi nhận thuộc tính/dòng hàng. `order_approved_at`, trạng thái cuối, ngày bàn giao, ngày giao thực tế và review thuộc thông tin sau cutoff hoặc nguồn nhãn, không đưa vào feature. [Feature Availability](../results/data_profile/feature_availability.csv)

## Sai lệch, quyền riêng tư và bước xác minh

- Dữ liệu hồi cứu của một nền tảng và giai đoạn cụ thể. Đơn không có nhãn hoặc không có item có thể khác các đơn đủ điều kiện. Độ phủ và mẫu số theo nhóm sẽ được kiểm tra tiếp.
- Kaggle mô tả bộ dữ liệu đã ẩn danh. Các định danh, tiền tố ZIP, tọa độ và nội dung review vẫn có rủi ro khi nối với nguồn ngoài. Các tài liệu công khai chỉ dùng thống kê tổng hợp; ví dụ văn bản giới hạn ở mã bang hoặc trạng thái đơn. Dữ liệu nguồn và mẫu định danh không đưa lên GitHub.
- TASK 04 đã khóa nhãn ngày lịch, cohort, chronology, giữ thiếu, chuẩn hóa ZIP và hợp đồng tích hợp. TASK 05 trình Feature Set và cách tính khoảng cách với nhiều người bán. TASK 06 quy định thời điểm nhãn sẵn có theo tập/fold, điều kiện khóa Test và công bằng thực nghiệm.

Để tái lập, xem [hướng dẫn thư mục raw](../data/raw_data/README.md) và [báo cáo TASK 02](task_reports/task_02/TASK_02_REPORT.md). Số liệu trên được tính trực tiếp từ bản tải, với báo cáo aggregate tạo lại bằng Python 3.12.10 x64 và thư viện chuẩn.

## Dữ liệu sạch đã nghiệm thu TASK 04

Pipeline từ sáu bảng tạo cohort đã nghiệm thu gồm 96.470 đơn, trong đó 6.534 đơn trễ (6,77%) theo ngày lịch. Giữ các tổng hợp và khóa cần cho TASK 05. Cohort chỉ đại diện đơn đã giao có mốc hợp lệ. Phạm vi sử dụng không bao gồm suy luận về khả năng hủy hay giao thành công. Các mốc giao được giữ cho việc tạo nhãn và rà Label Availability. Bảng order, item và ZIP lưu local theo chính sách rà soát tại TASK 17. [Giao thức](data_cleaning_protocol.md) · [Manifest](../results/data_preparation/tables/clean_dataset_manifest.csv)

## Feature Dataset đã nghiệm thu TASK 05

Dataset APPROVED giữ đủ 96.470 đơn và nhãn của TASK 04. Set A gồm giờ đặt và cuối tuần để đối chứng. Set B dùng bảy đặc trưng làm phạm vi nghiên cứu chính có điều kiện. Năm biến vận chuyển và hàng hóa cần bằng chứng về dữ liệu tại cutoff trước khi đưa vào triển khai. [Feature Availability](feature_availability.md) · [Manifest Feature Dataset](../results/feature_engineering/tables/feature_dataset_manifest.csv)
