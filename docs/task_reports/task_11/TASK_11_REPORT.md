# Báo cáo TASK 11 — Final Test Evaluation

**TASK 10 — CLOSED_LOCAL. TASK 11 — CLOSED_LOCAL sau PASS — APPROVED. SELECTION — LOCKED. TEST — đã đánh giá và khóa truy cập lại.** EXP-10 hoàn thành **9/9 cấu hình trên cùng 14.471 đơn**. Mô hình chính LR-B-before đạt AP **0,038755**, thấp hơn Baseline **0,042844** và đối chứng LR-A-before **0,049302**. [Kết quả đầy đủ](../../../results/final_test/tables/test_metrics.csv)

## 1. Nghiệm thu, phạm vi và khóa phiên

Sinh viên nghiệm thu TASK 10 và phê duyệt đúng một phiên EXP-10 theo DEC-059. Đóng TASK 10 local sau khi đối chiếu manifest và artifact. Tái sử dụng **26/26 và 3/3 kiểm thử** đã đạt cùng sáu kịch bản near-tie. Giữ SHA-256 của Final Selection Manifest `04d66d951d71f26843e9d98fc50bf5ef8bafc8e75e177288ede9ff964d6a2ab6`. Quyền mở được lưu riêng để giữ manifest nguyên byte. [Báo cáo TASK 10](../task_10/TASK_10_REPORT.md) · [Hồ sơ cấp quyền](../../../results/final_test/authorization.json) · [Final Selection Manifest](../../../model_selection_manifest.json)

Test Guard ghi một lượt claim lúc **15:02:44 ICT ngày 2026-12-10** và phiên đã khóa lại lúc **15:02:55 ICT**. Policy ở trạng thái `EVALUATED_LOCKED`. Tập Test có **620 đơn trễ**, **13.851 đơn đúng hoặc sớm hạn**, tỷ lệ dương **4,2844%**. Đã xác minh chín cấu hình nhận cùng ID, thứ tự, nhãn, đủ số lượng, không trùng hoặc thiếu. SHA-256 ordered prediction IDs là `6994b58adf95648528ef79993f7fae888eb03e2a364794d53961a4a9f5096aa5`. [Hồ sơ phiên](../../../results/final_test/session_outcome.json) · [Nhật ký Test cục bộ](../../../data/splits/test_access_log.jsonl)

## 2. Metric theo xác suất và theo ngưỡng

AP là chỉ số chính theo DEC-055. PR-AUC hình thang, ROC-AUC và Brier dùng cùng vector xác suất ở hai ngưỡng. PR-AUC hình thang cao của Baseline phản ánh nội suy tới mút đường PR, còn AP của Baseline bằng tỷ lệ trễ. [Metrics CSV](../../../results/final_test/tables/test_metrics.csv) · [PR và ROC](../../../results/final_test/figures/03_pr_roc_curves.png)

| Model | Candidate đã khóa | AP | PR-AUC hình thang | ROC-AUC | Brier |
| --- | --- | ---: | ---: | ---: | ---: |
| BASELINE | BASELINE | 0,042844 | 0,521422 | 0,500000 | 0,041646 |
| LR-A | LR-A-before | 0,049302 | 0,067772 | 0,544865 | 0,041623 |
| DT-A | DT-A-before | 0,047488 | 0,048556 | 0,532580 | 0,041628 |
| RF-A | RF-A-balanced | 0,047859 | 0,048947 | 0,536071 | 0,248428 |
| LGBM-A | LGBM-A-balanced | 0,047679 | 0,049042 | 0,535481 | 0,249063 |
| LR-B | LR-B-before | 0,038755 | 0,038479 | 0,434019 | 0,042202 |
| DT-B | DT-B-balanced | 0,036467 | 0,081112 | 0,402316 | 0,245038 |
| RF-B | RF-B-none | 0,036271 | 0,036005 | 0,389849 | 0,042956 |
| LGBM-B | LGBM-B-balanced | 0,036936 | 0,036646 | 0,390602 | 0,246986 |

