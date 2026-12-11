# Giao thức và phát hiện EDA — TASK 03

Sinh viên đã nghiệm thu 14 phát hiện và bộ đầu ra TASK 03. DEC-034 khóa phương án B (`actual_delivery_date > estimated_delivery_date`) làm tham chiếu mô tả và giữ phương án A (`actual_delivery_timestamp > estimated_delivery_timestamp`) để đối chiếu. Bảy ứng viên và trạng thái khả dụng được giữ đến TASK 05. [Decision Log](decisions/DECISION_LOG.md) · [Báo cáo đóng TASK 03](task_reports/task_03/TASK_03_REPORT.md)

## Giao thức xác định trước khi chạy

### Mục tiêu và giới hạn mẫu

| Mục tiêu | Câu hỏi | Mẫu và bằng chứng |
| --- | --- | --- |
| Đo độ phủ và chênh lệch giữa hai quy tắc nhãn | RQ-01 | Toàn bộ Orders làm mẫu số độ phủ. Mẫu có nhãn tạm gồm `delivered` và hai mốc giao parse được. Lưu bảng tổng quan và bảng chéo A/B. |
| Mô tả thực trạng theo giai đoạn, vùng và hai chu kỳ trong tuần/ngày | RQ-01–02 | Một dòng mỗi `order_id`. Nhóm năm, tháng-năm, tháng trong năm, thứ, cuối tuần, giờ, bang khách hàng và nhóm nội/liên bang. Tổng đơn dùng cả đơn thiếu nhãn. |
| Khảo sát các yếu tố vận chuyển và hàng hóa | RQ-03 | Sáu bảng đã đăng ký. Tổng hợp theo đơn trong bộ nhớ, lưu phân bố và nhóm cho bảy biến. Bảng hai yếu tố dùng khoảng cách × phí, khoảng cách × số dòng hàng và thứ × ca giờ. |
| Kiểm tra chất lượng, phụ thuộc và độ ổn định mô tả | RQ-01–03 | Độ phủ theo trạng thái/năm, cờ dữ liệu, thống kê phân bố, tương quan và so sánh nhóm theo năm của cả hai quy tắc. |

Nguồn là Olist Kaggle Version 2 cố định theo DEC-033. [Data Card](data_card.md) · [Data Manifest](../results/data_profile/dataset_manifest.csv)

Toàn bộ TASK 03 thuộc **EDA mô tả toàn kỳ**. Chưa có split chính thức. Kết quả toàn kỳ không tham gia chọn feature, mô hình, tham số hoặc ngưỡng. Các xu hướng liên quan lựa chọn mô hình là giả thuyết cần kiểm tra lại trên dữ liệu phát triển theo TASK 06. Dữ liệu giao thực tế, kết quả giao và cờ chronology dựa vào mốc hậu kết quả chỉ dùng cho phân tích; cutoff dự báo vẫn là `order_purchase_timestamp`.

### Cohort, nhãn tạm và mẫu số

- A tạm: giao thực tế muộn hơn **timestamp** dự kiến. B tạm: **ngày lịch** giao thực tế muộn hơn ngày dự kiến, theo ngày ghi trong nguồn, chưa suy đoán múi giờ. Chỉ so sánh trên các đơn `delivered` với hai mốc parse được. Đơn ngoài cohort không có nhãn tạm.
- Không loại đơn có cờ chronology khỏi cohort chính. Kiểm tra độ nhạy theo A/B ở mọi nhóm có tỷ lệ và so sánh toàn kỳ khi tạm bỏ đơn có cờ chronology. B dùng để đọc biểu đồ chính vì hạn dự kiến lưu ở nửa đêm. Đây là lựa chọn trình bày và W09/W18 vẫn DEFERRED đến TASK 04.
- Tỷ lệ trễ = số trễ / số có nhãn tạm. Độ phủ nhãn = số có nhãn / tổng số đơn trong nhóm. Tỷ lệ khi mẫu số bằng 0 để trống. Bảng ghi cờ **ít nhãn** khi dưới 100 và **độ phủ thấp** khi dưới 90%. Đánh dấu hai tháng biên theo tháng tạo đơn sớm nhất/muộn nhất quan sát được. Các ngưỡng này chỉ để cảnh báo khi đọc EDA.
- Các nhóm có missing được giữ riêng trong bảng một yếu tố và hai yếu tố. Bảng hai yếu tố ghi thêm số đơn và tỷ lệ có cả hai đầu vào trong tổng đơn thuộc phạm vi của phân tích, bên cạnh độ phủ nhãn trong từng ô. Cột tỷ lệ có thể làm tròn để hiển thị. Mẫu số và tử số đầy đủ nằm trong CSV.

