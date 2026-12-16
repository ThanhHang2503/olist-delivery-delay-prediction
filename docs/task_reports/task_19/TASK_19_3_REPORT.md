# TASK 19.3 — Ma trận định tuyến OSRM

**CLOSED_LOCAL · 11/12/2026**. Sinh viên đã nghiệm thu và duyệt TASK 19.4. Khi đóng, đối chiếu hash của ma trận, báo cáo QA và bản tóm tắt xác minh đã lưu.

TASK 19.2 đã **CLOSED_LOCAL** sau khi xác minh các artifact đã nghiệm thu. Hai tệp FX của TASK 19.2 được lưu nguyên byte trong thư mục local `data/raw_data/vietnam/fx_task_19_2/`. TASK 18 giữ **PROVISIONALLY_COMPLETED**. [Báo cáo TASK 19.2](TASK_19_2_REPORT.md) · [Manifest nguồn](data_sources_manifest.json)

## FX-01 theo DEC-073

Mốc triển khai cố định là **1 BRL = 4.480,040459705969… VND**. Tỷ giá trung tâm NHNN do VietinBank công bố ngày **11/12/2026 lúc 09:30** là 25.689 VND/USD. Cùng thời điểm thu thập, API Banco Central do Brasil chưa có bản đóng cửa ngày 11/12. Bản đóng cửa gần nhất ngày **10/12/2026 13:06:31.34112 giờ Brasília** có mua 5,73380 và bán 5,73440 BRL/USD. Trung điểm 5,73410 BRL/USD dùng làm chân BRL qua USD.