Quy tắc gán nhãn là score ≥ threshold. ML giữ nguyên Max F1 từ Effective Validation làm ngưỡng chính và 0,5 làm đối chứng. Baseline dùng 0,5 làm ngưỡng chính và Max F1 Development để đối chiếu. Precision được báo bằng 0 khi không có cảnh báo dương, với cờ `precision_defined` trong CSV. [Chỉ số theo ngưỡng](../../../results/final_test/figures/02_threshold_scores.png) · [Confusion Matrix CSV](../../../results/final_test/tables/confusion_matrix.csv) · [Hình Confusion Matrix](../../../results/final_test/figures/04_confusion_matrix.png)

| Model | Vai trò | Threshold | Precision | Recall | F1 | Accuracy | TN / FP / FN / TP |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| BASELINE | Chính | 0.5 | 0,00000 | 0,00000 | 0,00000 | 0,95716 | 13851 / 0 / 620 / 0 |
| BASELINE | Đối chứng | 0.06809045616104549 | 0,04284 | 1,00000 | 0,08217 | 0,04284 | 0 / 13851 / 0 / 620 |
| LR-A | Chính | 0.0682172411590179 | 0,04792 | 0,67742 | 0,08950 | 0,40951 | 5506 / 8345 / 200 / 420 |
| LR-A | Đối chứng | 0.5 | 0,00000 | 0,00000 | 0,00000 | 0,95716 | 13851 / 0 / 620 / 0 |
| DT-A | Chính | 0.06670550538887271 | 0,04548 | 0,72419 | 0,08558 | 0,33695 | 4427 / 9424 / 171 / 449 |
| DT-A | Đối chứng | 0.5 | 0,00000 | 0,00000 | 0,00000 | 0,95716 | 13851 / 0 / 620 / 0 |
| RF-A | Chính | 0.4890308346164792 | 0,04557 | 0,72419 | 0,08575 | 0,33840 | 4448 / 9403 / 171 / 449 |
| RF-A | Đối chứng | 0.5 | 0,04694 | 0,59194 | 0,08698 | 0,46756 | 6399 / 7452 / 253 / 367 |
| LGBM-A | Chính | 0.4970027404698579 | 0,04650 | 0,62097 | 0,08653 | 0,43826 | 5957 / 7894 / 235 / 385 |
| LGBM-A | Đối chứng | 0.5 | 0,04582 | 0,50968 | 0,08409 | 0,52429 | 7271 / 6580 / 304 / 316 |
| LR-B | Chính | 0.07923154557075505 | 0,04207 | 0,15484 | 0,06616 | 0,81273 | 11665 / 2186 / 524 / 96 |
| LR-B | Đối chứng | 0.5 | 0,00000 | 0,00000 | 0,00000 | 0,95709 | 13850 / 1 / 620 / 0 |
| DT-B | Chính | 0.5503803471862144 | 0,04668 | 0,11774 | 0,06685 | 0,85917 | 12360 / 1491 / 547 / 73 |
| DT-B | Đối chứng | 0.5 | 0,03040 | 0,42581 | 0,05674 | 0,39348 | 5430 / 8421 / 356 / 264 |
| RF-B | Chính | 0.09035783659936925 | 0,04333 | 0,12419 | 0,06425 | 0,84500 | 12151 / 1700 / 543 / 77 |
| RF-B | Đối chứng | 0.5 | 0,00000 | 0,00000 | 0,00000 | 0,95716 | 13851 / 0 / 620 / 0 |
| LGBM-B | Chính | 0.5842907365043857 | 0,04102 | 0,11452 | 0,06040 | 0,84735 | 12191 / 1660 / 549 / 71 |
| LGBM-B | Đối chứng | 0.5 | 0,02962 | 0,39516 | 0,05511 | 0,41939 | 5824 / 8027 / 375 / 245 |

