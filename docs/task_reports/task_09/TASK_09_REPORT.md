# Báo cáo TASK 09 — Hyperparameter Tuning

**CLOSED_LOCAL sau PASS — APPROVED.** TASK 08 đã **CLOSED_LOCAL**. EXP-03–05 ghi nhận **188/192 trial CV hoàn thành**, **16/16 ứng viên After Tuning**, Test **LOCKED**. Xếp hạng trong báo cáo là mô tả trên development. [Báo cáo đóng TASK 08](../task_08/TASK_08_REPORT.md)

## 1. Đầu vào, lịch và Pilot

Giữ Feature Dataset APPROVED, allowlist A/B, hai mốc temporal split, purge và bốn fold TASK 06. Effective Train có 64.429 đơn, gồm 4.387 đơn trễ. Effective Validation có 12.541 đơn, gồm 537 đơn trễ. Các tập CV Train/Validation gồm 24.136/9.664, 32.569/9.665, 42.246/9.664 và 51.051/9.665 đơn. CV chỉ nhận dữ liệu Effective Train đã purge qua Guard. Tiền xử lý fit mới trong từng fold. Giữ các đơn thiếu đầu vào Set B. Làm mới estimator mỗi fold và khóa lịch trước khi chấm. [Danh sách fold đã khóa](../../../results/experimental_design/tables/cv_fold_summary.csv) · [Lịch JSON và hash membership](../../../results/tuning/trial_schedule.json)

Ngân sách theo DEC-053 gồm 32 LR, 48 DT, 48 RF, 64 LightGBM, tổng 192 trial và 768 fit CV theo kế hoạch. Cùng tổ hợp seeded sampling không hoàn lại cho hai Set và hai chế độ weight. Seed 42, chạy tuần tự, tối đa hai luồng, 300 giây một trial và 8 GiB. Bộ giám sát theo dõi PID Python thực thi cùng cây tiến trình con, RSS là cận quan sát theo working set được lấy mẫu. Journal ghi nguyên tử, ràng buộc dataset, config, membership và schedule bằng SHA-256. Resume giữ nguyên các kết quả đã lưu. [Lịch CSV](../../../results/tuning/tables/trial_schedule.csv) · [Môi trường](../../../results/tuning/runtime_environment.json)

| Trial | Mean CV AP | Trial giây | Peak MiB |
| --- | --- | --- | --- |
| LR-B-none-01 | 0,116657 | 10,24 | 175,7 |
| DT-B-none-01 | 0,094914 | 10,23 | 166,5 |
| RF-B-none-01 | 0,106796 | 140,86 | 204,2 |
| LGBM-B-none-01 | 0,104175 | 36,82 | 184,3 |
| RF-B-balanced-01 | 0,106582 | 138,60 | 270,5 |

Pilot dùng các trial đã đăng ký, tái sử dụng trong ngân sách. Ước tính **164,7 phút** dựa trên thời gian trung bình Pilot từng thuật toán và số trial theo lịch. Pilot ưu tiên Set B và RF để kiểm tra tài nguyên. Tổng thời gian đo từ các worker CV là **127,6 phút**. Peak CV cao nhất **270,5 MiB**. [Pilot](../../../results/tuning/pilot_summary.json) · [Kết quả từng trial](../../../results/tuning/tables/trial_results.csv)

Windows ghi nhận máy vào chế độ chờ lúc 13:07:06 và thức lúc 13:22:55 ngày 2026-12-10. Khoảng này nằm trong 127,6 phút đo theo đồng hồ của worker. Bộ giám sát ghi `RF-B-none-11` là TIMEOUT ở lần kiểm tra đầu tiên sau khi máy thức. Tiến trình tiếp tục với yêu cầu giữ máy thức tạm thời, đã nhả sau xác minh. Kết quả trial được giữ để đối chiếu và không thử lại. [Sự kiện gián đoạn](../../../results/tuning/execution_interruptions.json)

## 2. Search, shortlist và điểm Holdout

