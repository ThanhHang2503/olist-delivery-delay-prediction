# Dữ liệu cấp đơn đã xử lý

`clean_orders.csv` là bộ dữ liệu cục bộ đã nghiệm thu của TASK 04, gồm 96.470 đơn và 18 cột. Có 6.534 đơn trễ (6,77%) theo ngày lịch. Dùng [pipeline và giao thức TASK 04](../../docs/data_cleaning_protocol.md) để tái tạo trong thư mục kiểm chứng riêng, rồi đối chiếu [manifest](../../results/data_preparation/tables/clean_dataset_manifest.csv) và [vai trò các cột](../../results/data_preparation/tables/column_roles.csv) trước khi sử dụng.

Tệp chứa nguồn nhãn và siêu dữ liệu hậu cutoff. Chỉ sử dụng ma trận đặc trưng được duyệt ở TASK 05 để làm đầu vào mô hình. Tệp CSV cấp đơn được Git bỏ qua đến khi dự án kiểm tra giấy phép, quyền riêng tư và chính sách lưu trữ tại TASK 17.

`feature_dataset.csv` là đầu ra cục bộ ở trạng thái APPROVED của TASK 05. Tệp giữ 96.470 đơn, 11 cột, bảy đặc trưng và bốn trường ngoài X. Set A có hai biến làm đối chứng. Set B có bảy biến làm phạm vi nghiên cứu chính có điều kiện. Danh sách đầu vào được ghi riêng. [Feature Specification](../../docs/feature_specification.md) · [Manifest](../../results/feature_engineering/tables/feature_dataset_manifest.csv)