Ở ngưỡng khóa **0,07923154557075505**, mô hình chính phát hiện **96/620** đơn trễ, với **2.186** cảnh báo nhầm và **524** đơn trễ bỏ sót. Đối chứng LR-A trước tuning phát hiện **420/620**, với **8.345** cảnh báo nhầm. Baseline ở 0,5 bỏ sót cả 620 đơn trễ, dù Accuracy đạt khoảng **95,72%**.

## 3. So sánh Test và Effective Validation

Các phần trăm sau là thay đổi tương đối so với AP của cột tham chiếu. Điểm vận hành Test và Validation khớp theo từng cấu hình. Bảng CSV có thêm chênh lệch Precision, Recall, F1, Accuracy, ROC-AUC, PR-AUC hình thang và Brier. [Validation–Test CSV](../../../results/final_test/tables/validation_test_comparison.csv) · [Biểu đồ AP](../../../results/final_test/figures/01_ap_validation_test.png)

| Model | AP Validation | AP Test | Δ AP Test − Validation | Δ AP tương đối |
| --- | ---: | ---: | ---: | ---: |
| BASELINE | 0,042820 | 0,042844 | +0,000025 | +0,06% |
| LR-A | 0,046211 | 0,049302 | +0,003091 | +6,69% |
| DT-A | 0,045448 | 0,047488 | +0,002040 | +4,49% |
| RF-A | 0,045769 | 0,047859 | +0,002090 | +4,57% |
| LGBM-A | 0,046682 | 0,047679 | +0,000997 | +2,14% |
| LR-B | 0,075349 | 0,038755 | -0,036594 | -48,57% |
| DT-B | 0,064707 | 0,036467 | -0,028240 | -43,64% |
| RF-B | 0,068403 | 0,036271 | -0,032132 | -46,97% |
| LGBM-B | 0,069225 | 0,036936 | -0,032289 | -46,64% |

| So sánh trên Test | Δ AP | Δ AP tương đối | Δ Precision | Δ Recall | Δ F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Main − Baseline | -0,004089 | -9,54% | +0,04207 | +0,15484 | +0,06616 |
| Main − đối chứng A | -0,010547 | -21,39% | -0,00585 | -0,52258 | -0,02334 |
| LR B − A | -0,010547 | -21,39% | -0,00585 | -0,52258 | -0,02334 |
| DT B − A | -0,011021 | -23,21% | +0,00120 | -0,60645 | -0,01873 |
| RF B − A | -0,011588 | -24,21% | -0,00224 | -0,60000 | -0,02151 |
| LGBM B − A | -0,010742 | -22,53% | -0,00549 | -0,50645 | -0,02613 |

Cả bốn đại diện Set A tăng AP từ Validation sang Test và cả bốn Set B giảm. Trên Test, mỗi đại diện B thấp hơn đại diện A cùng thuật toán và thấp hơn AP Baseline. AP mô hình chính giảm **0,036594**, tương đương **48,57%**, giữa hai tập. Tỷ lệ dương Validation **4,2820%** gần tỷ lệ dương Test **4,2844%**. Chênh lệch này được ghi nhận theo hai giai đoạn quan sát. A/B có thể dùng các tham số và chế độ weight đã khóa khác nhau, nên so sánh theo thuật toán vẫn là mô tả, chưa tách riêng tác động của đặc trưng. Giữ nguyên vai trò của mô hình chính và đối chứng đã khóa. [So sánh theo cặp](../../../results/final_test/tables/pairwise_comparison.csv)

## 4. Chi phí và Calibration Curve

Thời gian huấn luyện lấy từ benchmark đã lưu của đúng ứng viên. Inference đo `predict_proba` lớp 1 trên batch **14.471** đơn cùng phiên đã cấp quyền, gồm transform cho ML, ba warm-up và median 31 lượt, dữ liệu trong RAM, tối đa hai luồng. Baseline dùng ma trận kỹ thuật hằng. Phép đo không gồm I/O, đọc artifact hay xuất CSV. Bình quân mỗi đơn trong CSV suy từ batch. [Runtime CSV](../../../results/final_test/tables/runtime.csv) · [Biểu đồ chi phí](../../../results/final_test/figures/06_runtime.png)