Lượt fit thực tế gồm **766 CV** và **16 After Tuning**. Có **0 trial thất bại**, **4 timeout**, **0 warning CV** và **0 warning Holdout**. Trial thiếu kết quả hợp lệ ở bất kỳ fold nào được giữ trong hồ sơ và loại khỏi xếp hạng. Mean AP trung bình đều bốn fold, Std dùng công thức độ lệch chuẩn tổng thể. Khóa shortlist theo Mean AP giảm dần, Std tăng dần rồi trial order, trước khi chấm Effective Validation. Mỗi ứng viên fit một lần trên Effective Train. [Fold-level](../../../results/tuning/tables/fold_results.csv) · [Failed/timeout](../../../results/tuning/tables/failed_timeout_trials.csv) · [Shortlist](../../../results/tuning/shortlist.json) · [Mean/Std CV AP](../../../results/tuning/figures/01_cv_ap.png)

| Ứng viên | Trial CV | Mean CV AP | Std CV AP | Holdout AP | Holdout − CV AP | Δ AP Baseline |
| --- | --- | --- | --- | --- | --- | --- |
| LR-B-none | LR-B-none-04 | 0,117775 | 0,025412 | 0,075389 | -0,042386 | +0,032570 |
| LR-B-balanced | LR-B-balanced-07 | 0,117661 | 0,024791 | 0,073474 | -0,044187 | +0,030654 |
| RF-B-balanced | RF-B-balanced-07 | 0,112497 | 0,024559 | 0,069566 | -0,042931 | +0,026746 |
| LGBM-B-balanced | LGBM-B-balanced-05 | 0,113369 | 0,023800 | 0,069225 | -0,044144 | +0,026405 |
| LGBM-B-none | LGBM-B-none-05 | 0,111875 | 0,023866 | 0,068967 | -0,042908 | +0,026147 |
| RF-B-none | RF-B-none-07 | 0,109806 | 0,023461 | 0,068403 | -0,041403 | +0,025584 |
| DT-B-balanced | DT-B-balanced-04 | 0,104603 | 0,025092 | 0,064707 | -0,039896 | +0,021887 |
| DT-B-none | DT-B-none-11 | 0,101727 | 0,027614 | 0,053862 | -0,047864 | +0,011043 |
| LGBM-A-balanced | LGBM-A-balanced-05 | 0,090695 | 0,021614 | 0,046682 | -0,044013 | +0,003862 |
| DT-A-balanced | DT-A-balanced-06 | 0,091323 | 0,021531 | 0,046537 | -0,044787 | +0,003717 |
| LR-A-balanced | LR-A-balanced-02 | 0,092844 | 0,024233 | 0,046211 | -0,046633 | +0,003392 |
| LR-A-none | LR-A-none-06 | 0,092858 | 0,024218 | 0,046198 | -0,046660 | +0,003378 |
| RF-A-none | RF-A-none-07 | 0,089877 | 0,021932 | 0,045796 | -0,044081 | +0,002977 |
| RF-A-balanced | RF-A-balanced-09 | 0,090293 | 0,021621 | 0,045769 | -0,044524 | +0,002949 |
| LGBM-A-none | LGBM-A-none-02 | 0,090155 | 0,021907 | 0,045661 | -0,044494 | +0,002842 |
| DT-A-none | DT-A-none-02 | 0,090388 | 0,021837 | 0,042820 | -0,047569 | 0,000000 |

Trong 768 fit CV theo kế hoạch, **766 đã bắt đầu** và **762 fold có AP hợp lệ**, gồm 752 fold của 188 trial đủ bốn fold và 10 fold thuộc trial timeout. Có bốn timeout RF-B **none-06, none-08, none-11 và balanced-11**. Cả bốn giữ số liệu từng fold đã hoàn tất. Chế độ None có 9 trial hợp lệ, Balanced có 11, và 93 cặp CV còn đủ cả hai chế độ trên toàn lịch. [Bảng trial timeout](../../../results/tuning/tables/failed_timeout_trials.csv)

### Hyperparameters được chọn