### Tổng hợp dữ liệu thô và xử lý thiếu trong EDA

Kiểm tra khóa theo DEC-033 và TASK 02. Item ghép N:1 với Products và Sellers, tổng hợp trước khi đưa vào Orders. Customers ghép 1:1. Với phí, cân nặng và thể tích, chỉ tính tổng khi **mọi** dòng item trong đơn có trường số cần thiết; giữ số 0 quan sát. Số lượng mặt hàng là số dòng item trên khóa ghép duy nhất. Đơn không item để thiếu các đại lượng item, không điền 0. Thể tích là tổng tích ba chiều trên từng dòng item. Tất cả biến EDA cấp đơn chỉ nằm trong bộ nhớ.

EDA geo sàng lọc cặp lat/lon theo miền toán học và hộp rộng Brazil đã dùng tại TASK 02. Loại cặp trùng chính xác khỏi phép lấy median tọa độ EDA theo ZIP. Với mỗi ZIP, lấy median riêng cho vĩ độ/kinh độ trên các **cặp** phân biệt hợp lệ. Dùng Haversine với bán kính 6.371,0088 km trên cặp đại diện; kết quả là khoảng cách địa lý, không phải tuyến đường. Với đơn nhiều người bán, lấy khoảng cách **lớn nhất** trong các người bán để minh họa chặng xa nhất, chỉ tính nếu mọi người bán và khách đều có tọa độ. Thiếu phía nào giữ missing. Phép tính chặng xa có thể đi cùng hiệu ứng số người bán, không được dùng làm quy tắc chính thức. W19/W20 vẫn DEFERRED. Đơn nội bang khi mọi người bán cùng bang với khách, liên bang khi mọi người bán ở bang khác, hỗn hợp khi có cả hai, còn lại là chưa xác định.

### Ranh giới nhóm, tương quan và giới hạn

- Dùng giờ 0–23, thứ Hai–Chủ nhật, ngày thường/cuối tuần. Ca giờ kết hợp với thứ là 00–05, 06–11, 12–17, 18–23, theo giờ lưu của nguồn.
- Khoảng cách nhóm 0–100, trên 100–500, trên 500–1.000 và trên 1.000 km. Với phí vận chuyển, giữ 0 riêng, rồi các ngưỡng 10, 20, 40 theo đơn vị tiền nguồn. Cân nặng dùng 0 riêng và ngưỡng 500, 2.000, 10.000 g. Thể tích dùng 0 riêng và ngưỡng 1.000, 5.000, 20.000 cm³. Các nhóm liên tục đóng bên phải, nhóm cuối mở trên. Một dòng, hai dòng, từ ba dòng trở lên là nhóm số mặt hàng; bảng tần suất và thống kê phân bố giữ bằng chứng chi tiết. Giá trị âm nếu gặp nằm riêng.
- So sánh nhóm theo hai quy tắc và theo từng năm để phát hiện đảo chiều hoặc thiếu dữ liệu. Chọn khoảng cách × phí để xem chênh lệch trong cùng mức phí, khoảng cách × số dòng để đối chiếu cấu trúc đơn và thứ × ca giờ để xem phối hợp thời gian. Mọi ô đều giữ mẫu số và cờ ít dữ liệu.
- Dùng Spearman trên từng cặp quan sát đầy đủ để mô tả liên hệ đơn điệu khi các đại lượng có lệch phải. Xếp hạng lại riêng trong mỗi cặp. Với 0/1, diễn giải là liên hệ mô tả với lớp tạm. Giờ là biến vòng nên tương quan trên mã giờ có giới hạn, ưu tiên đọc theo từng nhóm giờ. Không dùng kiểm định p-value, không suy diễn nhân quả hoặc quyết định giữ/bỏ feature.
- Phát hiện ứng viên outlier với hàng rào 1,5 IQR trên các biến số liên tục/đếm, kết hợp cờ thiếu/số 0 và cờ phạm vi địa lý. Không xóa, điền, winsorize hoặc cắt outlier trong EDA. Nhóm nhiều mẫu, độ phủ và bằng chứng nhất quán ở cả hai quy tắc được diễn giải mạnh hơn nhóm ít mẫu. Biểu đồ tỷ lệ và số lượng dùng trục riêng hoặc khung riêng.


