# TASK 19.4 — Lớp chuyển đổi đầu vào và suy luận Việt Nam

**CLOSED_LOCAL · 11/12/2026.** TASK 19.3 đã `CLOSED_LOCAL` sau khi đối chiếu SHA-256 của bốn tệp bàn giao với hồ sơ đã nghiệm thu. Dùng lại ma trận, bảng điểm đại diện và tỷ giá đã khóa. TASK 18 giữ `PROVISIONALLY_COMPLETED`. Phạm vi TASK 19.1 được đối chiếu từ DEC-072, MASTER_CONTEXT và TASK_ROADMAP vì workspace và các đính kèm hiện có chưa có báo cáo riêng của TASK 19.1. [Báo cáo TASK 19.2](TASK_19_2_REPORT.md) · [Báo cáo TASK 19.3](TASK_19_3_REPORT.md)

## Nghiệm thu chức năng

| Mã | Kết quả | Bằng chứng |
| --- | --- | --- |
| VN-CORE-01 | PASS | Đọc sáu tệp local đã nghiệm thu, đối chiếu SHA-256, kích thước và schema. Kiểm tra 34 tỉnh/thành, 1.122 cặp tuyến có hướng, lịch sử FX, 42 dòng tham chiếu hãng và thống kê miền 7 biến. Cache theo đường dẫn workspace đã chuẩn hóa. Kiểm thử từ chối bản CSV sai hash. |
| VN-CORE-02 | PASS | Chọn tỉnh dùng Haversine đã lưu. Cùng tỉnh bắt buộc nhập km. Chế độ nhập tay không yêu cầu tỉnh và không tra tuyến, kể cả còn mã tỉnh từ lựa chọn trước đó. |
| VN-CORE-03 | PASS | Quy đổi VND sang đơn vị pipeline bằng Decimal 40 chữ số có nghĩa trước khi chuyển sang kiểu số của pipeline. FX-01 cố định theo DEC-073. Có thể truyền tỷ giá riêng theo lượt gọi để chuẩn bị EXP12. Không có cập nhật tỷ giá trực tuyến hoặc điều chỉnh lạm phát. |
| VN-CORE-04 | PASS | Giữ đúng tên cột, thứ tự, đơn vị và kiểu của bảy đặc trưng. Ngày và giờ bắt buộc. Tối đa hai giá trị thiếu trong năm biến còn lại. Giá trị sai bị từ chối. Giá trị thiếu hợp lệ đi vào bộ điền trung vị đã fit. |
| VN-CORE-05 | PASS | Kiểm tra từng đặc trưng và mức cảnh báo chung theo ngưỡng từ 64.429 đơn Effective Train. Phân biệt trong P01–P99, ngoài P01–P99 còn trong Min–Max, ngoài Min–Max, thiếu và không hợp lệ. Giữ giá trị hợp lệ kể cả ngoài Min–Max. |
| VN-CORE-06 | PASS | Tái sử dụng `load_predictor()` và `Predictor.predict_one()`. Điểm và cờ phân loại khớp trực tiếp với pipeline LR-B-before và ngưỡng `0.07923154557075505`. |
| VN-CORE-07 | PASS | Dùng giải thích log-odds hiện tại. Intercept cộng các đóng góp tái tạo điểm trong sai số tuyệt đối `1e-14`. Nhãn và chiều đóng góp bằng tiếng Việt. Giá trị phí trình bày là VND. Cờ `imputed` phân biệt giá trị trung vị với đầu vào được cung cấp. |
| VN-CORE-08 | PASS | Tra cứu offline tuyến có hướng và trả Haversine, đường bộ, thời gian lái ước tính, hệ số vòng đường cùng nguồn gốc. Khi thiếu tham chiếu, trả trạng thái tương ứng. Điểm suy luận dùng Haversine và không phụ thuộc các chỉ số đường bộ. |
| VN-CORE-09 | PASS | Tra biểu phí GHN và GHTK theo nhóm tuyến, dịch vụ, địa bàn và trọng lượng đã xác nhận. Giữ các khoản cộng, VAT, điều kiện và mốc thời gian theo nguồn. Trả thành phần biểu phí, không suy ra báo giá hoặc tự phân nhóm theo mã tỉnh. |
| VN-CORE-10 | PASS | 16 kiểm thử Việt Nam và 34 kiểm thử hồi quy Brazil đều đạt. Pha suy luận từ lúc nạp tệp chạy được khi chặn kết nối socket và tạo tiến trình. Tài khoản kiểm thử cũng bị từ chối truy cập named pipe Docker Desktop. |

## Kiến trúc và cách gọi

- [`vietnam_reference.py`](../../../src/streamlit_core/vietnam_reference.py) xác minh và nạp dữ liệu local, cung cấp tra cứu tuyến và hãng vận chuyển. Bản dữ liệu đã nạp chỉ đọc và được giữ trong phiên. Khởi động lại phiên khi thay đổi bộ dữ liệu được duyệt.
- [`vietnam_input.py`](../../../src/streamlit_core/vietnam_input.py) chuyển ngày, giờ, khoảng cách và phí VND thành đúng bảy biến, trả nhận định miền trước khi dự báo và chuẩn bị đầu ra giải thích bằng tiếng Việt.
- [`inputs.py`](../../../src/streamlit_core/inputs.py) công khai hàm kiểm tra một giá trị mà luồng Brazil vốn đã dùng. Giữ cùng quy tắc kiểm tra. [`model.py`](../../../src/streamlit_core/model.py) tiếp tục là điểm nạp và chạy mô hình chung.

