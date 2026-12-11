# Báo cáo TASK 12 — Error & Sensitivity Analysis

**TASK 11 — CLOSED_LOCAL. TASK 12 — APPROVED → CLOSED_LOCAL. DEC-066 — LOCKED. SELECTION — LOCKED. TEST — EVALUATED_LOCKED. QUYỀN HẬU KIỂM — ĐÃ ĐÓNG.** EA-01–EA-06 đã hoàn thành. Main Model là **LR-B-before**, đối chứng là **LR-A-before**. [Hồ sơ đóng TASK 12](approval.json)

## 1. Nghiệm thu và phạm vi dữ liệu

Sinh viên nghiệm thu TASK 11, giữ nguyên kết quả EXP-10 và duyệt EA-01–EA-06. Đối chiếu SHA-256 của 28 tệp kết quả, Final Selection Manifest và trạng thái Test; tái sử dụng bằng chứng kiểm thử TASK 11. Cleanup đóng TASK xóa 0 tệp. [Nghiệm thu TASK 11](../task_11/approval.json) · [Result Manifest](../../../results/final_test/result_manifest.json)

EA-02–EA-04 ghép cohort và dự báo đã lưu với snapshot hậu kiểm DEC-066. Sinh viên phê duyệt ngoại lệ sau khi biết kết quả Test. Kiểm tra danh mục EXP-10 xác nhận phương án A thiếu snapshot có provenance hợp lệ, nên thực hiện B một lượt trên Feature Dataset đã khóa. Đối chiếu SHA-256 của nguồn, membership và toàn bộ 14.471 ID duy nhất, rồi ghép 1:1. Sáu cột được duyệt gồm `order_id`, `seller_customer_distance_km`, `freight_value`, `item_count`, `order_weight_g` và `order_volume_cm3`. Nhãn, thời điểm và dự báo đến từ EXP-10. Snapshot cấp đơn được Git ignore và chỉ lưu local. Development đến từ prefix đã xác minh, gồm 64.429 Effective Train và 12.541 Effective Validation. Cờ chronology và proxy giao thực tế trong EA-05 chỉ dùng trên development. [Ủy quyền](../../../results/error_analysis/diagnostic_access/authorization.json) · [Nhật ký hậu kiểm](../../../results/error_analysis/diagnostic_access/access_log.json) · [Manifest snapshot](../../../results/error_analysis/diagnostic_access/snapshot_manifest.json)

## 2. EA-01 — Phân tích lỗi

| Cấu hình | TN | FP | FN | TP | FNR | FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LR-B-before | 11.665 | 2.186 | 524 | 96 | 84,52% | 15,78% |
| LR-A-before | 5.506 | 8.345 | 200 | 420 | 32,26% | 60,25% |

Trong 524 FN của Main Model, đối chứng phát hiện **358** và cả hai bỏ sót **166**. Trong 2.186 FP của Main Model, đối chứng dự báo đúng **740** và cả hai cảnh báo nhầm **1.446**. Các số này dùng ngưỡng chính thức, lần lượt 0,07923154557075505 và 0,0682172411590179. [Bảng lỗi](../../../results/error_analysis/tables/official_error_counts.csv) · [Lỗi trùng và lỗi riêng](../../../results/error_analysis/tables/error_overlap.csv)

Tháng 8 có **372/524 FN** của Main Model, chiếm **71,0%**, và tập trung **393/620 đơn trễ**, chiếm 63,4% số đơn trễ Test. Trong nhóm này Main Model bỏ sót 94,66% đơn trễ, so với 30,53% ở đối chứng. Tháng 7 phát sinh **1.058/2.186 FP** của Main Model. Khác biệt số đơn và số nhãn dương được ghi cạnh tỷ lệ để tránh đánh đồng số lỗi với rủi ro của từng nhóm. [So sánh theo tháng](../../../results/error_analysis/figures/01_monthly_error.png)

Hai ví dụ ẩn ID được chọn theo khoảng cách đến ngưỡng trong từng loại lỗi. Một đơn trễ tháng 8 lúc 17 giờ có score Main **0,0305**, đối chứng **0,0702**, nên chỉ Main bỏ sót. Một đơn đúng hạn tháng 7 lúc 10 giờ có score Main **0,2192**, đối chứng **0,0679**, nên chỉ Main cảnh báo nhầm. Đây là minh họa lỗi có biên lớn. [Bốn trường hợp theo loại lỗi](../../../results/error_analysis/tables/illustrative_errors.csv)