## Phát hiện và nhận xét nghiệp vụ

Mức bằng chứng trong phần này áp dụng cho **mô tả Olist toàn kỳ**. “Đã đối chiếu” là phép đếm trùng với bảng kiểm và kiểm thử. “Xu hướng mô tả” có đủ số quan sát theo giao thức và cần kiểm chứng lại. “Giả thuyết” chỉ dùng để thiết kế bước kiểm tra tiếp theo. Không suy luận nhân quả từ tỷ lệ nhóm hoặc hệ số Spearman.

### EDA-001 · RQ-01 · Quy tắc đồng ngày làm thay đổi tỷ lệ trễ

- **Bằng chứng.** Trong 99.441 đơn có 96.478 trạng thái `delivered`; 96.470 đơn đủ cohort tạm, độ phủ 97,01%. Có 2.971 đơn không có nhãn tạm. A có 7.826 trễ và 88.644 đúng/sớm hạn, tỷ lệ 8,11%. B có 6.534 trễ và 89.936 đúng/sớm hạn, tỷ lệ 6,77%. A cao hơn B **1,34 điểm phần trăm**.
- **Chuyển lớp.** TASK 02 đếm 1.292 cặp giao cùng ngày trong 96.476 cặp parse được, trước khi lọc trạng thái. TASK 03 giao cắt với cohort `delivered`, tái đếm 1.292 trường hợp cùng ngày và xác nhận tất cả đổi từ A trễ sang B đúng hạn, không có chiều ngược lại. Trường hợp đổi nhãn gồm 1 đơn năm 2016, 425 năm 2017 và 866 năm 2018. Có 9 trường hợp đổi nhãn mang cờ chronology.
- **Ý nghĩa và mức bằng chứng.** Đã đối chiếu. Quy ước về ngày hẹn ảnh hưởng trực tiếp đến số đơn cần giải trình. Khi tạm bỏ mọi cờ chronology còn 95.097 nhãn trong 98.059 đơn (96,98%), A 8,19% và B 6,85%. Kết luận về chênh lệch hai quy tắc vẫn giữ. TASK 04 xác minh ý nghĩa 00:00:00 và điều kiện nhãn. [Tổng quan hai quy tắc](../results/eda/tables/overview_rules.csv) · [Chuyển lớp](../results/eda/tables/label_transitions.csv) · [Hình thời gian giao](../results/eda/figures/01_delivery_overview.png)

### EDA-002 · RQ-01 · Thời gian đến giao thực tế thường ngắn hơn mốc hẹn

- **Bằng chứng.** Trên 96.470 đơn trong cohort, tuổi đơn lúc giao trung vị 10,22 ngày, trung bình 12,56, P95 29,27. Tuổi đơn tại mốc hẹn trung vị 23,23 ngày, trung bình 23,74, P95 38,42. Chênh theo ngày lịch trung vị −12 ngày, phân vị 25–75 là −17 đến −7. Với 6.534 đơn trễ theo B, chênh lệch trung vị là 7 ngày.
- **Ý nghĩa và mức bằng chứng.** Mô tả đã đối chiếu, chỉ cho đơn đủ nhãn. Khoảng cách với ngày hẹn giúp mô tả mức độ trễ và lập báo cáo vận hành, nhưng chỉ biết sau giao. TASK 04 giữ các biến hậu kết quả ngoài đầu vào mô hình. [Thống kê phân bố](../results/eda/tables/numeric_summary.csv) · [Histogram](../results/eda/tables/duration_histograms.csv)

### EDA-003 · RQ-01 · Tỷ lệ trễ thay đổi rõ theo giai đoạn và có tháng không đủ dữ liệu