Đơn đi qua kiểm tra ngày giờ, lấy khoảng cách Haversine hoặc km nhập tay, quy đổi phí và đối chiếu miền Train. Sau đó predictor đã khóa xử lý giá trị thiếu, tính điểm, phân loại và tính đóng góp. Đường bộ và dữ liệu hãng được đọc riêng để tham chiếu. Khi hiển thị, dùng `VietnamPrediction` và các đóng góp bằng VND. `PreparedOrder.model_inputs()` dành cho pipeline và thực nghiệm nội bộ.

```python
from pathlib import Path
from src.streamlit_core.model import load_predictor
from src.streamlit_core.vietnam_input import VietnamOrder, prepare_vietnam_order, predict_vietnam_order
from src.streamlit_core.vietnam_reference import load_vietnam_references

root = Path.cwd()
references = load_vietnam_references(root)
predictor = load_predictor(root)
order = VietnamOrder(
    purchase_date="12/12/2026", purchase_time="10:30", distance_method="province",
    origin_code="01", destination_code="79", freight_vnd=45000, item_count=2,
    order_weight_g=750, order_volume_cm3=3200,
)
prepared = prepare_vietnam_order(references, order)
result = predict_vietnam_order(predictor, prepared)
```

## Kết quả từ các ca kiểm thử

Các dòng dưới đây lấy từ lần gọi thực tế qua pipeline với đơn kiểm thử. Điểm được làm tròn để trình bày, cờ phân loại dùng giá trị đầy đủ.

| Ca kiểm thử | Khoảng cách đưa vào mô hình (km) | Đường bộ tham chiếu (km) | Điểm nguy cơ | Kết quả |
| --- | ---: | ---: | ---: | --- |
| Hà Nội → TP.HCM, phí 45.000 VND | 1.143,226 | 1.617,755 | 0,059269864 | Không giao trễ |
| TP.HCM → Hà Nội, giữ các đầu vào khác | 1.143,226 | 1.618,566 | 0,059269864 | Không giao trễ |
| Cùng tỉnh, nhập 12 km | 12,000 | — | 0,041237224 | Không giao trễ |
| Nhập 300 km, thiếu phí và trọng lượng | 300,000 | — | 0,046189303 | Không giao trễ, cung cấp 5/7 biến |
| Nhập 4.000 km, phí 150.000 VND | 4.000,000 | — | 0,151113739 | Có nguy cơ giao trễ, khoảng cách ngoài Min–Max |

Tra cứu GHN với nhóm gửi Hà Nội/TP.HCM, tuyến nội tỉnh nội thành và trọng lượng 1.000 g trả mức cơ sở 21.000 VND cho 3.000 g và mức cộng 2.500 VND mỗi 500 g. Tra cứu GHTK Express cho nhóm gửi Hà Nội/TP.HCM, nội tỉnh đến xã và 19.999 g trả mức cơ sở 30.000 VND đã gồm VAT, thời gian nguồn 1–3 ngày từ lúc lấy hàng và ghi chú giao đến xã cộng một ngày. Trọng lượng 20.000 g không thỏa giới hạn dưới 20.000 g của biểu phí này.

## Kiểm thử và giới hạn

**50 PASS · 0 FAIL** trong các bộ kiểm thử tự động đã chạy. Tái lập bằng các lệnh bên dưới. Hai bộ hồi quy sử dụng bằng chứng tổng hợp đã lưu và kiểm tra dự báo đơn lẻ, CSV, giải thích và khởi chạy loopback của luồng Brazil. [Kết quả kiểm thử CSV](vietnam_core_test_results.csv) · [Manifest và SHA-256](vietnam_core_manifest.json)

```powershell
.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_vietnam_core.py -v
.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_streamlit*.py" -v
```

Docker Desktop vẫn chạy hai container của dự án khác. Kiểm thử ngoại tuyến xác nhận suy luận thành công trong phiên không truy cập được Docker, có chặn mạng và tạo tiến trình. Điều kiện tắt daemon trên toàn máy chưa được thực hiện.

Khi đối chiếu hồ sơ TASK 18, bản DOCX hiện có trong `submission/` có SHA-256 khác manifest TASK 18 và thư mục này thiếu bản PDF được liệt kê. Dấu thời gian của DOCX có trước lượt triển khai TASK 19.4. Báo cáo chính và trạng thái `PROVISIONALLY_COMPLETED` được giữ theo phạm vi đã duyệt.

Điểm là kết quả mô phỏng từ dữ liệu Olist Brazil. Chưa có nhãn giao hàng Việt Nam để kiểm chứng độ chính xác hoặc calibration. Cảnh báo miền mô tả độ khác biệt của đầu vào so với Effective Train. Đóng góp đặc trưng mô tả cách mô hình tính điểm. Thời gian OSRM là thời gian lái xe ước tính theo profile car. Các nhóm và điều kiện GHN/GHTK cần được người gọi xác nhận từ nguồn trước khi tra cho một đơn cụ thể.

Đã đối chiếu hash của model, preprocessing, threshold và các khóa nghiên cứu với hồ sơ 19.2–19.3. Selection `LOCKED`, Test `EVALUATED_LOCKED`, hậu kiểm DEC-066 `CLOSED`. Code và dữ liệu local đã sẵn sàng cho các bước triển khai EXP11–EXP15 và kết nối Streamlit sau khi được duyệt. Sinh viên đã nghiệm thu TASK 19.4 và duyệt triển khai TASK 19.5. Tái sử dụng 50 kết quả kiểm thử. Rà lại điều kiện tắt Docker daemon ở TASK 19.7 nếu có thể. Sai lệch DOCX và thiếu PDF được chuyển sang TASK 19.8.