## 3. EA-02 — Data Drift

Dùng các mức giờ và weekend quan sát trong Train, cùng tứ phân vị Train cho biến định lượng. Giá trị trùng tại các mốc được gộp. Missing có bin riêng. PSI dùng cùng bin giữa các tập với cộng 0,5 vào số đếm mỗi bin để xử lý bin trống. KS dùng phần quan sát có giá trị và được báo theo thống kê mô tả. Bảng CSV lưu tỷ lệ thiếu, median, P05/P25/P75/P95 và số mẫu từng bin. [Bin Train](../../../results/error_analysis/tables/train_bins.csv) · [Phân bố](../../../results/error_analysis/tables/feature_profile.csv) · [PSI và KS](../../../results/error_analysis/tables/feature_drift.csv)

- **Trong development**, phí vận chuyển có PSI Train–Validation **0,1085** và KS **0,1307**, lớn nhất trong bảy biến quan sát; median tăng từ 16,60 lên 18,23 BRL. Median khoảng cách giảm từ **444,01 xuống 380,15 km**, tỷ lệ thiếu từ **1,21% xuống 1,00%** và PSI **0,0214**. Số dòng, trọng lượng và thể tích có bảng phân vị và tỷ lệ thiếu riêng.
- **Train–Test**, PSI của giờ **0,00533** và weekend **0,00020** theo timestamp đã lưu. Bảng dưới trình bày phần bổ sung cho năm biến Set B với cùng bin Train. Trên Test, khoảng cách thiếu **176/14.471** (1,22%), trọng lượng thiếu **6/14.471** (0,04%), ba biến còn lại đủ giá trị. [Phân vị và tỷ lệ thiếu](../../../results/error_analysis/tables/dec066_feature_profile.csv) · [Phân bố theo bin](../../../results/error_analysis/tables/dec066_feature_bin_distribution.csv)

| Đặc trưng | PSI Validation → Test | KS Validation → Test | PSI Validation → tháng 8 | KS Validation → tháng 8 |
| --- | ---: | ---: | ---: | ---: |
| Khoảng cách | 0,00524 | 0,02978 | 0,00575 | 0,03873 |
| Phí vận chuyển | 0,02579 | 0,09873 | 0,00647 | 0,06099 |
| Số dòng mặt hàng | 0,00363 | 0,01811 | 0,00468 | 0,02044 |
| Trọng lượng | 0,01262 | 0,04708 | 0,02000 | 0,06332 |
| Thể tích | 0,00439 | 0,03823 | 0,00747 | 0,04461 |

Phí có PSI và KS lớn nhất từ Validation đến toàn Test trong năm biến. Sang tháng 8, trọng lượng có PSI lớn nhất, median giảm từ 713 xuống 600 g. So với phần Test trước tháng 8, PSI tháng 8 của khoảng cách và phí lần lượt là 0,02499 và 0,02345. Các dịch chuyển phân bố quan sát được có quy mô nhỏ theo bin đã dùng. [PSI và KS đầy đủ](../../../results/error_analysis/tables/dec066_feature_drift.csv) · [Biểu đồ drift](../../../results/error_analysis/figures/dec066_drift.png)

## 4. EA-03 — Relationship Shift

So sánh tỷ lệ trễ theo bin nguyên trạng và tỷ lệ lệch khỏi prevalence từng tập, kèm số mẫu, số trễ và Spearman trên phần quan sát có giá trị. Trong development, liên hệ của khoảng cách với trễ tăng từ **0,0683 lên 0,0935**, phí giảm từ **0,0661 xuống 0,0470**, thể tích đổi từ **+0,0163 sang −0,0106**. Quan hệ đơn biến với thể tích có độ lớn nhỏ ở cả hai tập. Giờ có liên hệ đơn điệu yếu và cùng chiều ở ba giai đoạn. Weekend cùng chiều âm, từ **−0,0092** ở Validation đến **−0,0327** ở Test. Không diễn giải giờ như chu kỳ tuyến tính. [Tỷ lệ trễ theo bin](../../../results/error_analysis/tables/relationship_by_bin.csv) · [Spearman theo kỳ](../../../results/error_analysis/tables/relationship_direction.csv)