- **Bằng chứng.** Năm 2017 có 2.453 trễ B/43.426 có nhãn trên 45.101 đơn (5,65%, phủ 96,29%). Năm 2018 quan sát được có 4.078/52.777 trên 54.011 đơn (7,73%, phủ 97,72%). Trong các tháng qua ngưỡng cảnh báo, tháng 03/2018 là 1.328/7.003 trên 7.211 đơn (18,96%, A 21,36%), tháng 11/2017 là 904/7.288 trên 7.544 đơn (12,40%, A 14,31%), và tháng 06/2018 là 71/6.096 trên 6.167 đơn (1,16%, A 1,36%). % độ phủ tương ứng 97,12%, 96,61% và 98,85%.
- **Giới hạn và ý nghĩa.** Xu hướng mô tả. Tháng 09/2016 chỉ có 1 nhãn/4 đơn. Tháng 11/2016 không có đơn. Tháng 09 và 10/2018 có lần lượt 16 và 4 đơn, không có nhãn. Tháng-năm và tháng trong năm có bảng riêng. Chỉ có 23 tháng cho tương quan lượng đơn–tỷ lệ quan sát được. Sau cảnh báo còn 20 tháng, Spearman với B = 0,568, với A = 0,626. Đây không phải tác động của lượng đơn hoặc bằng chứng mùa vụ; số chu kỳ hạn chế. TASK 06 cần kiểm tra độ ổn định theo thời gian trên dữ liệu phát triển. [Bảng thời gian và địa lý](../results/eda/tables/time_geography_rates.csv) · [Tương quan](../results/eda/tables/spearman.csv) · [Hình theo thời gian](../results/eda/figures/02_time_patterns.png)

### EDA-004 · RQ-02 · Chênh lệch ngày thường/cuối tuần nhỏ hơn chênh lệch giữa giai đoạn

- **Bằng chứng.** Ngày thường: 5.114/74.283 nhãn trên 76.594 đơn (B 6,88%, A 8,28%, phủ 96,98%). Cuối tuần: 1.420/22.187 trên 22.847 (B 6,40%, A 7,54%, phủ 97,11%). Chênh B là 0,48 điểm phần trăm và vẫn cùng chiều ở 2017, 2018. Theo thứ, B cao nhất Thứ 2 (1.168/15.701, 7,44%, phủ 96,94%) và thấp nhất Chủ nhật (724/11.632, 6,22%, phủ 97,26%). Theo giờ, 01 giờ có 85/1.133 nhãn (7,50%, phủ 96,84%), gần 00 giờ (174/2.321, 7,50%, phủ 96,95%). Giờ 04 thấp hơn nhưng chỉ có 203 nhãn/206 đơn.
- **Ý nghĩa và mức bằng chứng.** Xu hướng mô tả, mức chênh nhỏ và giờ khuya có ít đơn hơn. Xem lịch vận hành theo ca như giả thuyết, không mặc định giờ tạo đơn có giá trị với mô hình. TASK 05–06 xác minh múi giờ và lặp trên dữ liệu phát triển. [Bảng thời gian](../results/eda/tables/time_geography_rates.csv) · [Đối chiếu theo năm](../results/eda/tables/feature_group_rates.csv)

### EDA-005 · RQ-01/RQ-03 · Địa lý có sự khác biệt mô tả

- **Bằng chứng.** Trong 10 bang khách hàng có lượng đơn nhiều nhất, RJ có 1.495 trễ B/12.350 nhãn trên 12.852 đơn (12,11%, phủ 96,09%) và SP có 1.820/40.494 trên 41.746 (4,49%, phủ 97,00%). A vẫn cao hơn ở RJ (13,47% so với 5,89%). SP cũng có 1.849/3.095 người bán trong bảng Sellers, đây là số người bán, không phải số đơn.
- **Phân tuyến.** Liên bang B 8,06% (4.970/61.648 trên 63.066 đơn, phủ 97,75%), nội bang B 4,52% (1.563/34.575 trên 35.353, phủ 97,80%). Nhóm hỗn hợp có 1/247, nhóm chưa rõ có 775 đơn và 0 nhãn. A cũng phân biệt liên bang 9,28% với nội bang 6,08%.
- **Ý nghĩa và mức bằng chứng.** Xu hướng mô tả để chọn nhóm cần tìm hiểu vận hành. Thành phần đơn và người bán có thể khác giữa bang; không diễn giải thành hiệu ứng bang, cũng không mặc định dùng bang làm feature. TASK 04–06 xác minh khóa, phân tuyến và kiểm tra ổn định. [Bảng bang và tuyến](../results/eda/tables/time_geography_rates.csv) · [Bảng người bán](../results/eda/tables/seller_state_counts.csv) · [Hình địa lý](../results/eda/figures/03_geography.png)

### EDA-006 · RQ-03 · Nhóm khoảng cách xa có tỷ lệ trễ tạm cao hơn ở cả hai quy tắc

