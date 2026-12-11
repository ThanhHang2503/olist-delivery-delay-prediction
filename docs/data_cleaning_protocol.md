# Giao thức làm sạch và tích hợp dữ liệu — TASK 04

Trạng thái **đã nghiệm thu theo DEC-035–DEC-040**. TASK 04 đã đóng `CLOSED_LOCAL`. Olist Kaggle Version 2 vẫn được cố định theo DEC-033. Pipeline kiểm tra SHA-256 của Data Manifest và của cả chín CSV trước khi đọc sáu bảng nghiên cứu. Ba bảng ngoài phạm vi chỉ được kiểm tra hash. Pipeline xác minh lại hash trước khi xuất bản các tệp cục bộ. [Nguồn Olist](https://www.kaggle.com/olistbr/brazilian-ecommerce/home/) · [Data Manifest](../results/data_profile/dataset_manifest.csv)

## Cohort và hai cách so sánh nhãn

Bắt đầu từ khóa `order_id` duy nhất và có mốc đặt hàng parse được. Sau đó giữ đơn `delivered`, có đủ mốc giao thực tế và dự kiến parse được, và không mắc lỗi chronology làm mất ý nghĩa nhãn. Thứ tự sàng lọc trong funnel bảo đảm mỗi đơn ngoài cohort chỉ được tính một lần vào cột bị loại. Kiểm tra từng loại thiếu hoặc chronology vẫn có thể đếm trùng cùng một đơn. [Funnel](../results/data_preparation/tables/cohort_funnel.csv) · [Chronology Audit](../results/data_preparation/tables/chronology_audit.csv)

- Bản đăng ký mô tả lớp dương là ngày giao thực tế muộn hơn ngày dự kiến. Olist công bố mốc dự kiến dùng trong vận hành. Dữ liệu mô tả ORDERS do Select Star trình bày cũng xác định đây là ngày được thông báo khi mua. Các tài liệu đã kiểm tra chưa xác định giờ hết hạn trong ngày. DEC-035 chốt phương án B theo ngày lịch như một giả định nghiên cứu, phù hợp cách diễn đạt đăng ký và độ phân giải mốc dự kiến quan sát được. [Data Card Olist](https://www.kaggle.com/olistbr/brazilian-ecommerce/home/) · [Mô tả trường ORDERS](https://d1.awsstatic.com/events/Summits/reinvent2022/PRT069_Automated-data-discovery-Break-free-from-hours-of-manual-data-hunting-sponsored-by-Select-Star.pdf#page=10)
- **B** gán `1` khi ngày giao thực tế lớn hơn ngày dự kiến, và `0` cho giao cùng ngày hoặc sớm hơn. **A** gán `1` nếu timestamp giao thực tế lớn hơn timestamp dự kiến. Cả hai so trên cùng cohort. Dùng ngày/giờ theo snapshot, giữ định dạng gốc sau parse, không suy đoán hay chuyển timezone.
- Giao thực tế trước giờ đặt, hoặc ngày dự kiến trước ngày đặt, là lỗi làm mất ý nghĩa nhãn. Hạn dự kiến lúc nửa đêm của cùng ngày đặt vẫn hợp lệ. Cờ duyệt/bàn giao sau hoặc trước các mốc một cách bất thường và thiếu mốc trung gian được giữ để kiểm tra. So với kịch bản bỏ toàn bộ đơn mang cờ để đo độ nhạy. Không sửa timestamp bằng suy đoán.
- Tệp giám sát chỉ chứa nhãn nhị phân hợp lệ. Đơn ngoài cohort được đối soát trong các bảng tổng hợp; các đơn thiếu kết quả giao, chưa giao hoặc hủy không được gán lớp 0. Số liệu mô tả cho lựa chọn cohort áp dụng cho toàn kỳ. TASK 06 vẫn chịu trách nhiệm quy tắc Label Availability theo từng thời điểm. [So sánh target](../results/data_preparation/tables/target_summary.csv)

## Khóa, dữ liệu thiếu và giá trị số

- Kiểm tra trùng hoàn toàn và trùng khóa khác nội dung trên sáu bảng. Có thể rút gọn bản sao chính xác trong bộ nhớ. Pipeline dừng nếu khóa chính thiếu, nếu một khóa chính có nhiều nội dung hoặc nếu dòng mặt hàng tham chiếu đơn không tồn tại. Khóa dòng hàng là cặp `order_id`, `order_item_id`. Một người mua lặp lại có thể có nhiều `customer_id` và nhiều đơn.
- Giữ các thiếu hụt ở đặc trưng và thuộc tính sản phẩm. Đơn thiếu dòng hàng để trống số lượng, phí, khối lượng và thể tích. Mỗi tổng số chỉ có giá trị khi mọi dòng hàng của đại lượng đó đều có giá trị hợp lệ. Số dòng hàng đếm khóa dòng duy nhất, không suy ra số kiện. Giữ phí bằng 0. Đổi số âm, số không hữu hạn hoặc không phải số thành thiếu. Khối lượng và ba kích thước vật lý phải dương để tham gia tính tổng. Điểm hiếm theo IQR chỉ được đếm để kiểm tra; giữ lại các giá trị dương hợp lệ. [Trùng lặp](../results/data_preparation/tables/duplicate_audit.csv) · [Missing](../results/data_preparation/tables/missing_value_audit.csv) · [Outlier](../results/data_preparation/tables/outlier_audit.csv)

## ZIP và đường dẫn dữ liệu tới TASK 05

Chuẩn hóa ZIP thành chuỗi năm chữ số, bảo toàn số 0 đầu. Kiểm tra miền tọa độ toán học và hộp Brazil đã dùng ở TASK 02–03. Bỏ bản ghi trùng hoàn toàn rồi dùng các cặp lat/lon phân biệt để tần suất lặp không làm đổi đại diện. So sánh mean và median theo thành phần trên cùng tập cặp đủ điều kiện. Bảng ZIP đã nghiệm thu dùng median, để trống ZIP có các bang xung đột và yêu cầu bang của khách hoặc người bán khớp bang của tham chiếu. Hộp chữ nhật chỉ là bộ lọc rộng. Median có thể không trùng điểm quan sát và việc loại ZIP mơ hồ làm giảm độ phủ. [Geolocation Audit](../results/data_preparation/tables/geolocation_audit.csv)

Các tọa độ được dùng như bảng tham chiếu tĩnh từ snapshot toàn kỳ. Nguồn không có lịch sử phiên bản để chứng minh khả dụng tại cutoff. Giữ mỗi người bán gắn với từng dòng hàng, mỗi ZIP có tối đa một bản ghi đại diện. Ghép trái Customers và Sellers với ZIP, Orders với Customers, Items với Products và Sellers, rồi tổng hợp Items và ghép trái vào Orders. Kiểm tra cardinality theo hợp đồng, bảo toàn số dòng và khóa theo grain qua mọi phép ghép. Tập dữ liệu đã nghiệm thu giữ đầu vào khoảng cách và cờ đủ hai phía. Cách tính khoảng cách và tổng hợp nhiều người bán vẫn cần xác minh tại TASK 05. [Join Audit](../results/data_preparation/tables/join_audit.csv) · [Độ phủ](../results/data_preparation/tables/feature_coverage.csv)

## Vai trò trường và chống rò rỉ

Prediction Cutoff là `order_purchase_timestamp`. Giữ mốc tạo đơn và hai nguồn nhãn để truy vết. Mốc giao thực tế chỉ là một proxy cho lúc kết quả có thể quan sát, không xác nhận thời điểm ghi nhận nhãn. Duyệt đơn, bàn giao, trạng thái cuối, cờ thứ tự mốc và nhãn phải ở ngoài ma trận X. Pipeline yêu cầu schema biết trước và ghi `allowed_direct_model_input = NO` cho mọi cột xuất. Giờ đặt và cuối tuần vẫn CONFIRMED theo nguồn. Khoảng cách và phí vẫn UNKNOWN. Số dòng, cân nặng và thể tích vẫn ASSUMED. Bảy ứng viên cần Feature Dictionary tại TASK 05. [Column Roles](../results/data_preparation/tables/column_roles.csv)

Dữ liệu toàn kỳ từng được quan sát trong EDA và dùng để mô tả chênh lệch trước/sau làm sạch. Các quyết định mô hình cần chứng cứ trên dữ liệu phát triển theo TASK 06. Tham số tiền xử lý học từ phân bố phải được fit trên Train tương ứng. TASK 04 chưa chia tập, fit biến đổi hoặc chốt ma trận đầu vào.

## Tệp và kiểm chứng

| Tầng | Sản phẩm | Mục đích |
| --- | --- | --- |
| Raw Data | `data/raw_data/` | CSV nguyên gốc, DEC-033 |
| Exploratory Data | `results/eda/` | Thống kê và biểu đồ tổng hợp đã nghiệm thu |
| Cleaned Data | `data/processed/clean_orders.csv` | Cấp đơn, cohort có nhãn đã nghiệm thu |
| Hỗ trợ | `data/interim/order_item_support.csv`, `data/interim/zip_reference.csv` | Dòng hàng–người bán và tọa độ theo ZIP |
| Feature Dataset, Model Input | TASK 05 trở đi | Dữ liệu/ma trận riêng sau kiểm tra cutoff và duyệt đặc trưng |

Chạy tại thư mục gốc với Python 3.12.10 x64 và `.venv` đã cài từ `requirements.txt`.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -X utf8 -m src.data_processing.run_data_preparation --output-root .\.task04-check-repro
```

[Cấu hình tái lập gốc](../configs/data_preparation.json) và mã giữ nguyên để truy vết. Pipeline xuất trạng thái lần chạy `PROPOSED`. Manifest đã nghiệm thu ghi `APPROVED` ở ba trường `status`. Chạy lại vào thư mục riêng, đối chiếu SHA-256 của 15 tệp dữ liệu và audit, rồi so mọi trường của manifest ngoại trừ đổi trạng thái đã ghi nhận. [Manifest dữ liệu sạch](../results/data_preparation/tables/clean_dataset_manifest.csv) ghi phiên bản, hash cấu hình, nguồn, kích thước và SHA-256 của cả ba CSV cục bộ. Đối chiếu hash trước khi sử dụng. Khu vực kết quả công khai gồm các kiểm tra tổng hợp và metadata không có `order_id` hay điểm tọa độ chi tiết. Các tệp cấp đơn, item và ZIP bị Git bỏ qua đến khi rà quyền riêng tư, giấy phép và chính sách lưu trữ ở TASK 17.