**Bằng chứng trực tiếp về suy giảm** là khoảng cách score trung bình giữa đơn trễ và đúng hạn của Main Model đảo từ **+0,00919** ở Validation thành **−0,00192** ở Test. ROC-AUC giảm từ **0,62925** xuống **0,43402**. AP giảm từ **0,075349 xuống 0,038755**, tương đương **48,57%**, còn prevalence gần như giữ nguyên **4,2820% → 4,2844%**. Sai lệch theo tháng cũng rõ: ROC-AUC Main Model **0,71668** trong phần tháng 6 có 19 đơn trễ, **0,55627** tháng 7 và **0,36423** trong phần tháng 8. Tháng 6 và tháng 8 là các cửa sổ không trọn tháng. [Bảng phân tách score](../../../results/error_analysis/tables/score_separation.csv) · [Biểu đồ score](../../../results/error_analysis/figures/03_score_separation.png)

| Spearman với nhãn trễ | Effective Train | Effective Validation | Toàn Test | Test trước tháng 8 | Test tháng 8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Khoảng cách | +0,0683 | +0,0935 | −0,0827 | +0,0172 | −0,1617 |
| Phí vận chuyển | +0,0661 | +0,0470 | −0,0680 | +0,0107 | −0,1300 |
| Số dòng mặt hàng | −0,0131 | −0,0218 | −0,0245 | −0,0286 | −0,0208 |
| Trọng lượng | +0,0197 | +0,0050 | +0,0015 | −0,0013 | +0,0072 |
| Thể tích | +0,0163 | −0,0106 | −0,0082 | −0,0148 | −0,0017 |

Khoảng cách và phí đổi chiều rõ nhất trong tháng 8. Ở bin khoảng cách ≤207,20 km, tỷ lệ trễ tăng từ **2,62%** (100/3.810) trong Validation lên **12,27%** (260/2.119) vào tháng 8. Bin xa nhất giảm từ **7,92%** xuống **2,45%**. Với phí ≤13,93 BRL, tỷ lệ trễ tăng từ **3,19%** lên **11,71%**, trong khi bin cao nhất giảm từ **5,12%** xuống **3,45%**. Prevalence tháng 8 là **6,19%**, nên sự đảo chiều giữa các bin vẫn thấy khi xét chênh lệch so với tỷ lệ trễ chung. Ba đặc trưng còn lại có Spearman tháng 8 với độ lớn dưới 0,021. [Tỷ lệ trễ theo bin](../../../results/error_analysis/tables/dec066_relationship_by_bin.csv) · [Spearman theo giai đoạn](../../../results/error_analysis/tables/dec066_relationship_direction.csv) · [Chi tiết từng tháng](../../../results/error_analysis/tables/dec066_monthly_relationship_by_bin.csv) · [Biểu đồ liên hệ](../../../results/error_analysis/figures/dec066_relationship_shift.png)

Thay đổi phân bố đầu vào (EA-02) và thay đổi liên hệ đơn biến với nhãn (EA-03) là hai kết quả mô tả riêng. Sự đổi chiều ở khoảng cách và phí phù hợp với giả thuyết rằng các mẫu từng ít trễ trong development được Main Model xếp hạng rủi ro quá thấp vào tháng 8. Phân tích đơn biến có thể chịu ảnh hưởng của thành phần đơn hàng, tương quan giữa biến hoặc các yếu tố theo tháng. Cần thêm bằng chứng để xác nhận Concept Drift theo phân bố điều kiện, phần đóng góp của từng biến hay quan hệ nhân quả. Việc có giá trị trong snapshot hậu kiểm chỉ xác nhận giá trị tồn tại trong dữ liệu hồi cứu. Set B giữ 2 CONFIRMED, 3 ASSUMED và 2 UNKNOWN tại thời điểm đặt. EDA toàn kỳ đã có trước đánh giá, Label Availability dùng proxy và mô hình chưa được calibration.

## 5. EA-04 — Hiệu suất theo nhóm

| Tháng Test | Số đơn | Trễ | AP Main | AP đối chứng | FN Main | FN đối chứng | FP Main | FP đối chứng |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2018-06 | 1.964 | 19 | 0,02337 | 0,01118 | 11 | 8 | 296 | 1.171 |
| 2018-07 | 6.156 | 208 | 0,04622 | 0,03711 | 141 | 72 | 1.058 | 3.598 |
| 2018-08 | 6.351 | 393 | 0,04589 | 0,07323 | 372 | 120 | 832 | 3.576 |

