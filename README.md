# Olist Analytics

<a href="https://thanhhang2503-olist-delivery-delay-predict-streamlit-ui-rwodix.streamlit.app/"><img align="right" width="188" src="assets/olist-analytics-qr.png" alt="Quét mã QR để mở Olist Analytics trên điện thoại"></a>

Dự báo nguy cơ giao hàng trễ ngay khi tiếp nhận đơn. Olist Analytics cho phép xem yếu tố nào làm tăng hoặc giảm điểm rủi ro của một đơn hàng, xử lý hàng loạt bằng CSV và so sánh hiệu suất các mô hình theo thời gian.

**[Mở ứng dụng trên Streamlit](https://thanhhang2503-olist-delivery-delay-predict-streamlit-ui-rwodix.streamlit.app/)** · [Mã QR](assets/olist-analytics-qr.png) · [Mã nguồn bản chạy](https://github.com/ThanhHang2503/olist-delivery-delay-prediction/tree/streamlit-cloud)

<br clear="right">

[![Dự báo cho đơn Hà Nội – TP.HCM và biểu đồ đóng góp của từng đặc trưng](assets/olist-analytics-preview.png)](https://thanhhang2503-olist-delivery-delay-predict-streamlit-ui-rwodix.streamlit.app/)

## Dùng thử

1. Mở **Dự báo**, chọn **Việt Nam** hoặc **Brazil** rồi nhấn **Điền dữ liệu mẫu**.
2. Nhấn **Dự báo đơn hàng** để xem điểm, nhãn cảnh báo và đóng góp của từng đặc trưng. Thử đổi phí vận chuyển hoặc khoảng cách rồi dự báo lại để so sánh.
3. Với nhiều đơn, chọn **Nhiều đơn hàng**, tải mẫu CSV của thị trường tương ứng, nhập dữ liệu rồi chọn **Dự báo CSV**. Chọn một dòng để xem giải thích hoặc **Xuất CSV** để lưu kết quả.

Trang **Tổng quan** so sánh các mô hình theo tập đặc trưng và chỉ số đánh giá. Trang **Phân tích** cho phép kết hợp hai yếu tố, chẳng hạn khoảng cách và phí vận chuyển, rồi chọn một nhóm trên biểu đồ để xem nhận xét.

| Thị trường | Dữ liệu đầu vào và cách diễn giải |
| --- | --- |
| Brazil | Phí tính bằng BRL, khoảng cách tính bằng km. Có thể thử ngay với 20 đơn trong [CSV tiếng Việt](examples/du_bao_mau_vi.csv) hoặc [CSV tiếng Anh](examples/prediction_sample_en.csv). |
| Việt Nam | Nhập phí bằng VND và chọn tỉnh gửi, tỉnh nhận. Ứng dụng quy đổi phí sang BRL và tính khoảng cách Haversine giữa hai điểm đại diện. Với đơn nội tỉnh, nhập trực tiếp số km. |

Mô phỏng Việt Nam dùng mô hình huấn luyện trên dữ liệu Brazil. Độ chính xác tại Việt Nam chưa được kiểm chứng bằng đơn giao thực tế. Khoảng cách đường bộ, thời gian lái xe từ OSRM và biểu phí GHN/GHTK giúp đối chiếu thông tin vận chuyển. Mô hình dùng khoảng cách địa lý và phí do người dùng nhập.

## Chạy trên máy cá nhân

Dùng Python 3.12 và Git. Nhánh `streamlit-cloud` chứa sẵn mô hình, bộ tiền xử lý, ngưỡng phân loại, bảng tổng hợp và 1.122 tuyến đường đã tính trước. Có thể chạy ứng dụng độc lập sau khi cài thư viện.

```bash
git clone --single-branch --branch streamlit-cloud https://github.com/ThanhHang2503/olist-delivery-delay-prediction.git olist-analytics
cd olist-analytics
python -m venv .venv
```

Kích hoạt môi trường bằng `.\.venv\Scripts\Activate.ps1` trên PowerShell hoặc `source .venv/bin/activate` trên macOS và Linux.

```bash
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run streamlit_ui.py
```

Mở [localhost:8501](http://localhost:8501). Nút **Tạo dữ liệu ngẫu nhiên** của bản web lấy mẫu từ 512 đơn giả lập.

## Mô hình và kết quả

Trong 96.470 đơn hàng Olist, 6.534 đơn (6,77%) có ngày giao thực tế muộn hơn ngày dự kiến. Dữ liệu được chia theo thời gian để đánh giá khả năng dự báo cho các đơn phát sinh sau giai đoạn huấn luyện.

Mô hình Logistic Regression `LR-B-before` dùng bảy đặc trưng gồm giờ đặt, cờ cuối tuần, khoảng cách, phí vận chuyển, số dòng mặt hàng, tổng trọng lượng và tổng thể tích. Ứng dụng gắn cờ khi điểm đạt ngưỡng `0.07923154557075505`. Điểm này chưa được hiệu chỉnh thành xác suất giao trễ thực tế.

| Mô hình | Average Precision trên tập xác thực | Average Precision trên tập kiểm thử |
| --- | ---: | ---: |
| Mốc đối chiếu | 0,04282 | 0,04284 |
| Logistic Regression · 2 đặc trưng | 0,04621 | 0,04930 |
| Logistic Regression · 7 đặc trưng | **0,07535** | 0,03876 |

Mô hình 7 đặc trưng được chọn theo kết quả xác thực. Trên 14.471 đơn ở giai đoạn kiểm thử, Average Precision giảm xuống dưới cả hai mốc so sánh. Với ngưỡng đã chọn, mô hình phát hiện 96 trong 620 đơn giao trễ. Kết quả cho thấy cần đánh giá lại trên dữ liệu gần thời điểm sử dụng trước khi áp dụng vào vận hành.

[Bảng kết quả đầy đủ](results/final_test/tables/validation_test_comparison.csv) · [Phân tích sai số](results/error_analysis/tables/official_error_counts.csv) · [Cấu hình mô hình](model_selection_manifest.json)

## Cấu trúc mã nguồn

Nhánh `main` lưu quy trình phân tích, huấn luyện và đánh giá. Nhánh [`streamlit-cloud`](https://github.com/ThanhHang2503/olist-delivery-delay-prediction/tree/streamlit-cloud) đóng gói ứng dụng đang chạy công khai.

| Đường dẫn | Nội dung |
| --- | --- |
| [src/](src/) | Xử lý dữ liệu, xây dựng đặc trưng, huấn luyện và suy luận |
| [configs/](configs/) | Cấu hình thực nghiệm |
| [models/](models/) | Thông số mô hình, ngưỡng và thông tin kiểm chứng |
| [results/](results/) | Bảng kết quả, biểu đồ và phân tích sai số |
| [tests/](tests/) | Kiểm thử dữ liệu, mô hình và giao diện |
| [docs/](docs/) | [Mô tả dữ liệu](docs/data_card.md), [đặc trưng](docs/feature_specification.md) và [phương pháp đánh giá](docs/experimental_protocol.md) |

## Nguồn dữ liệu

- **Olist** cung cấp [Brazilian E-Commerce Public Dataset, phiên bản 2](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Các bảng thống kê và đặc trưng dẫn xuất được chia sẻ theo [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- **© OpenStreetMap contributors** cung cấp dữ liệu bản đồ qua [Geofabrik](https://download.geofabrik.de/asia/vietnam.html). Dự án tính trước ma trận tuyến bằng OSRM và phát hành các bảng địa lý theo [ODbL 1.0](https://www.openstreetmap.org/copyright).
- **GHN, GHTK, VietinBank, Banco Central do Brasil và World Bank** là nguồn tham chiếu cho biểu phí, thời gian giao hàng và tỷ giá. [Nguồn, ngày chốt và điều kiện sử dụng](https://github.com/ThanhHang2503/olist-delivery-delay-prediction/tree/streamlit-cloud#nguồn-và-điều-kiện-sử-dụng)