- **Bằng chứng.** Dưới hoặc bằng 100 km: B 797/17.791 trên 18.234 đơn (4,48%, phủ 97,57%); trên 1.000 km: 1.599/15.394 trên 15.797 (10,39%, phủ 97,45%). A tương ứng 6,44% và 11,76%. B tăng qua bốn nhóm có khoảng cách, giữ cùng chiều chênh đầu–cuối ở 2017 (3,90% và 8,66%) và 2018 (4,90% và 12,03%). Khoảng cách ước lượng có ở 98.172/99.441 đơn (98,72%).
- **Ý nghĩa và mức bằng chứng.** Xu hướng mô tả nhất quán trong các phân nhóm đã xét. Có thể dùng để ưu tiên kiểm tra các chặng xa, với giả thuyết cần kiểm chứng độc lập. Khoảng cách lớn nhất dùng median tọa độ ZIP sau sàng lọc, không phải quãng đường vận chuyển và chưa xác minh cutoff. W19–W21 vẫn mở. [Bảng khoảng cách](../results/eda/tables/feature_group_rates.csv)

### EDA-007 · RQ-03 · Quan hệ với phí và số dòng hàng không giống nhau

- **Phí.** B tăng từ 462/10.737 trên 10.985 đơn có phí >0–10 (4,30%, phủ 97,74%) lên 798/9.408 trên 9.674 có phí >40 (8,48%, phủ 97,25%). A cho 6,29% và 9,69%. Phí bằng 0 có 10/336 (2,98%) trên 338 đơn; cần xác minh ý nghĩa số 0 và thời điểm ghi phí.
- **Số dòng hàng.** B giảm từ 6.024/86.835 trên 88.863 đơn một dòng (6,94%, phủ 97,72%) xuống 113/2.243 trên 2.287 đơn từ ba dòng (5,04%, phủ 98,08%). A tương ứng 8,29% và 6,20%. Chưa có căn cứ để nói thêm dòng hàng làm giảm nguy cơ.
- **Mức bằng chứng và bước sau.** Xu hướng đơn biến có thể phản ánh cơ cấu tuyến, người bán hoặc tháng. TASK 04–05 kiểm tra nguyên tắc tổng hợp và thời điểm lập phí, TASK 06 kiểm lại trên dữ liệu phát triển. [Bảng từng yếu tố](../results/eda/tables/feature_group_rates.csv) · [Hình tỷ lệ từng yếu tố](../results/eda/figures/05_factor_rates.png)

### EDA-008 · RQ-03 · Khối lượng và thể tích lệch phải, xu hướng với trễ khác nhau

- **Bằng chứng.** Trong 98.650 đơn có tổng khối lượng và thể tích, khối lượng trung vị 750 g, P95 10.600 g, lệch phải 6,52. Thể tích trung vị 7.260 cm³, P95 64.000 cm³, lệch phải 7,41. B trên 10 kg có 467/5.268 trên 5.414 đơn (8,86%, phủ 97,30%), so với 2.534/38.823 trên 39.706 đơn >0–500 g (6,53%, phủ 97,78%). Các nhóm thể tích dương có tỷ lệ B khoảng 6,50–7,21%, thứ tự không tăng đều.
- **Phân bố theo lớp.** Trung vị khoảng cách B trễ 529,08 km (n=6.489 có khoảng cách) so với 428,05 km (n=89.500) ở B đúng hạn. Phí trung vị 18,23 và 17,06 theo đơn vị nguồn. Hai lớp có trung vị giờ 15 và số dòng hàng 1.
- **Ý nghĩa và mức bằng chứng.** Mô tả đã đối chiếu. Khối lượng cao đáng khảo sát, chưa thấy xu hướng thể tích rõ. Đuôi dài chưa phải lý do loại đơn. TASK 04–05 xác minh giá trị cực trị và đơn vị. [Thống kê đủ bảy biến](../results/eda/tables/numeric_summary.csv) · [Hình phân bố theo lớp](../results/eda/figures/04_feature_distributions.png)

### EDA-009 · RQ-03 · Khoảng cách × phí