Ở 21 giờ, Main bỏ sót **41/46** đơn trễ trên 925 đơn. Ở 03 giờ, bỏ sót **4/4** nhưng chỉ có bốn đơn trễ trên 35 đơn nên diễn giải thận trọng. Trong 3.294 đơn cuối tuần có 101 đơn trễ, Main bỏ sót khoảng **86,14%**, đối chứng bỏ sót **100%** ở ngưỡng khóa. Score đối chứng cuối tuần vẫn có AP **0,03153**, dù ngưỡng chính thức không phát cảnh báo dương trong nhóm này. [Bảng nhóm trên Test](../../../results/error_analysis/tables/test_subgroup_metrics.csv)

Bảng hậu kiểm ghi kích thước mẫu, prevalence, AP, ROC-AUC, Precision, Recall, F1, Accuracy, Brier và confusion counts cho đủ năm đặc trưng theo bin Train, trên toàn Test và từng tháng. Nhóm dưới 30 mẫu hoặc chỉ có một lớp được gắn cờ. AP và ROC-AUC để trống ở nhóm một lớp, Precision bằng 0 kèm cờ nếu nhóm không có dự báo dương. [Bảng nhóm development](../../../results/error_analysis/tables/development_subgroup_metrics.csv) · [Bảng nhóm Test hậu kiểm](../../../results/error_analysis/tables/dec066_subgroups_test.csv)

| Nhóm tháng 8 | Số đơn trễ | FN LR-B | FN LR-A | Recall LR-B | Recall LR-A |
| --- | ---: | ---: | ---: | ---: | ---: |
| Toàn bộ tháng 8 | 393 | 372 | 120 | 5,34% | 69,47% |
| Khoảng cách ≤207,20 km | 260 | 257 | 80 | 1,15% | 69,23% |
| Phí ≤13,93 BRL | 214 | 214 | 68 | 0,00% | 68,22% |

Hai nhóm khoảng cách và phí có thể chứa cùng đơn hàng, nên không cộng số FN giữa chúng. Recall rất thấp của LR-B ở cả hai nhóm đi cùng mức tăng tỷ lệ trễ trong EA-03. Bằng chứng này giúp giải thích nơi suy giảm tập trung. Recall còn phụ thuộc ngưỡng đã khóa. AP giảm **48,57%** trong khi ROC-AUC giảm và khoảng cách score đảo chiều, cho thấy cả chất lượng xếp hạng giảm. [Biểu đồ Recall tháng 8](../../../results/error_analysis/figures/dec066_august_recall.png)

## 6. EA-05 — Độ nhạy trên development

- **Threshold.** Trên Effective Validation, giảm ngưỡng giả định LR-B xuống 80% ngưỡng khóa làm Recall tăng **32,77% → 63,69%**, đồng thời FP tăng **1.546 → 5.354** và F1 giảm **0,15582 → 0,10974**. Tăng lên 120% làm Recall giảm **18,06%** và FP còn **824**. AP giữ nguyên vì vector score giữ nguyên. Dùng các ngưỡng giả định này riêng trên development. [Kịch bản threshold](../../../results/sensitivity/tables/threshold_development.csv) · [Biểu đồ](../../../results/sensitivity/figures/01_threshold_development.png)
- **Hyperparameter.** Ghép các trial CV hoàn thành đủ bốn fold, cùng thuật toán, Set và weight, chỉ thay một tham số giữa hai tổ hợp liền nhau trong bằng chứng đã lưu. Có **57 cặp** gồm LR 32, DT 12 và RF 13. Ví dụ, các cặp thay `C` có Δ Mean CV AP từ **−0,000378 đến +0,003594**. LightGBM có bảng khoảng AP của tổ hợp đã chạy, không có cặp khớp một tham số để tách ảnh hưởng. [Cặp CV](../../../results/sensitivity/tables/hyperparameter_matched_cv.csv) · [Khoảng Mean CV AP](../../../results/sensitivity/tables/hyperparameter_cv_range.csv)
- **Class weight.** Dùng lại 93 cặp CV cùng hyperparameters, Balanced tăng Mean AP ở 69 cặp, giảm 23 và bằng 1. So sánh Holdout dùng các ứng viên đã tune riêng theo chế độ, nên có thể phản ánh cả hyperparameters. [CV ghép cặp](../../../results/sensitivity/tables/class_weight_paired_cv.csv) · [Validation](../../../results/sensitivity/tables/class_weight_validation.csv)
- **Label availability và purge.** Proxy delay 0/1/3/7 ngày giữ lần lượt **12.541/12.222/11.540/10.882** đơn Effective Validation. Với chính score LR-B đã lưu, AP ở delay 7 là **0,07196** so với **0,07535** ở delay 0. Audit purge quan sát 903/3.100 đơn Train bị purge giao trễ. Những thay đổi này thuộc thành phần cohort và nhãn quan sát được. [Audit purge](../../../results/sensitivity/tables/development_purge.csv) · [Thành viên theo delay](../../../results/sensitivity/tables/label_delay_membership.csv) · [Score cố định theo delay](../../../results/sensitivity/tables/label_delay_fixed_scores.csv)
- **Chronology.** Bỏ cờ trung gian trong đối chứng development loại 144 đơn Train và 486 đơn Validation. AP LR-B trên Validation còn lại là **0,07702**. Kịch bản dùng score và threshold đã lưu, chỉ đổi mẫu được tổng hợp. [Đối chứng chronology](../../../results/sensitivity/tables/development_chronology.csv)