| Ứng viên | Tham số chọn qua CV |
| --- | --- |
| DT-A-balanced | `{"ccp_alpha": 0.0001, "criterion": "entropy", "max_depth": 8, "max_features": null, "min_samples_leaf": 20, "min_samples_split": 60}` |
| DT-A-none | `{"ccp_alpha": 0.0001, "criterion": "entropy", "max_depth": null, "max_features": "sqrt", "min_samples_leaf": 5, "min_samples_split": 20}` |
| DT-B-balanced | `{"ccp_alpha": 0.0001, "criterion": "gini", "max_depth": 4, "max_features": null, "min_samples_leaf": 50, "min_samples_split": 20}` |
| DT-B-none | `{"ccp_alpha": 0.0001, "criterion": "entropy", "max_depth": null, "max_features": "sqrt", "min_samples_leaf": 5, "min_samples_split": 60}` |
| LGBM-A-balanced | `{"colsample_bytree": 1.0, "learning_rate": 0.05, "max_depth": 4, "min_child_samples": 100, "n_estimators": 100, "num_leaves": 7, "reg_alpha": 0.1, "reg_lambda": 0.0, "subsample": 0.8, "subsample_freq": 1}` |
| LGBM-A-none | `{"colsample_bytree": 0.8, "learning_rate": 0.03, "max_depth": 6, "min_child_samples": 100, "n_estimators": 100, "num_leaves": 31, "reg_alpha": 0.0, "reg_lambda": 1.0, "subsample": 1.0, "subsample_freq": 1}` |
| LGBM-B-balanced | `{"colsample_bytree": 1.0, "learning_rate": 0.05, "max_depth": 4, "min_child_samples": 100, "n_estimators": 100, "num_leaves": 7, "reg_alpha": 0.1, "reg_lambda": 0.0, "subsample": 0.8, "subsample_freq": 1}` |
| LGBM-B-none | `{"colsample_bytree": 1.0, "learning_rate": 0.05, "max_depth": 4, "min_child_samples": 100, "n_estimators": 100, "num_leaves": 7, "reg_alpha": 0.1, "reg_lambda": 0.0, "subsample": 0.8, "subsample_freq": 1}` |
| LR-A-balanced | `{"C": 1.0, "max_iter": 3000, "penalty": "l2", "solver": "liblinear"}` |
| LR-A-none | `{"C": 0.1, "max_iter": 1000, "penalty": "l2", "solver": "liblinear"}` |
| LR-B-balanced | `{"C": 0.01, "max_iter": 1000, "penalty": "l1", "solver": "liblinear"}` |
| LR-B-none | `{"C": 1.0, "max_iter": 3000, "penalty": "l1", "solver": "liblinear"}` |
| RF-A-balanced | `{"bootstrap": true, "max_depth": 8, "max_features": 1.0, "min_samples_leaf": 3, "min_samples_split": 10, "n_estimators": 200}` |
| RF-A-none | `{"bootstrap": true, "max_depth": 8, "max_features": "sqrt", "min_samples_leaf": 15, "min_samples_split": 40, "n_estimators": 300}` |
| RF-B-balanced | `{"bootstrap": true, "max_depth": 8, "max_features": "sqrt", "min_samples_leaf": 15, "min_samples_split": 40, "n_estimators": 300}` |
| RF-B-none | `{"bootstrap": true, "max_depth": 8, "max_features": "sqrt", "min_samples_leaf": 15, "min_samples_split": 40, "n_estimators": 300}` |

[Best hyperparameters đầy đủ](../../../results/tuning/tables/best_hyperparameters.csv) · [Cấu hình đã khóa](../../../configs/experimental_protocol.json)

Các fold có tỷ lệ trễ khoảng 6,48%–12,12%, còn Effective Validation là 4,28%. AP thay đổi theo tỷ lệ lớp và phân bố theo thời gian. Chênh CV–Holdout và độ biến động giữa bốn fold là thông tin về khả năng tổng quát. Không đủ bằng chứng quy kết overfitting từ chênh lệch AP riêng lẻ. Set B gồm hai CONFIRMED, ba ASSUMED và hai UNKNOWN, nên diễn giải hồi cứu trên snapshot có điều kiện.

## 3. Class weight, Before/After và Set A/B

