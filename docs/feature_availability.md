# Feature Availability — TASK 05

Prediction Cutoff là `order_purchase_timestamp`, được khóa theo DEC-021. Mức độ phủ cấu trúc trong các bảng Olist chỉ cho biết có thể tính biến trong snapshot. Xác minh khả dụng đòi biết giá trị mà hệ thống thực sự có thể đọc tại thời điểm đó.

Olist mô tả mỗi đơn có thể gồm nhiều mặt hàng và mỗi mặt hàng có thể do một người bán khác nhau giao. Nguồn nói người bán được thông báo sau khi mua. Mốc thông báo không cho biết phân công người bán đã hoàn tất vào lúc tạo đơn hay chưa. Dữ liệu nghiên cứu không cung cấp lịch sử phân công, đổi địa chỉ, báo phí, thay đổi giỏ hàng hoặc phiên bản thuộc tính danh mục tại cutoff. Mô tả trường thứ cấp dùng để đối chiếu ý nghĩa và grain, không dùng làm bằng chứng về thời điểm có thể đọc trường. [Nguồn Olist](https://www.kaggle.com/olistbr/brazilian-ecommerce/home/) · [Mô tả bảng Items, Products](https://yuying410.github.io/Brazilian-E-Commerce-data-analysis/olist.html)

| Đặc trưng | Trạng thái | Căn cứ và ràng buộc khi dùng |
| --- | --- | --- |
| `purchase_hour` | CONFIRMED | Suy ra trực tiếp từ mốc đặt đã biết. Dùng giờ ghi trong snapshot hoặc mốc do hệ thống cấp với cùng quy ước giờ. |
| `is_weekend_order` | CONFIRMED | Suy ra thứ Bảy/Chủ nhật từ ngày lịch của chính mốc đặt. |
| `seller_customer_distance_km` | UNKNOWN | Cần phân công cho đủ người bán, địa chỉ giao/điểm xuất hàng đúng phiên bản tại cutoff và bảng địa lý thực tế dùng được. ZIP median DEC-039 chỉ là proxy. Nếu thiếu một phía, giữ thiếu. |
| `freight_value` | UNKNOWN | Cần báo giá vận chuyển đã xác lập và khớp đủ dòng hàng tại cutoff. Phí ghi nhận trong CSV không xác nhận thời điểm báo phí hay chi phí thực tế của doanh nghiệp. |
| `item_count` | ASSUMED | Giả định các dòng mặt hàng trong snapshot phản ánh đúng danh sách khi đặt. Cần log hoặc payload bất biến tại thời điểm tạo đơn để kiểm chứng các chỉnh sửa. |
| `order_weight_g` | ASSUMED | Cần trọng lượng danh mục theo phiên bản có hiệu lực lúc tạo đơn và danh sách dòng hàng cùng thời điểm. |
| `order_volume_cm3` | ASSUMED | Cần đủ ba kích thước danh mục theo phiên bản có hiệu lực và danh sách dòng hàng khi đặt. |

[Feature Availability Audit](../results/feature_engineering/tables/feature_availability.csv) ghi nguồn bảng, cột, thời điểm phát sinh, thời điểm hệ thống có thể đọc, thay đổi sau cutoff, snapshot, bằng chứng, giả định, rủi ro và hành động khi thiếu cho cả bảy đặc trưng.

**Phạm vi theo DEC-044.** A — Confirmed làm đối chứng với hai biến thời gian. B — Extended là phạm vi nghiên cứu chính có điều kiện với bảy biến. Ba biến ASSUMED và hai biến UNKNOWN giữ nguyên trạng thái. Trước khi diễn giải B là dự báo lúc đặt hoặc dùng trong Streamlit, phải chứng minh đầu vào thực sự có và phản ánh đúng cutoff. Khi chưa có bằng chứng, kết quả B chỉ mô tả hiệu suất trên snapshot có điều kiện. Cấm biến UNAVAILABLE và metadata hậu cutoff trong cả hai phạm vi. Giao thức so sánh cụ thể chờ TASK 06.

W21 đã RESOLVED về chính sách sử dụng. Rủi ro khả dụng của năm biến chưa xác nhận vẫn mở trong [Risk Register](risk_register.md). [Feature Specification](feature_specification.md) · [Data Leakage Audit](../results/feature_engineering/tables/leakage_audit.csv)

