# Bảng hỗ trợ cục bộ của TASK 04

- `order_item_support.csv` giữ quan hệ đơn–dòng hàng–sản phẩm–người bán của cohort đã nghiệm thu, cùng dữ liệu nguồn đã chuẩn hóa để phục vụ TASK 05.
- `zip_reference.csv` lưu tọa độ đại diện đã nghiệm thu ở cấp ZIP. Khi tra cứu, kiểm tra bang của khách hoặc người bán và chỉ dùng các hàng có cờ geo hợp lệ. Tọa độ chỉ là điểm đại diện của mã bưu chính.

Cả hai CSV được Git bỏ qua. Tái tạo và xác minh theo [giao thức](../../docs/data_cleaning_protocol.md) và [manifest](../../results/data_preparation/tables/clean_dataset_manifest.csv).