- **Bằng chứng.** Có đủ hai đầu vào ở 98,72% đơn. Với phí >10–20, nhóm 0–100 km có 298/6.597 trên 6.769 đơn (B 4,52%, phủ 97,46%); nhóm >1.000 km có 372/3.597 trên 3.690 (B 10,34%, phủ 97,48%). A lần lượt 6,28% và 12,01%. Trong nhóm >1.000 km, các mức phí >10–20, >20–40 và >40 có B xấp xỉ 10,34%, 10,36% và 10,52%.
- **Ý nghĩa và mức bằng chứng.** Xu hướng mô tả trong cùng mức phí, không xem phí cao là nguyên nhân. Mục đích đối chiếu là xem tín hiệu địa lý còn hiện diện khi so nhóm phí gần nhau. TASK 05–06 xác minh feature availability và lặp theo kỳ phát triển. [Ma trận số liệu](../results/eda/tables/combined_rates.csv)

### EDA-010 · RQ-03 · Khoảng cách × số dòng hàng

- **Bằng chứng.** Độ phủ hai đầu vào 98,72%. Trong đơn một dòng hàng, B ở 0–100 km là 727/16.083 trên 16.486 đơn (4,52%, phủ 97,56%); ở >1.000 km là 1.482/14.040 trên 14.416 (10,56%, phủ 97,39%). A tương ứng 6,49% và 11,94%. Ở >1.000 km, nhóm hai dòng B 86/1.023 trên 1.044 đơn (8,41%, phủ 97,99%).
- **Ý nghĩa và mức bằng chứng.** Xu hướng cho đơn một dòng, còn so sánh số dòng trong nhóm xa chịu ảnh hưởng của thành phần hàng và độ phủ. Mục đích là tránh đồng nhất đơn nhiều dòng với đơn xa. TASK 05–06 kiểm tra phương án khoảng cách nhiều người bán và lặp trên split phát triển. [Ma trận số liệu](../results/eda/tables/combined_rates.csv)

### EDA-011 · RQ-02 · Thứ trong tuần × ca giờ

- **Bằng chứng.** Có đủ hai đầu vào trên toàn bộ đơn. Chủ nhật 00–05 có 47/555 nhãn trên 575 đơn (B 8,47%, A 9,91%, phủ 96,52%), trong khi Thứ 4 06–11 có 204/3.630 trên 3.754 (B 5,62%, A 6,67%, phủ 96,70%).
- **Ý nghĩa và mức bằng chứng.** Giả thuyết. Kết quả gộp cuối tuần thấp hơn ngày thường vẫn có ca cuối tuần tỷ lệ cao hơn các ô khác. So sánh nhiều ô và khác biệt số mẫu làm tăng khả năng thấy chênh lệch ngẫu nhiên. Chưa có bằng chứng về ca làm việc hoặc đơn vị vận chuyển. TASK 05–06 có thể dùng đối chiếu thời gian làm giả thuyết. [Ma trận số liệu](../results/eda/tables/combined_rates.csv) · [Hình ba đối chiếu](../results/eda/figures/06_combined_factors.png)

### EDA-012 · RQ-03 · Có phụ thuộc giữa các ứng viên, liên hệ đơn biến với nhãn tạm yếu

- **Bằng chứng.** Spearman giữa khối lượng–thể tích ρ=0,780 trên 98.650 cặp, phí–khoảng cách ρ=0,588 trên 98.172 cặp, số dòng–khối lượng ρ=0,184 trên 98.650 cặp. B với khoảng cách ρ=0,069 trên 95.989 cặp có dữ liệu (A 0,058), B với phí 0,052 trên 96.470 (A 0,044). B với số dòng khoảng −0,020, B với thể tích khoảng 0,010, B với giờ khoảng 0,009. Giá trị gần 0 chỉ mô tả liên hệ đơn điệu trên cặp đầy đủ.
- **Ý nghĩa và mức bằng chứng.** Phụ thuộc giữa ứng viên đáng xem xét khi diễn giải, không chọn hoặc loại biến dựa trên các hệ số toàn kỳ. Không có kiểm định, tác động nhân quả hay tầm quan trọng dựa trên mô hình. TASK 05–06 lặp lại trên Train/Validation thích hợp. [CSV Spearman](../results/eda/tables/spearman.csv) · [Hình tương quan](../results/eda/figures/07_spearman.png)

### EDA-013 · RQ-01/RQ-03 · Thiếu dữ liệu không phân bố đều giữa các nhóm