## 7. EA-06 — Chi phí giả định

Chi phí = **FP × 1 + FN × r**, với một đơn vị là chi phí giả định của một cảnh báo nhầm, `r` là chi phí tương đối của một FN. Áp dụng sáu tỷ số **0,5, 1, 2, 5, 10, 20** cho confusion counts Test ở ngưỡng khóa. Chưa có định giá nghiệp vụ, chi phí TP/TN hoặc tác động thực của can thiệp.

| r | Baseline | LR-A-before | LR-B-before |
| ---: | ---: | ---: | ---: |
| 0,5 | 310 | 8.445 | 2.448 |
| 1 | 620 | 8.545 | 2.710 |
| 2 | 1.240 | 8.745 | 3.234 |
| 5 | 3.100 | 9.345 | 4.806 |
| 10 | 6.200 | 10.345 | 7.426 |
| 20 | 12.400 | 12.345 | 12.666 |

Ở tỷ số 20, đối chứng có chi phí giả định thấp nhất trong ba cấu hình khóa. Ở các tỷ số từ 0,5 đến 10 trong bảng, Baseline có chi phí giả định thấp nhất dù bỏ sót mọi đơn trễ. Kết quả minh họa độ nhạy theo giả định, giữ nguyên mô hình và ngưỡng chính thức. [Bảng chi phí và chi phí trên 1.000 đơn](../../../results/sensitivity/tables/business_cost.csv) · [Biểu đồ](../../../results/sensitivity/figures/02_business_cost.png)

## 8. Kiểm thử, toàn vẹn và bàn giao

EA-02–EA-04 đã hoàn thành và danh sách mục BLOCKED trống. Các tệp hậu kiểm mang tiền tố `dec066_`. Các bảng giai đoạn trước DEC-066 được giữ làm bằng chứng gốc. Bằng chứng EA-01, EA-05 và EA-06 được tái sử dụng. Cleanup không phát hiện tệp cần xóa. [Analysis Manifest](../../../results/error_analysis/analysis_manifest.json)

Sinh viên đã nghiệm thu TASK 12 và cho phép triển khai ablation nhóm thời gian, vận chuyển và hàng hóa cùng What-if trên development theo DEC-058. Khi đóng TASK 12, đã đối chiếu 45 mục trong Analysis Manifest, 28 tệp EXP-10 và hash snapshot local. Cleanup giữ toàn bộ bằng chứng, xóa 0 tệp. [Hồ sơ đóng TASK 12](approval.json)

Tái sử dụng **5/5** kiểm thử trước đó. **9/9** kiểm thử bổ sung xác minh phép chiếu, từ chối sai hash, sai hoặc thiếu ID và cột, từ chối lượt thứ hai, giữ thứ tự, nhãn và dự báo khi ghép. Tổng TN/FP/FN/TP, số đơn và số đơn trễ theo mỗi chiều khớp cohort EXP-10 trên toàn Test và từng tháng. SHA-256 của 28 tệp EXP-10, Final Selection Manifest và Result Manifest đã được đối chiếu. Có một phiên EXP-10 chính thức và một lượt DEC-066 đã đóng. Snapshot cấp đơn được Git ignore. Git nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`, index trống. [Kiểm thử gốc](../../../tests/test_post_test_analysis.py) · [Kiểm thử hậu kiểm](../../../tests/test_diagnostic_access.py) · [Manifest hậu kiểm](../../../results/error_analysis/diagnostic_access/snapshot_manifest.json)
