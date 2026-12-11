# Báo cáo TASK 13 — Ablation Study & What-if Analysis

**TASK 12 — CLOSED_LOCAL. TASK 13 — APPROVED → CLOSED_LOCAL. SELECTION — LOCKED. TEST — EVALUATED_LOCKED. QUYỀN HẬU KIỂM DEC-066 — CLOSED.** Sinh viên đã nghiệm thu và giao TASK 14. Khi đóng TASK 13, xác minh lại SHA-256 của 18 artifact và tái sử dụng bằng chứng kiểm thử. Cleanup xóa 0 tệp. [Hồ sơ đóng TASK 13](approval.json)

## 1. Nghiệm thu và phạm vi

Sinh viên nghiệm thu TASK 12 và phê duyệt AB-01–AB-05 cùng What-if trên development. TASK 12 đã đóng local sau khi xác minh 45 mục trong Analysis Manifest, 28 tệp EXP-10 và SHA-256 của snapshot hậu kiểm. Tái sử dụng bằng chứng kiểm thử 5/5 và 9/9. Cleanup giữ toàn bộ bằng chứng, xóa 0 tệp. DEC-067 ghi nhận thiết kế đã duyệt và giải quyết W15. [Hồ sơ đóng TASK 12](../task_12/approval.json) · [Decision Log](../../decisions/DECISION_LOG.md)

EXP-06 và EXP-08 dùng 64.429 đơn Effective Train và 12.541 đơn Effective Validation với 537 đơn trễ. Loader chỉ phân tích prefix development đã xác minh. Cấu hình dùng LR-B-before với `liblinear`, L2, C=1,0, tối đa 1.000 vòng lặp, class weight `None` và seed 42. Median imputation và StandardScaler dùng quy tắc Logistic Regression đã khóa. `is_weekend_order` giữ thang gốc. Nhóm thời gian gồm giờ đặt và cờ cuối tuần. Nhóm vận chuyển gồm khoảng cách và phí. Nhóm hàng hóa gồm số dòng mặt hàng, trọng lượng và thể tích. [Cấu hình thực nghiệm](../../../results/ablation/protocol.json)

## 2. EXP-06 — Ablation Study

Giả thuyết là loại nhóm vận chuyển làm giảm AP nhiều nhất trên Effective Validation. AB-01 và AB-05 tái sử dụng LR-B-before và LR-A-before sau khi xác minh membership, hợp đồng preprocessing, hyperparameter, seed, class weight, SHA-256, score đã lưu và ngưỡng. AB-02–AB-04 mỗi cấu hình fit đúng một lần trên Effective Train với preprocessing riêng. Các pipeline ablation mới được lưu riêng.

| Cấu hình | Số biến | AP | Δ AP so với AB-01 | ROC-AUC | Brier |
| --- | ---: | ---: | ---: | ---: | ---: |
| AB-01 · Full Set B | 7 | 0,075349 | 0,000000 | 0,629253 | 0,041108 |
| AB-02 · Bỏ thời gian | 5 | 0,074686 | −0,000663 | 0,628181 | 0,041118 |
| AB-03 · Bỏ vận chuyển | 5 | 0,045000 | −0,030349 | 0,526090 | 0,041632 |
| AB-04 · Bỏ hàng hóa | 4 | 0,074399 | −0,000950 | 0,628782 | 0,041134 |
| AB-05 · Chỉ thời gian | 2 | 0,046211 | −0,029138 | 0,532670 | 0,041619 |

| Cấu hình | Max F1 Development · ngưỡng | Precision | Recall | F1 | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AB-01 | 0,079232 | 0,1022 | 0,3277 | 0,1558 | 10.458 | 1.546 | 361 | 176 |
| AB-02 | 0,085602 | 0,1081 | 0,2607 | 0,1528 | 10.849 | 1.155 | 397 | 140 |
| AB-03 | 0,067121 | 0,0481 | 0,6555 | 0,0897 | 5.044 | 6.960 | 185 | 352 |
| AB-04 | 0,082521 | 0,1083 | 0,2886 | 0,1575 | 10.728 | 1.276 | 382 | 155 |
| AB-05 | 0,068217 | 0,0473 | 0,6760 | 0,0884 | 4.690 | 7.314 | 174 | 363 |

Ở ngưỡng **0,5**, cả năm cấu hình đều có TN=12.004, FP=0, FN=537, TP=0. Recall và F1 bằng 0. Precision được lưu bằng 0 kèm cờ không xác định do không có dự báo dương. AP, ROC-AUC và Brier dùng score liên tục nên giữ nguyên giữa hai bảng ngưỡng. Max F1 Development dùng chung quy tắc phá hòa đã khóa và chỉ là ngưỡng so sánh của thí nghiệm. [Metric cả hai ngưỡng](../../../results/ablation/tables/metrics.csv) · [Bảng Δ AP](../../../results/ablation/tables/delta_ap.csv) · [Biểu đồ Δ AP](../../../results/ablation/figures/delta_ap.png)

Bỏ nhóm vận chuyển làm AP giảm **0,03035**, tương đương **40,28%** AP của Full B. Bỏ thời gian hoặc hàng hóa làm AP giảm dưới **0,001** trong cấu hình này. Các mức chênh lệch đo trên cùng cohort với mô hình fit lại ở từng tập biến. Chúng không cộng thành một phép phân rã đóng góp độc lập. AB-04 đạt F1 cao hơn nhẹ tại ngưỡng riêng dù AP thấp hơn AB-01. Selection vẫn theo giao thức đã khóa.

## 3. EXP-08 — What-if Analysis