Đây là tỷ giá tham chiếu triển khai ghép hai công bố gần nhất, không phải tỷ giá trung bình năm. Tiền nhập VND được quy đổi bằng nhân với nghịch đảo của tỷ giá VND/BRL. Bốn giá trị trung bình năm 2016, 2017, 2018 và 2024 giữ nguyên số gốc và các tỷ giá chéo trong lịch sử. Quyết định không sử dụng dự báo để chọn tỷ giá. [VietinBank](https://www.vietinbank.vn/ty-gia-khcn) · [Banco Central do Brasil](https://ptax.bcb.gov.br/ptax_internet/consultarTodasAsMoedas.do?method=consultaTodasMoedas) · [FX-01](../../../data/processed/vietnam/exchange_rate.json) · [Lịch sử tỷ giá](../../../data/processed/vietnam/exchange_rate_history.csv)

## Dữ liệu và môi trường

- Dùng bản `vietnam-261201.osm.pbf` SHA-256 `dea15bd9b560cd20f516d6932c7de6adcf8d7f3a50605574aa0a5eb61ab3f132` và bảng 34 điểm SHA-256 `a5a2956ec10684647653a36f7f527dbf04ed08f11fbbf416fc71329544c3d9f6`. Snapshot replication 01/12/2026 20:58:13 UTC. Dữ liệu bản đồ © OpenStreetMap contributors. Geofabrik trích xuất và phân phối theo ODbL 1.0. [Geofabrik](https://download.geofabrik.de/asia/vietnam/) · [OpenStreetMap và giấy phép](https://www.openstreetmap.org/copyright)
- Docker Desktop đã được khởi động. Daemon 28.3.3 chạy Linux amd64 trên WSL 2, cấp 8 CPU logic và 12.377.620.480 byte RAM. Swap Linux có sẵn 3 GiB. Phân vùng Linux của Docker báo còn khoảng 952 GiB dung lượng ảo, còn dung lượng vật lý tại lúc kiểm tra khoảng 41,9 GiB trên C và 162 GiB trên D. Graph ghi trên D. Container xây graph giới hạn 4 CPU. Lần chạy đầu giới hạn 10 GiB RAM và thoát mã 137 trong bước mở rộng cạnh khi mẫu cuối đã dùng 9,879 GiB. Lần thử lại giới hạn RAM 10,5 GiB và tổng RAM cộng swap khoảng 13,25 GiB. Giữ log và receipt của lần lỗi.
- OSRM `v6.0.0` pin theo image Linux amd64 `ghcr.io/project-osrm/osrm-backend@sha256:5116c66d814485be70bc7b239be890e4d36f62b1025a2f1c8139c20fa2697309`. Các tag bản lịch mới hơn đã kiểm tra chưa có image tương ứng trong registry. [Gói OSRM chính thức](https://github.com/Project-OSRM/osrm-backend/pkgs/container/osrm-backend/399470569?tag=v6.0.0)

## Quy tắc và hạn chế định tuyến

Thời gian OSRM là thời gian lái xe ước tính theo profile **car**. Cả khoảng cách và thời lượng thuộc đường đi mà profile chọn. Dữ liệu không đại diện cho lịch làm việc, trung chuyển, thời gian lấy/giao kiện hoặc hạn chế của xe tải chuyên dụng. Haversine từ tọa độ gốc dùng đúng hàm và bán kính 6.371,0088 km của dự án. Ma trận đường bộ và hệ số vòng đường dùng tham chiếu offline. Ứng dụng sau này đọc CSV. Test giữ EVALUATED_LOCKED, Selection giữ LOCKED, DEC-066 giữ CLOSED.

Ngưỡng rà soát được chọn trước khi đọc ma trận. Snap từ 500 m cần xem độ lệch giữa điểm hành chính và điểm trên đường, từ 2.000 m cần xem ưu tiên. Hệ số vòng đường ngoài 0,98–3,00 đánh dấu đường vòng lớn hoặc khoảng cách đường bộ ngắn hơn đáng kể so với Haversine tính từ tọa độ gốc. Tốc độ trung bình ngoài 15–120 km/h cần xem ảnh hưởng của loại đường, chuyển hướng và dữ liệu tốc độ. Hai chiều được đánh dấu nếu chênh đường bộ đồng thời trên 5 km và 15%, hoặc chênh thời gian đồng thời trên 15 phút và 20%. Các mốc nhằm ưu tiên kiểm tra, không phải tiêu chuẩn loại bỏ dữ liệu.

## Thực thi OSRM

| Bước | Thời gian (giây) | RAM cao nhất theo log OSRM (byte) |
| --- | ---: | ---: |
| `osrm-extract -t 4 -p /opt/car.lua` | 499,671 | 11.253.690.368 |
| `osrm-partition -t 4` | 308,500 | 3.352.756.224 |
| `osrm-customize -t 4` | 47,500 | 3.022.086.144 |

Ba lệnh hoàn tất với mã 0 và tạo 26 tệp graph, tổng 4.505.644.492 byte. `customize` ghi cảnh báo về các nút biên không đến được ở một số ô MLD. Bảng OD kiểm tra riêng khả năng định tuyến giữa 34 điểm được khóa. `osrm-routed --algorithm MLD -t 4 --max-table-size 100` chỉ mở cổng loopback. Lần kết nối đầu đóng khi daemon đang nạp graph. Đã lưu log, mở lại với vòng kiểm tra sẵn sàng có giới hạn và dùng lại nguyên graph đã xác minh. Table `annotations=distance,duration` phản hồi trong khoảng 0,109 giây. Mẫu RAM của container định tuyến là 2,82 GiB. Container task đã dừng, xóa và xác minh không còn theo nhãn `org.olist.task=19.3`. [Lệnh, log và digest](routing_manifest.json)

## Ma trận định tuyến và kiểm tra chất lượng

Table trả đủ **34 × 34** ô. Bỏ 34 ô đường chéo, thu được **1.122/1.122 tuyến có hướng thành công**, 0 tuyến `NO_ROUTE` và 0 ô không hợp lệ. Kiểm tra từng dòng với JSON gốc, đúng tập mã hành chính, không trùng cặp và không có giá trị âm, thiếu hoặc không hữu hạn. Không dùng ước lượng dự phòng để lấp ô. [Ma trận CSV](../../../data/processed/vietnam/vietnam_route_matrix.csv) · [Kết quả QA](route_quality_report.csv)

| Chỉ số theo tuyến | Nhỏ nhất | P05 | Trung vị | P95 | Lớn nhất |
| --- | ---: | ---: | ---: | ---: | ---: |
| Haversine (km) | 20,46 | 81,04 | 605,42 | 1.312,10 | 1.504,62 |
| Đường bộ (km) | 24,07 | 100,51 | 809,96 | 1.968,36 | 2.296,39 |
| Thời gian lái xe (giờ) | 0,33 | 1,41 | 10,55 | 25,25 | 29,10 |
| Hệ số vòng đường | 1,074 | 1,164 | 1,375 | 1,587 | 1,974 |
| Tốc độ suy ra (km/h) | 55,01 | 71,59 | 77,18 | 81,56 | 88,30 |

- Cả 68 lượt snap ở hai vai trò đều đạt. Độ lệch lớn nhất là **44,62 m** tại Tuyên Quang, mã `08`. Snap phản ánh điểm gắn vào mạng đường, chưa đánh giá địa chỉ lấy hoặc giao kiện thực tế.
- Không có cặp vượt ngưỡng cảnh báo trong lần kiểm tra này. Chênh lệch quãng đường hai chiều lớn nhất là **13,53 km** giữa Đà Nẵng (`48`) và Quảng Ngãi (`51`), khoảng 10,16% so với chiều ngắn hơn. Chênh lệch thời gian tuyệt đối lớn nhất là **15,08 phút** giữa Lạng Sơn (`20`) và Rạch Giá (`91`), khoảng 0,98% so với chiều nhanh hơn. Hai chiều được giữ riêng.
- Kiểm tra trực quan sáu hình tuyến với điểm xuất phát màu xanh và điểm đến màu cam. Đường ngắn đi theo hướng tương ứng với hai đầu mút. Tuyến Hà Nội → Cà Mau trải dọc trục Bắc–Nam. Hai tuyến miền núi bám cùng hành lang uốn lượn, với thời gian và quãng đường hai chiều vẫn khác nhau. Khi đối chiếu Route Service với Table, sai khác lớn nhất là 2,7 m và 0 giây. [Hình kiểm tra sáu tuyến](../../../data/processed/vietnam/osrm_v6_0_0_mld/osrm_route_samples.png)

| Tuyến rà soát | Mã có hướng | Đường bộ (km) | Thời gian lái (giờ) |
| --- | --- | ---: | ---: |
| Hà Nội → Phố Hiến, tuyến ngắn | `01 → 33` | 56,73 | 0,752 |
| Đà Nẵng → Huế, tuyến ngắn ven biển | `48 → 46` | 96,88 | 1,437 |
| TP.HCM → Nha Trang, tuyến trung bình | `79 → 56` | 412,81 | 4,881 |
| Hà Nội → Cà Mau, tuyến dài | `01 → 96` | 1.906,83 | 24,623 |
| Điện Biên Phủ → Lai Châu, tuyến miền núi | `11 → 12` | 197,03 | 2,347 |
| Lai Châu → Điện Biên Phủ, tuyến miền núi chiều ngược | `12 → 11` | 197,11 | 2,323 |

Đối chiếu metadata và SHA-256 của mô hình LR-B-before, preprocessing, ngưỡng `0.07923154557075505` và các manifest khóa nghiên cứu đều đạt. Kiểm tra cú pháp bốn script và `git diff --check` đạt. Dữ liệu graph, PBF và ma trận giữ local theo `.gitignore`. Không mở Test, chạy EXP11–EXP15 hoặc đưa thay đổi vào Git index. TASK 19.4 kế tiếp đã được phê duyệt.

## Tái lập

Từ thư mục gốc, với Docker Desktop đã chạy context `desktop-linux`, thực hiện các lệnh sau. Chỉ cần chạy lệnh tải image nếu máy chưa có digest đã khóa. Script tạo graph kiểm tra SHA-256 trước khi dựng và tái sử dụng graph đã có nếu toàn bộ hash khớp. Script tạo ma trận truy cập OSRM qua loopback và dừng container do chính script tạo. Graph, log và các phản hồi thô được giữ local trên ổ D.

```powershell
docker --context desktop-linux pull --platform linux/amd64 ghcr.io/project-osrm/osrm-backend@sha256:5116c66d814485be70bc7b239be890e4d36f62b1025a2f1c8139c20fa2697309
.venv\Scripts\python.exe -B docs/task_reports/task_19/update_fx_01.py
.venv\Scripts\python.exe -B docs/task_reports/task_19/prepare_osrm_graph.py
.venv\Scripts\python.exe -B docs/task_reports/task_19/build_route_matrix.py
.venv\Scripts\python.exe -B docs/task_reports/task_19/verify_route_artifacts.py
```
