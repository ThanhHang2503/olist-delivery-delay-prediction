# Olist Analytics

[**Mở ứng dụng**](https://thanhhang2503-olist-delivery-delay-predict-streamlit-ui-rwodix.streamlit.app/) · [Tài liệu dự án](https://github.com/ThanhHang2503/olist-delivery-delay-prediction#readme) · [Mã QR](https://github.com/ThanhHang2503/olist-delivery-delay-prediction/blob/main/assets/olist-analytics-qr.png)

Nhánh `streamlit-cloud` chứa bộ tệp chạy Olist Analytics trên Streamlit Community Cloud. Ứng dụng hỗ trợ dự báo từng đơn, xử lý CSV tiếng Việt và tiếng Anh, giải thích từng kết quả và phân tích các nhóm đơn hàng.

## Chạy ứng dụng

Từ thư mục gốc của nhánh này, dùng môi trường Python 3.12 đã kích hoạt.

```bash
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run streamlit_ui.py
```

Mở [localhost:8501](http://localhost:8501), chọn **Dự báo** rồi nhấn **Điền dữ liệu mẫu**. Khi chạy trên Python 3.14, trình cài đặt tự chọn NumPy 2.3.5 theo [requirements.txt](requirements.txt).

## Cách đọc kết quả

Ứng dụng xác minh SHA-256 của mô hình `LR-B-before`, bộ tiền xử lý và ngưỡng trước khi nạp. Đơn hàng được gắn cờ khi điểm đạt `0.07923154557075505`. Điểm chưa được hiệu chỉnh thành xác suất giao trễ thực tế.

Mô phỏng Việt Nam dùng mô hình huấn luyện trên dữ liệu Brazil. Phí nhập bằng VND được quy đổi sang BRL. Mô hình sử dụng khoảng cách địa lý. Các tuyến OSRM tính sẵn và biểu phí hãng vận chuyển phục vụ tra cứu. Nút tạo dữ liệu ngẫu nhiên ở chế độ Brazil dùng [512 đơn giả lập](examples/brazil_synthetic.csv).

## Nguồn và điều kiện sử dụng

- **Olist** cung cấp [Brazilian E-Commerce Public Dataset by Olist, phiên bản 2](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Dự án tạo đặc trưng, tính thống kê theo nhóm và đánh giá mô hình. Các bảng dẫn xuất từ Olist được chia sẻ cho mục đích phi thương mại theo [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Khi chia sẻ lại, ghi công nguồn, nêu thay đổi và áp dụng cùng giấy phép cho bản phái sinh.
- **© OpenStreetMap contributors**, bản trích xuất Việt Nam ngày 01/12/2026 do [Geofabrik](https://download.geofabrik.de/asia/vietnam.html) cung cấp. [34 điểm đại diện](data/processed/vietnam/vietnam_provinces.csv) và [1.122 tuyến có hướng](data/processed/vietnam/vietnam_route_matrix.csv) là dữ liệu dẫn xuất phát hành theo [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Các tệp CSV liên kết ở trên là bản máy đọc được. Dự án ghép mã tỉnh với địa điểm đại diện, tính Haversine và dùng OSRM 6.0.0 với cấu hình ô tô để tính sẵn khoảng cách và thời gian lái xe. [Thông tin ghi công OSM](https://www.openstreetmap.org/copyright)
- **GHN và GHTK** công bố số liệu về mức phí, khối lượng và thời gian. Dự án tổng hợp theo cấu trúc tra cứu riêng và diễn giải điều kiện áp dụng tại thời điểm tra cứu 11/12/2026. Giá thực tế có thể thay đổi. [GHN](https://ghn.vn/pages/dich-vu-giao-hang) · [GHTK Express, hiệu lực từ 01/12/2025](https://ghtk.vn/dich-vu-giao-hang/giao-hang-tan-noi-express/bang-gia-dich-vu-express-ap-dung-tu-01-12-2025/)
- **Tỷ giá** được tính chéo qua USD theo mốc đã khóa trong [FX-01](data/processed/vietnam/exchange_rate.json). Nguồn gồm [VietinBank](https://www.vietinbank.vn/ty-gia-khcn), [Banco Central do Brasil](https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/aplicacao) và chuỗi bình quân năm của [World Bank, World Development Indicators](https://data.worldbank.org/indicator/PA.NUS.FCRF).