Chọn **400 anchor** từ Effective Validation có đầy đủ giá trị và nằm trong miền P01–P99 của các biến định lượng quan sát trên Effective Train. Lấy mẫu bằng seed 42, không dùng nhãn để chọn anchor hay donor. Mỗi thay đổi vật lý lấy giá trị từ một đơn Train phù hợp. Khi thay riêng khoảng cách, yêu cầu cùng phí, cùng số dòng và cùng bin tứ phân vị trọng lượng/thể tích. Khi thay riêng phí, yêu cầu cùng ngữ cảnh giỏ hàng và khoảng cách chênh tối đa 5 km hoặc 10%, lấy mức lớn hơn. Khi thay cả hai biến vận chuyển, dùng nguyên cặp quan sát từ cùng ngữ cảnh. Với các biến vận chuyển, ưu tiên giá trị gần P25 khi giảm hoặc P75 khi tăng, có mức thay đổi tối thiểu 25 km hoặc 1 BRL. Kịch bản giỏ hàng chuyển cùng lúc số dòng, trọng lượng, thể tích và phí theo tuple quan sát có khoảng cách phù hợp, ưu tiên bước thay đổi số dòng nhỏ nhất. Kịch bản lịch đổi giờ sang 9h/19h trong cùng ngày hoặc dịch giữa thứ Hai và thứ Bảy cùng tuần, tính lại cờ cuối tuần từ timestamp và kiểm tra cặp giờ/cuối tuần đã quan sát. Bỏ qua tổ hợp không có donor phù hợp. [Miền giá trị Train](../../../results/ablation/tables/what_if_train_bounds.csv) · [Mức thay đổi đầu vào](../../../results/ablation/tables/what_if_input_changes.csv)

| Kịch bản | Số cặp giảm | Median Δ score khi giảm (điểm %) | Số cặp tăng | Median Δ score khi tăng (điểm %) |
| --- | ---: | ---: | ---: | ---: |
| Khoảng cách | 143 | −0,457 | 180 | +0,465 |
| Phí vận chuyển | 358 | −0,084 | 383 | +0,102 |
| Khoảng cách và phí | 347 | −0,626 | 390 | +0,977 |
| Số dòng trong giỏ, đổi kèm trọng lượng/thể tích/phí | 34 | +0,633 | 396 | −0,528 |
| Giờ đặt | 343 | −0,224 | 282 | +0,195 |
| Cờ cuối tuần | 83 | +0,583 | 317 | −0,582 |

Trong các cặp khả thi, tăng riêng khoảng cách có median **+221,70 km**, tăng riêng phí có median **+5,32 BRL**. Cả hai hướng tăng đều làm score tăng ở 100% các cặp tương ứng. Khi tăng cả khoảng cách và phí, median Δ score là **+0,977 điểm phần trăm**, với P10–P90 **+0,215 đến +1,774 điểm phần trăm**. Hai hướng khoảng cách mỗi hướng chỉ ghép được 36–45% anchor do điều kiện cùng phí. Hướng giảm số dòng chỉ có 34 cặp, nên đặc biệt nhạy với nhóm có donor phù hợp. [Tổng hợp 3.256 cặp What-if](../../../results/ablation/tables/what_if_summary.csv) · [Biểu đồ thay đổi score](../../../results/ablation/figures/what_if_score_changes.png)

## 4. Đối chiếu với TASK 12 và giới hạn

Nhóm vận chuyển có đóng góp lớn nhất vào AP trên development và score LR-B-before tăng khi tăng khoảng cách hoặc phí trong các tổ hợp thử. TASK 12 quan sát thấy liên hệ của hai biến với nhãn trễ đảo chiều vào phần Test tháng 8/2018. LR-B-before bỏ sót **257/260** đơn trễ ở nhóm khoảng cách ≤207,20 km và **214/214** ở nhóm phí ≤13,93 BRL trong tháng đó. Hai kết quả phù hợp với giả thuyết mô hình giữ cách xếp hạng học từ development khi quan hệ quan sát theo thời gian đã đổi. Ablation chỉ đo trên development nên chưa ước lượng được phần đóng góp của từng biến vào suy giảm Test hoặc hiệu suất trên Test của các cấu hình ablation. [Báo cáo TASK 12](../task_12/TASK_12_REPORT.md)

What-if mô tả phản ứng của score trong các tổ hợp được hỗ trợ bởi dữ liệu và tiêu chí ghép nêu trên. Ngữ cảnh giỏ hàng tương đồng vẫn có thể khác tuyến, người bán hoặc điều khoản phí thực tế. Khoảng P10–P90 mô tả các cặp ghép được. Mô hình chưa calibration, nên chênh lệch score chưa thể đọc như thay đổi xác suất giao trễ thực tế hay hiệu quả can thiệp. Trạng thái khả dụng của Set B tại thời điểm đặt giữ nguyên 2 CONFIRMED, 3 ASSUMED và 2 UNKNOWN.

## 5. Xác minh và bàn giao

Kiểm tra tích hợp đã đối chiếu **18 tệp manifest**, **5 cấu hình**, **10 dòng metric**, **3.256 cặp What-if**, median imputation trên Effective Train, membership và score trên Effective Validation. Xác minh khóa Test, Selection, ngưỡng chính thức và hồ sơ DEC-066 bằng metadata. Các dự báo cấp đơn, chi tiết từng cặp What-if và pipeline nhị phân được giữ local. Các CSV tổng hợp, hai PNG, cấu hình và nhật ký thực nghiệm nằm trong `results/ablation/`. Working tree giữ các thay đổi local theo DEC-030–DEC-032, index trống. [Kiểm tra tích hợp](../../../tests/verify_ablation.py) · [Manifest TASK 13](../../../results/ablation/manifest.json) · [Nhật ký EXP-06 và EXP-08](../../../results/ablation/experiment_log.json)