| Model | Fit đã lưu (ms) | Inference batch (ms) | Model (byte) | Model + preprocessing (byte) |
| --- | ---: | ---: | ---: | ---: |
| BASELINE | 2,788 | 0,352 | 418 | 418 |
| LR-A | 30,161 | 2,701 | 581 | 1718 |
| DT-A | 16,056 | 1,549 | 4109 | 4904 |
| RF-A | 4443,355 | 66,704 | 649966 | 650761 |
| LGBM-A | 418,051 | 12,934 | 35684 | 36442 |
| LR-B | 85,435 | 3,560 | 630 | 2036 |
| DT-B | 465,706 | 2,304 | 2156 | 3061 |
| RF-B | 24383,237 | 141,153 | 2297065 | 2297970 |
| LGBM-B | 1158,516 | 21,397 | 38094 | 38919 |

Calibration Curve dùng 10 bin đều trên [0,1], kèm số mẫu từng bin và chỉ hiển thị bin có điểm. Baseline và LR-A nằm trong một bin trên Test, mỗi mô hình được biểu diễn bằng một điểm. Các bin ít mẫu có độ dao động lớn. Các đường cong chỉ mô tả xác suất đã lưu. [Calibration CSV](../../../results/final_test/tables/calibration_curve.csv) · [Calibration Curve](../../../results/final_test/figures/05_calibration_curve.png)

## 5. Xác minh, giới hạn và bàn giao

- Đã kiểm thử **3 fixture đánh giá**, **6 kiểm thử Test Guard** và preflight từ chối sai quyền. Trong phiên và sau khi khóa lại, đã kiểm tra đủ 9 bộ dự báo, 18 dòng metric, cùng membership, AP tính độc lập từ các score nhóm, confusion counts tính trực tiếp, và các metric còn lại đối chiếu từ score lưu. Kiểm tra hash model, preprocessing, threshold, config, Feature Dataset và Selection Manifest đạt. Phiên chính thức không có lỗi hoặc gián đoạn. [Kiểm thử đánh giá](../../../tests/test_final_test_evaluation.py) · [Result Manifest](../../../results/final_test/result_manifest.json)
- Dự báo cấp đơn và cohort nằm trong `results/final_test/predictions/`, được Git bỏ qua. Cohort lưu ID, thời điểm đặt và nhãn. Các bảng theo model lưu xác suất và nhãn ở cả hai ngưỡng. Bảng và hình sau phiên chỉ dùng dữ liệu đã xuất. TASK 12–14 dùng các dự báo này trong phạm vi được duyệt. [Danh sách hash và phạm vi lưu](../../../results/final_test/result_manifest.json)
- Set B có **2 CONFIRMED, 3 ASSUMED, 2 UNKNOWN**. EDA toàn kỳ đã diễn ra trước khi khóa lựa chọn và có bao gồm giai đoạn Test. Label Availability dùng thời điểm giao quan sát như proxy. DEC-065 được bổ sung sau khi có kết quả Effective Validation và trước khi mở Test. Các mô hình chưa được calibration. Diễn giải kết quả trong phạm vi Olist và cohort đã khóa. [Feature Availability](../../feature_availability.md) · [Giao thức](../../experimental_protocol.md)
- Git nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`, index trống. **65 LOCKED, 12 RESOLVED, 2 DEFERRED** và mã tiếp theo DEC-066. [Decision Log](../../decisions/DECISION_LOG.md)

## 6. Nghiệm thu và đóng local

Sinh viên nghiệm thu toàn bộ kết quả EXP-10, giữ mô hình chính LR-B-before và duyệt EA-01–EA-06. Đối chiếu 28 hash kết quả cùng hai manifest, giữ nguyên trạng thái `EVALUATED_LOCKED` và nhật ký một phiên. Tái sử dụng bằng chứng kiểm thử đã có. Cleanup xóa 0 tệp và giải phóng 0 byte. [Hồ sơ nghiệm thu](approval.json) · [Báo cáo TASK 12](../task_12/TASK_12_REPORT.md)