Trong CV đối chiếu **93 cặp** cùng hyperparameters, Balanced tăng Mean AP ở **69**, giảm ở **23** và bằng ở **1** cặp. Class weight balanced dùng công thức `n/(2n_c)`, tính từ Fold Train khi CV và từ Effective Train khi fit ứng viên. Holdout so sánh các ứng viên được tune riêng theo chế độ. Trong các cặp Holdout, Balanced tăng AP ở **6**, giảm ở **2** và bằng ở **0** cặp. Khi hyperparameters khác nhau, chênh lệch Holdout phản ánh cả hai thay đổi. [CV cùng tổ hợp](../../../results/tuning/tables/class_weight_paired_cv.csv) · [Weight Holdout và chi phí](../../../results/tuning/tables/class_weight_comparison.csv) · [Biểu đồ](../../../results/tuning/figures/03_class_weight.png)

Before/After chỉ đối chiếu chế độ None. Có **6 tăng**, **2 giảm** và **0 bằng**. Kết quả suy giảm giữ nguyên để TASK 10 xem xét theo giao thức.

| Model | AP trước | AP sau | Δ AP |
| --- | --- | --- | --- |
| LR-A | 0,046211 | 0,046198 | -0,000013 |
| DT-A | 0,045448 | 0,042820 | -0,002628 |
| RF-A | 0,045482 | 0,045796 | +0,000314 |
| LGBM-A | 0,045450 | 0,045661 | +0,000211 |
| LR-B | 0,075349 | 0,075389 | +0,000040 |
| DT-B | 0,042894 | 0,053862 | +0,010969 |
| RF-B | 0,053847 | 0,068403 | +0,014556 |
| LGBM-B | 0,055032 | 0,068967 | +0,013935 |

DT-B None từ AP Before **0,042894** đến After **0,053862**. So với mốc LR-B Before **0,075349**, các ứng viên After vượt mốc gồm **LR-B-none**. Set A After dẫn đầu bởi **LGBM-A-balanced** với AP **0,046682**. Set B After dẫn đầu bởi **LR-B-none** với AP **0,075389**. Bảng cặp A/B đối chiếu AP, Precision, Recall, F1, Brier và chi phí ở từng chế độ weight, bao gồm các trường hợp Set B suy giảm. [Before/After](../../../results/tuning/tables/before_after_comparison.csv) · [Biểu đồ](../../../results/tuning/figures/02_before_after.png) · [Cặp A/B](../../../results/tuning/tables/set_ab_comparison.csv)

AP Baseline đầy đủ là **0.042819551869866836**. Kiểm tra mô tả DEC-057 trên tập Before/After hợp lệ lấy đối chứng A cao nhất là **LGBM-A-balanced** với AP **0,046682**. Các cấu hình B vượt cả hai mốc gồm **LR-B-none (After), LR-B (Before), LR-B-balanced (After), RF-B-balanced (After), LGBM-B-balanced (After), LGBM-B-none (After), RF-B-none (After), DT-B-balanced (After), LGBM-B (Before), DT-B-none (After), RF-B (Before)**. Đây là kết quả sơ bộ, chưa khóa lựa chọn mô hình chính hoặc phạm vi cuối. [So với Baseline](../../../results/tuning/tables/baseline_comparison.csv) · [Xếp hạng mô tả Before/After](../../../results/tuning/tables/candidate_comparison_descriptive.csv)

## 4. Ngưỡng và Confusion Matrix

Mỗi ứng viên dùng threshold 0,5 và Max F1 từ Effective Validation theo DEC-056. Tập threshold gồm các score phân biệt và 0,5. Dùng score ≥ threshold, hòa F1 ưu tiên Precision rồi threshold cao hơn. AP, ROC-AUC, PR-AUC hình thang và Brier dùng cùng vector xác suất. Đổi threshold chỉ đổi điểm vận hành. Bảng metrics giữ đủ Accuracy, ROC-AUC, PR-AUC hình thang, Brier, định nghĩa Precision và TN/FP/FN/TP ở cả hai ngưỡng. [Metrics hai ngưỡng](../../../results/tuning/tables/after_tuning_metrics.csv) · [Confusion Matrix đầy đủ](../../../results/tuning/tables/confusion_matrix.csv) · [PR Curve và metric](../../../results/tuning/figures/04_holdout_metrics.png)

