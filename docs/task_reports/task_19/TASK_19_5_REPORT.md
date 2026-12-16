# TASK 19.5 — Thực nghiệm mô phỏng thị trường Việt Nam

**CLOSED_LOCAL · 11/12/2026.** TASK 19.4 đã CLOSED_LOCAL. TASK 18 giữ PROVISIONALLY_COMPLETED. Thiết kế khóa trước suy luận lúc **10:40:46 ICT**. Kịch bản, đối chứng và tiêu chí được giữ qua mọi lần chạy. Phạm vi TASK 19.1 được đối chiếu qua DEC-072, MASTER_CONTEXT và TASK_ROADMAP vì không tìm thấy báo cáo riêng. [Giao thức và giả định](vietnam_experiment_protocol.md) · [Khóa thiết kế](../../../results/vietnam/design_lock.json) · [Đầu vào kịch bản](../../../configs/vietnam_experiments.json)

## Tổng hợp

| EXP | Kết quả | Diễn giải |
| --- | --- | --- |
| EXP11 · Đơn Việt Nam | 8 đơn, điểm từ 4,278% đến 6,258%, 0/8 được gắn cờ. | Điểm giữa kịch bản không tăng đều theo khoảng cách vì nhiều đầu vào đồng thời thay đổi. |
| EXP12 · Tỷ giá | 40 lượt, chênh tuyệt đối lớn nhất 0,08423 điểm phần trăm. 0/32 lần đổi lớp khi so bốn mốc lịch sử với 2026. | Điểm dịch chuyển nhỏ so với khoảng cách đến ngưỡng trong tám đơn này. |
| EXP13 · What-if | 67 lượt, 0 lượt vượt ngưỡng. Biên độ đơn biến lớn nhất là số dòng mặt hàng (2,844 điểm phần trăm), sau đó là khoảng cách (2,140). | Thứ hạng phụ thuộc dải khảo sát và mốc kiểm soát đã chọn. |
| EXP14 · Miền huấn luyện | 115 lượt, 99 vector duy nhất. Có 34/99 vector chứa biến ngoài P01–P99 nhưng còn trong Min–Max. | Cảnh báo tập trung ở phí quy đổi thấp và số dòng mặt hàng cao. |
| EXP15 · Haversine và OSRM | 1.122 tuyến có hướng thuộc 561 cặp. Trung vị chênh 201,56 km, tương đương trung vị 37,47% theo từng tuyến. | Haversine dùng cho mô hình. Chênh đường bộ và thời gian lái dùng tham chiếu tuyến. |

Điểm mô phỏng được hiển thị trên thang phần trăm. Ngưỡng LR-B-before là 0.07923154557075505, khoảng 7,923% trên cùng thang. Chưa có nhãn từ đơn thật ở Việt Nam để kiểm chứng phân loại hoặc diễn giải điểm thành xác suất giao trễ.

## EXP11 — Phản ứng theo tám đơn giả định

| Kịch bản | Haversine hoặc km nhập tay | Phí giả định (VND) | Đường bộ (km) | Lái xe (giờ) | Điểm mô phỏng |
| --- | ---: | ---: | ---: | ---: | ---: |
| VN01 · Nội thành TP.HCM | 10,00 | 21.000 | — | — | 5,207% |
| VN02 · Cùng tỉnh | 50,00 | 29.000 | — | — | 4,278% |
| VN03 · TP.HCM → Đồng Nai | 20,89 | 35.000 | 24,43 | 0,38 | 5,419% |
| VN04 · TP.HCM → Cần Thơ | 129,57 | 40.000 | 170,31 | 2,29 | 4,940% |
| VN05 · Hà Nội → Đà Nẵng | 605,42 | 49.000 | 769,97 | 10,32 | 5,596% |
| VN06 · TP.HCM → Đà Nẵng | 610,79 | 46.000 | 859,90 | 10,81 | 6,258% |
| VN07 · TP.HCM → Hà Nội | 1.143,23 | 56.000 | 1.618,57 | 21,08 | 5,854% |
| VN08 · Cà Mau → Cao Bằng | 1.504,62 | 70.000 | 2.177,98 | 28,10 | 4,979% |

Hai khoảng cách nội tỉnh do đề bài xác định. Tuyến liên tỉnh dùng số liệu từ các điểm đã nghiệm thu. Thời điểm đặt, phí, số dòng, trọng lượng và thể tích là giả định. VN08 có khoảng cách lớn nhất và đóng góp khoảng cách **+0,304 log-odds**. Cùng đơn này có đóng góp số dòng **−0,482** và cờ cuối tuần **−0,102**. Chênh giữa VN08 và VN06 là kết quả của tổ hợp đầu vào. [Điểm, bảy biến và phân loại](../../../results/vietnam/tables/exp11_scores.csv) · [Đóng góp](../../../results/vietnam/tables/exp11_contributions.csv) · [Biểu đồ](../../../results/vietnam/figures/exp11_scenario_scores.png)