- **Bằng chứng.** Thiếu ngày giao thực tế 2.965/99.441, gồm 8 đơn `delivered` và 619/625 đơn `canceled`. 775 đơn thiếu item đều nằm ngoài cohort nhãn tạm, gồm 603 `unavailable` và 164 `canceled`. Thiếu ngày giao thực tế chiếm 3,71% năm 2017 và 2,28% năm 2018. Nhóm thiếu khoảng cách có 481 nhãn/1.269 đơn (phủ 37,90%); 45 trễ B/481, không dùng tỷ lệ nhóm này để so ngang với nhóm đủ khoảng cách.
- **Ảnh hưởng giả định.** Đòi đủ cả bảy ứng viên và nhãn tạm giữ 95.973/96.470 đơn có nhãn, thiếu 497 đơn có nhãn. Nhóm 497 này có 45 trễ B (9,05%). Đây là mô phỏng độ phủ, chưa thực hiện việc loại mẫu. TASK 04–05 cần đối chiếu trạng thái, thời gian và rủi ro selection bias trước khi xử lý. [Bảng chất lượng và độ phủ](../results/eda/tables/quality_by_group.csv)

### EDA-014 · RQ-03 · Cờ kỹ thuật và đuôi phân bố cần quy tắc riêng

- **Bằng chứng.** Tiền tố ZIP không khớp nguồn địa lý ở 278 đơn phía khách và 220 đơn có ít nhất một phía người bán. Hộp sàng lọc loại 31 dòng địa lý trong phép tạo tọa độ **tạm**, thuộc 20 ZIP. Có 51 đơn liên quan ít nhất một ZIP có điểm bị cờ. Dữ liệu gốc giữ nguyên. Có 339 đơn chứa ít nhất một item phí bằng 0, 338 đơn tổng phí bằng 0; 6 đơn có item khối lượng bằng 0, 16 đơn có item thiếu khối lượng và 16 đơn có item thiếu kích thước. Trong 98.650 đơn có khối lượng, 13.804 là ứng viên phía cao theo 1,5 IQR; ở số dòng, IQR bằng 0 làm mọi đơn nhiều dòng bị gắn cờ (9.803 đơn).
- **Ý nghĩa và mức bằng chứng.** Đã đếm cờ độc lập với việc xử lý. Không áp dụng quy tắc loại tự động. Việc dùng ‘ít nhất một người bán không khớp’ giải thích vì sao 220 lớn hơn 216 đơn mất nếu giữ các cặp bán có thể ghép ở TASK 02. TASK 04–05 kiểm tra các cờ, độ nhạy tọa độ đại diện và điều kiện xử lý thiếu/0. [Bảng chất lượng](../results/eda/tables/quality_by_group.csv) · [Bảng audit ghép](../results/eda/tables/join_audit.csv)

## Mất cân bằng lớp và giới hạn sử dụng

Toàn kỳ có 8,11% sự kiện theo A và 6,77% theo B, tỷ lệ lớp lớn/nhỏ lần lượt 11,33:1 và 13,76:1. Độ lệch này thay đổi theo tháng ở cả hai quy tắc. Điểm Accuracy có thể cao ngay cả khi không phát hiện được lớp trễ vì phần lớn đơn đúng/sớm hạn. TASK 03 chỉ mô tả tỷ lệ lớp và không huấn luyện baseline. Theo DEC-008, Average Precision dùng độ chính xác qua các mức recall để đánh giá xếp hạng của lớp trễ. Precision cho biết trong các đơn bị cảnh báo có bao nhiêu trễ, Recall đo mức bao phủ trong các đơn trễ, và F1 tóm tắt đánh đổi giữa hai chỉ số. False Positive làm phát sinh theo dõi không cần thiết; False Negative bỏ sót đơn trễ cần ưu tiên. TASK 06–09 xác định giao thức và tiêu chí, không suy ra ngưỡng từ EDA toàn kỳ. [Định nghĩa Average Precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html) · [Tổng quan lớp theo A/B](../results/eda/tables/overview_rules.csv)

Dữ liệu chỉ phản ánh lịch sử Olist, nhãn tạm có thể thay đổi khi TASK 04 chốt và việc lọc đơn có kết quả có thể làm lệch mẫu. Khoảng cách là xấp xỉ đường chim bay, dựa trên ZIP và median tạm, chưa xác minh cutoff cho năm ứng viên. Khác biệt theo năm/tháng không chứng minh ổn định trong tương lai. Các bảng và hình ở đây là bằng chứng mô tả cho RQ-01–03. [Đề xuất tiền xử lý](preprocessing_proposals.md)
