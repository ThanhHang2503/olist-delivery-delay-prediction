# Quan hệ bảng dữ liệu Olist — TASK 02

Sơ đồ mô tả sáu bảng dự kiến sử dụng. Bốn khóa đơn và khóa ghép mặt hàng đã kiểm tra ở bản Kaggle 2. Hai cạnh Geolocation biểu thị tra cứu nhiều–nhiều theo tiền tố ZIP trong dữ liệu thô. [Kết quả khóa](../results/data_profile/key_integrity.csv) · [Phép ghép thử](../results/data_profile/join_cardinality.csv)

```mermaid
erDiagram
    ORDERS ||--|| CUSTOMERS : "customer_id"
    ORDERS ||--o{ ORDER_ITEMS : "order_id"
    PRODUCTS ||--o{ ORDER_ITEMS : "product_id"
    SELLERS ||--o{ ORDER_ITEMS : "seller_id"
    CUSTOMERS }o--o{ GEOLOCATION : "customer_zip_code_prefix"
    SELLERS }o--o{ GEOLOCATION : "seller_zip_code_prefix"

    ORDERS {
        string order_id PK
        string customer_id FK
    }
    ORDER_ITEMS {
        string order_id PK, FK
        int order_item_id PK
        string product_id FK
        string seller_id FK
    }
    CUSTOMERS {
        string customer_id PK
        string customer_unique_id
        string customer_zip_code_prefix
    }
    PRODUCTS {
        string product_id PK
    }
    SELLERS {
        string seller_id PK
        string seller_zip_code_prefix
    }
    GEOLOCATION {
        string geolocation_zip_code_prefix
        float geolocation_lat
        float geolocation_lng
    }
```

## Phép ghép thử trên khóa nguyên gốc

Phép thử tính số cặp ghép chính xác theo tần suất từng khóa. Với một khóa, INNER tạo số dòng bằng tích tần suất hai bên. LEFT giữ cả dòng trái chưa khớp. Tập đơn phân biệt được tính qua Orders hoặc Order Items cho các cặp không có `order_id` trực tiếp. Thiếu khóa không ghép với thiếu khóa. Kết quả dưới đây là kiểm tra cardinality, chưa tạo bảng tích hợp chính thức.

| Chiều ghép | Cardinality | Dòng trái | Dòng INNER | Dòng LEFT | Tỷ lệ khớp bên trái | Đơn mất nếu INNER |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Orders → Customers | 1:1 | 99.441 | 99.441 | 99.441 | 100% | 0 |
| Orders → Order Items | 1:N | 99.441 | 112.650 | 113.425 | 99,220643% | 775 |
| Order Items → Products | N:1 | 112.650 | 112.650 | 112.650 | 100% | 0 |
| Order Items → Sellers | N:1 | 112.650 | 112.650 | 112.650 | 100% | 0 |
| Customers → Geolocation | N:N | 99.441 | 15.083.455 | 15.083.733 | 99,720437% | 278 |
| Sellers → Geolocation | N:N | 3.095 | 435.087 | 435.094 | 99,773829% | 216 |

- `customer_id` là khóa duy nhất của Customers và khớp Orders ở cấp đơn trong bản này. `customer_unique_id` là định danh người mua lặp, có 96.096 giá trị khác nhau trên 99.441 dòng.
- `order_item_id` có 21 giá trị khác nhau trên 112.650 dòng, còn `(order_id, order_item_id)` không thiếu và không trùng. Đơn không có item cần giữ trong kiểm kê và ghi riêng về khả năng có đặc trưng.
- Geolocation có 19.015 tiền tố ZIP, trong đó 17.972 tiền tố có nhiều dòng. Có 278 dòng Customers (157 tiền tố phân biệt) và 7 dòng Sellers (7 tiền tố phân biệt) không khớp. INNER ở Sellers loại 216 đơn khỏi kết quả ghép thử.
- LEFT từ Customers sang Geolocation làm số dòng tăng khoảng **151,69 lần**. Nếu cộng số item, phí, cân nặng hoặc thể tích sau ghép nhiều–nhiều, một dòng hàng có thể được cộng nhiều lần. W11 giữ ở trạng thái DEFERRED: khảo sát tọa độ đại diện và cách tổng hợp đơn nhiều người bán tại TASK 02–05 trước khi đề xuất ghép chính thức.

## Haversine

Cấu trúc có đủ kinh độ/vĩ độ cho cả hai đầu ở 98.173 đơn có item và có cặp tọa độ hợp lệ về toán học cho mọi người bán. Đây là độ phủ kỹ thuật, có thể gồm tọa độ đáng ngờ trước sàng lọc. Công thức dự kiến đổi độ sang radian, tính `a = sin²(Δlat/2) + cos(lat1) cos(lat2) sin²(Δlon/2)` rồi `d = 2 R asin(sqrt(a))`. TASK 05 xem xét bán kính quy ước, cách chọn tọa độ và tổng hợp khoảng cách. Haversine ước tính khoảng cách đường chim bay, không phản ánh tuyến vận chuyển hoặc thời gian giao. [Feature Availability](../results/data_profile/feature_availability.csv)

## Phép ghép đã nghiệm thu tại TASK 04

Customers và Sellers ghép nhiều-một với ZIP đã chuẩn hóa. So bang sau tra cứu để xác định tọa độ sử dụng được. Items ghép nhiều-một với Products và Sellers, sau đó tổng hợp theo `order_id` trước khi ghép một-một vào Orders. Orders ghép một-một với Customers. Các phép ghép trái bảo toàn grain, còn funnel sàng lọc độc lập theo chất lượng nhãn. Bảng hỗ trợ giữ nguyên từng người bán theo dòng hàng. [Join Audit](../results/data_preparation/tables/join_audit.csv) · [Giao thức](data_cleaning_protocol.md)