## EXP12 — Độ nhạy tỷ giá

| Mốc | Loại tỷ giá | Δ trung bình so với 2026 (điểm phần trăm) | Δ tuyệt đối lớn nhất | Đổi lớp |
| --- | --- | ---: | ---: | ---: |
| 2016 | Trung bình năm | −0,04461 | 0,06709 | 0/8 |
| 2017 | Trung bình năm | −0,05604 | 0,08423 | 0/8 |
| 2018 | Trung bình năm | −0,04288 | 0,06449 | 0/8 |
| 2024 | Trung bình năm | −0,00014 | 0,00022 | 0/8 |
| 2026 | Chéo tham chiếu theo ngày, DEC-073 | 0 | 0 | 0/8 |

Ví dụ phí 70.000 VND của VN08 đi vào pipeline với khoảng 15,625 BRL ở mốc 2026 và 9,986 BRL ở mốc 2017. Sáu biến còn lại giữ nguyên. Biên độ của từng đơn qua năm mốc từ **0,02651** điểm phần trăm (VN01) đến **0,08423** (VN08). Đơn gần ngưỡng hơn có thể phản ứng khác. Mặc định tiếp tục theo DEC-073. [Từng lượt và phí quy đổi](../../../results/vietnam/tables/exp12_scores.csv) · [Theo năm](../../../results/vietnam/tables/exp12_by_year.csv) · [Theo đơn](../../../results/vietnam/tables/exp12_by_scenario.csv) · [Biểu đồ](../../../results/vietnam/figures/exp12_fx_delta.png)

## EXP13 — What-if theo từng biến và tổ hợp

| Biến hoặc tổ hợp | Δ đầu–cuối dãy (điểm phần trăm) |
| --- | ---: |
| Số dòng mặt hàng, 1 → 5 | −2,844 |
| Khoảng cách, 10 → 1.200 km | +2,140 |
| Giờ đặt, 00 → 23 | +0,573 |
| Trọng lượng, 100 → 10.000 g | +0,526 |
| Ngày thường → cuối tuần | −0,470 |
| Phí, 15.500 → 100.000 VND | +0,293 |
| Thể tích, 500 → 100.000 cm³ | −0,028 |
| Khoảng cách và phí cùng tăng | +2,374 |
| Số dòng, trọng lượng và thể tích cùng tăng | −2,768 |

Các dãy đơn biến đi theo một chiều trên lưới khảo sát. Trong dãy kiện, giảm điểm do số dòng lớn hơn phần tăng theo trọng lượng. Điểm cao nhất **6,943%** ở tổ hợp 1.200 km và 80.000 VND, còn cách ngưỡng **0,980 điểm phần trăm**. Các sai khác mô tả cơ chế mô hình trên lưới đã khóa. Chúng không xác nhận hiệu quả can thiệp vận hành. [Điểm](../../../results/vietnam/tables/exp13_scores.csv) · [Δ đóng góp](../../../results/vietnam/tables/exp13_contributions.csv) · [Tóm tắt](../../../results/vietnam/tables/exp13_effects.csv) · [Hình đơn biến](../../../results/vietnam/figures/exp13_one_at_a_time.png) · [Hình tổ hợp](../../../results/vietnam/figures/exp13_joint.png)

## EXP14 — Miền Effective Train

| Nhóm | Lượt | Vector duy nhất trong nhóm | Ngoài P01–P99 theo lượt | Ngoài P01–P99 theo vector |
| --- | ---: | ---: | ---: | ---: |
| EXP11 | 8 | 8 | 3/8 | 3/8 |
| EXP12 | 40 | 40 | 25/40 | 25/40 |
| EXP13 | 67 | 59 | 9/67 | 9/59 |
| Toàn bộ | 115 | 99 | 37/115 | 34/99 |

Tám vector EXP11 lặp lại ở mốc 2026 của EXP12. EXP13 dùng lại mốc chung và có điểm trùng giữa các dãy. Trên 99 vector duy nhất, **25** có phí dưới P01 (7,78 BRL), **9** có số dòng trên P99 (3 dòng). Các biến còn lại đều trong P01–P99. Có **0** vector ngoài Min–Max, thiếu hoặc không hợp lệ. Mẫu số chỉ phản ánh thiết kế mô phỏng. Miền từng biến không xác lập độ tương đồng phân phối đa biến hay độ chính xác giữa hai thị trường. [Trạng thái từng lượt](../../../results/vietnam/tables/exp14_case_domain.csv) · [Mẫu số theo nhóm và đặc trưng](../../../results/vietnam/tables/exp14_domain_counts.csv) · [Biểu đồ](../../../results/vietnam/figures/exp14_training_domain.png)

## EXP15 — Haversine và OSRM