| Ứng viên | F1 ở 0,5 | Ngưỡng Max F1 | Precision | Recall | F1 | TN/FP/FN/TP |
| --- | --- | --- | --- | --- | --- | --- |
| LR-B-none | 0,0000 | 0,07913830 | 0,1019 | 0,3277 | 0,1555 | 10453/1551/361/176 |
| LR-B-balanced | 0,1173 | 0,54027029 | 0,0993 | 0,3315 | 0,1529 | 10390/1614/359/178 |
| RF-B-balanced | 0,0999 | 0,55442462 | 0,0862 | 0,2682 | 0,1305 | 10478/1526/393/144 |
| LGBM-B-balanced | 0,0990 | 0,58429074 | 0,0963 | 0,2402 | 0,1375 | 10793/1211/408/129 |
| LGBM-B-none | 0,0000 | 0,09366669 | 0,0863 | 0,2626 | 0,1299 | 10511/1493/396/141 |
| RF-B-none | 0,0000 | 0,09035784 | 0,0961 | 0,2402 | 0,1373 | 10791/1213/408/129 |
| DT-B-balanced | 0,0969 | 0,55038035 | 0,1054 | 0,2346 | 0,1455 | 10935/1069/411/126 |
| DT-B-none | 0,0000 | 0,09881757 | 0,0732 | 0,3464 | 0,1208 | 9648/2356/351/186 |
| LGBM-A-balanced | 0,0861 | 0,49700274 | 0,0473 | 0,6331 | 0,0880 | 5157/6847/197/340 |
| DT-A-balanced | 0,0830 | 0,49672925 | 0,0444 | 0,8250 | 0,0842 | 2462/9542/94/443 |
| LR-A-balanced | 0,0884 | 0,50042822 | 0,0473 | 0,6760 | 0,0884 | 4690/7314/174/363 |
| LR-A-none | 0,0000 | 0,06866707 | 0,0473 | 0,6760 | 0,0884 | 4690/7314/174/363 |
| RF-A-none | 0,0000 | 0,06632344 | 0,0457 | 0,7263 | 0,0860 | 3861/8143/147/390 |
| RF-A-balanced | 0,0857 | 0,48903083 | 0,0458 | 0,7263 | 0,0862 | 3885/8119/147/390 |
| LGBM-A-none | 0,0000 | 0,06717367 | 0,0459 | 0,7020 | 0,0863 | 4176/7828/160/377 |
| DT-A-none | 0,0000 | 0,06809046 | 0,0428 | 1,0000 | 0,0821 | 0/12004/0/537 |

## 5. Benchmark và artifact

Fit tách preprocessing và model. Inference end-to-end gồm transform và predict_proba trên batch 12.541 đơn, RAM, ba warm-up và median 31 lượt. Runtime CSV còn ghi predict_proba model-only. Thời gian bình quân từ batch không đại diện latency đơn lẻ. Dung lượng pipeline là model và preprocessing nén, threshold nằm trong artifact riêng. Peak RAM lấy đúng PID Python và kiểm tra cây tiến trình liên quan. [Runtime và tài nguyên](../../../results/tuning/tables/runtime_resource.csv) · [Biểu đồ chi phí](../../../results/tuning/figures/05_runtime.png)

| Ứng viên | Fit prep ms | Fit model ms | Inference ms | Peak MiB | Model byte | Pipeline byte |
| --- | --- | --- | --- | --- | --- | --- |
| LR-B-none | 87,88 | 220,63 | 12,90 | 278,2 | 638 | 2044 |
| LR-B-balanced | 90,19 | 227,70 | 11,52 | 278,5 | 638 | 2044 |
| RF-B-balanced | 57,93 | 18010,65 | 575,66 | 278,4 | 3027210 | 3028115 |
| LGBM-B-balanced | 13,28 | 1145,23 | 101,54 | 280,7 | 38094 | 38919 |
| LGBM-B-none | 15,05 | 656,65 | 51,80 | 278,9 | 38043 | 38868 |
| RF-B-none | 98,46 | 24284,78 | 380,74 | 277,7 | 2297065 | 2297970 |
| DT-B-balanced | 102,15 | 363,55 | 10,07 | 277,4 | 2156 | 3061 |
| DT-B-none | 122,19 | 569,48 | 11,87 | 277,5 | 4880 | 5785 |
| LGBM-A-balanced | 7,95 | 410,10 | 30,01 | 279,2 | 35684 | 36442 |
| DT-A-balanced | 32,13 | 56,42 | 5,99 | 277,5 | 1545 | 2340 |
| LR-A-balanced | 43,72 | 75,08 | 12,50 | 277,5 | 585 | 1722 |
| LR-A-none | 35,68 | 85,89 | 11,70 | 277,8 | 581 | 1718 |
| RF-A-none | 32,35 | 6324,96 | 321,28 | 277,3 | 820191 | 820986 |
| RF-A-balanced | 32,09 | 4411,26 | 214,30 | 277,2 | 649966 | 650761 |
| LGBM-A-none | 9,99 | 511,12 | 45,73 | 278,5 | 106044 | 106802 |
| DT-A-none | 29,65 | 34,05 | 5,83 | 277,3 | 830 | 1625 |

Thư mục model After Tuning tách riêng. Mỗi manifest gắn model, preprocessing, hai ngưỡng, prediction và Evidence CV. Ghi seed, phiên bản, class weight, feature allowlist cùng danh tính dataset, config, schedule, shortlist và Train/Validation membership. Joblib và CSV cấp đơn tiếp tục lưu local theo Git ignore. [Artifact Manifest](../../../results/tuning/tables/artifact_manifest.csv)

## 6. Xác minh, tính toàn vẹn và trạng thái

**25/25 kiểm thử liên quan đạt**, gồm 5 test mới về lịch, xếp hạng, resume, PID, timeout/RAM và 20 test hồi quy thiết kế/guard. Xác minh độc lập Mean/Std, cân bằng lớp và shortlist. Nạp lại **16/16** pipeline thành công, so 12.541 xác suất mỗi pipeline, tính lại metric và threshold bằng phép tính độc lập và đối chiếu **128 hash** xuất bản. Tái lập lịch và xác minh nạp artifact. Không chạy lại toàn bộ 768 fit để so byte. Baseline, tám bộ Before Tuning, config, dataset, split và policy được đối chiếu hash và bảo toàn. [Kiểm thử mới](../../../tests/test_tuning.py) · [Xác minh tích hợp](../../../tests/verify_tuning.py) · [Kết quả xác minh](../../../results/tuning/verification.json)

**Test LOCKED**, chưa có phiên Final Test hoặc Final Selection Manifest. Git nhánh main, HEAD e38646219d793c2c2570862c7571c23557b51c15, index trống. Có **64 LOCKED, 12 RESOLVED, 2 DEFERRED**, mã kế tiếp DEC-065. W15 và W16 giữ lịch TASK 13 và TASK 16. Không có quyết định nghiên cứu mới. TASK 10 chờ nghiệm thu. [Decision Log](../../decisions/DECISION_LOG.md) · [Experiment Registry](../../../results/experimental_design/tables/experiment_registry.csv)

**Cleanup** — Xóa 208 tệp log rỗng hoặc cache đã nhận dạng, giải phóng 0 byte. Giữ journal, warning, log có nội dung và tất cả artifact.

## 7. Nghiệm thu và đóng local

Sinh viên nghiệm thu 192 trial đã xử lý, 766 fit CV đã bắt đầu, 762 fold có AP hợp lệ, 16 ứng viên After Tuning và phạm vi kiểm chứng đã ghi. Bốn timeout RF-B none-06, none-08, none-11 và balanced-11 được chấp nhận, bảo toàn phần đã đo cùng sự kiện Windows Sleep. RF-B None có **9/12** trial hợp lệ và Balanced có **11/12**. Số trial hợp lệ giữa hai chế độ chênh lệch do timeout. Đối chiếu lại **128 hash After Tuning**, **64 hash Before Tuning** và **14 hash Baseline**. Tái sử dụng bằng chứng 25/25 test và nạp lại 16/16 pipeline. Cleanup đóng TASK xóa 0 tệp. Hash lịch, kết quả, journal và artifact được bảo toàn. Test vẫn LOCKED. [Nghiệm thu EXP-03–05](../../../results/tuning/approval.json) · [Báo cáo TASK 10](../task_10/TASK_10_REPORT.md)