| Chỉ số | Nhỏ nhất | P05 | Trung vị | P95 | Lớn nhất |
| --- | ---: | ---: | ---: | ---: | ---: |
| Haversine (km) | 20,46 | 81,04 | 605,42 | 1.312,10 | 1.504,62 |
| Đường bộ (km) | 24,07 | 100,51 | 809,96 | 1.968,36 | 2.296,39 |
| Đường bộ trừ Haversine (km) | 3,53 | 17,98 | 201,56 | 645,04 | 877,10 |
| Chênh tương đối theo Haversine | 7,38% | 16,36% | 37,47% | 58,66% | 97,40% |
| Hệ số vòng đường | 1,074 | 1,164 | 1,375 | 1,587 | 1,974 |
| Thời gian lái (giờ) | 0,33 | 1,41 | 10,55 | 25,25 | 29,10 |

Pearson **0,9933** và Spearman **0,9951** mô tả liên hệ trên 1.122 tuyến. Hai chiều trong 561 cặp chia sẻ Haversine, nên 1.122 dòng không được xem là quan sát độc lập. Hệ số cao nhất là Đắk Lắk → Lâm Đồng (**1,974**), thấp nhất là Ninh Bình → Hà Nội (**1,074**). Chênh chiều trung vị là **1,74 km** và **4,57 phút**. Chênh lớn nhất theo km là Đà Nẵng ↔ Quảng Ngãi (**13,53 km**). Chênh thời gian lớn nhất là Lạng Sơn ↔ An Giang (**15,08 phút**). OSRM MLD profile car dùng snapshot OpenStreetMap ngày 01/12/2026 do Geofabrik cung cấp. Thời gian chỉ gồm lái xe ước tính theo profile. [Phân phối](../../../results/vietnam/tables/exp15_distribution.csv) · [Tuyến cực trị](../../../results/vietnam/tables/exp15_detour_extremes.csv) · [Cặp chênh chiều](../../../results/vietnam/tables/exp15_direction_extremes.csv) · [Biểu đồ](../../../results/vietnam/figures/exp15_haversine_osrm.png) · [OpenStreetMap/ODbL](https://www.openstreetmap.org/copyright)

## Bối cảnh và giới hạn

LPI tổng thể 2023 là **3,3** cho Việt Nam (hạng nhóm 43) và **3,2** cho Brazil (hạng nhóm 51). Hạ tầng đều **3,2**. Hợp phần đúng hạn lần lượt **3,3** và **3,5**. GHN phân phí nội tỉnh theo địa bàn và mốc cân. GHTK Express ghi thời gian từ lúc lấy hàng, VAT và điều kiện cộng thêm. Các nguồn này giúp chọn giả định hợp lý và mô tả bối cảnh logistics. [World Bank LPI 2023](https://documents1.worldbank.org/curated/en/099042123145531599/pdf/P17146804a6a570ac0a4f80895e320dda1e.pdf#page=47) · [GHN](https://ghn.vn/pages/dich-vu-giao-hang) · [GHTK](https://ghtk.vn/dich-vu-giao-hang/giao-hang-tan-noi-express/bang-gia-dich-vu-express-ap-dung-tu-01-12-2025/)

Đánh giá vận hành cần nhãn thực tế từ thời hạn đã cam kết và kiểm tra giá trị đầu vào tại lúc đặt hàng. Set B hiện có 2 biến CONFIRMED, 3 ASSUMED và 2 UNKNOWN theo giao thức Olist. Tọa độ đại diện khác địa chỉ giao/nhận thật. Thời gian lái chỉ là một phần của thời gian toàn trình. Tỷ lệ vượt ngưỡng bằng 0 trong thiết kế này không cho biết tỷ lệ giao trễ hoặc hiệu quả cảnh báo trong thực tế.

## Tái lập và nghiệm thu

```powershell
.venv\Scripts\python.exe -B -X utf8 -m src.experimental_design.run_vietnam_simulation --verify
```

Hai lượt tái lập cho **24 tệp trùng byte** gồm 17 CSV, 6 PNG và 1 tệp tóm tắt. Đã đối chiếu sáu hình với bảng. **9 PASS, 0 FAIL, 0 BLOCKED** bao gồm suy luận theo lô, tái tạo điểm từ log-odds, các biến kiểm soát, mẫu số EXP14, dữ liệu tuyến và hash đã khóa. Selection giữ LOCKED, Test giữ EVALUATED_LOCKED và DEC-066 CLOSED. [Script tính kết quả](../../../src/experimental_design/vietnam_simulation.py) · [Script xuất và tái lập](../../../src/experimental_design/run_vietnam_simulation.py) · [Kiểm thử](vietnam_experiment_test_results.csv) · [Manifest](vietnam_experiment_manifest.json)

Sinh viên đã nghiệm thu TASK 19.5 và duyệt TASK 19.6. Đóng local sau khi đối chiếu SHA-256 với manifest và dùng lại 9 kiểm thử đã đạt. Kiểm thử tắt Docker daemon chuyển sang TASK 19.7 nếu điều kiện cho phép. Sai lệch DOCX và thiếu PDF chuyển sang TASK 19.8.
