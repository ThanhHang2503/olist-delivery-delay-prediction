# Báo cáo TASK 08 — Default Model Training

**CLOSED_LOCAL sau PASS — APPROVED.** EXP-02 hoàn thành **8/8 cấu hình Before Tuning**. Effective Validation có AP cao nhất trong Set A là **0,046211** ở LR-A và trong Set B là **0,075349** ở LR-B. Đây là thứ hạng mô tả. **Test LOCKED**.

## 1. Đầu vào và phạm vi

TASK 07 đã `CLOSED_LOCAL` trước lượt này. Đã đối chiếu manifest Baseline `APPROVED`, model 418 byte có SHA-256 `5545fd94c53045117984d2e6532b8034bf443c04859ea20beaea5208d17a556d`, và giữ nguyên hai ngưỡng, dự báo, benchmark. Dùng AP Baseline đầy đủ **`0.042819551869866836`** cho mọi chênh lệch và kiểm tra vượt mốc. Tái sử dụng bằng chứng TASK 07 gồm 51 unit test và 15 đầu ra tái lập theo DEC-063. [Báo cáo TASK 07](../task_07/TASK_07_REPORT.md) · [Baseline đã duyệt](../../../results/baseline/tables/baseline_metrics.csv)

Đã đối chiếu MASTER_CONTEXT, TASK_ROADMAP, Decision Log, Experimental Protocol, Experiment Registry và báo cáo TASK 07. Feature Dataset APPROVED khớp SHA-256 `8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4`, có 96.470 đơn, 11 cột và 7 đặc trưng ứng viên. Development Guard cấp đúng **64.429** đơn Effective Train với **4.387** đơn trễ và **12.541** đơn Effective Validation với **537** đơn trễ. Membership duy nhất, không giao nhau và đã loại 5.029 đơn purge khỏi cả fit lẫn dự báo. Hash danh sách ID có thứ tự của Train là `904302933b08e05e1c7483777e10112faff46ee7d215fe57ec61005b221bc989` và Validation là `201fc85c165dc16d5f8d10e0b4c9735476787a11177067e70e6c0c45fb1d06b4`. [Feature Contract](../../feature_specification.md) · [Giao thức](../../experimental_protocol.md)

- **Set A** gồm `purchase_hour` và `is_weekend_order`, cả hai CONFIRMED.
- **Set B** thêm `seller_customer_distance_km`, `freight_value`, `item_count`, `order_weight_g` và `order_volume_cm3`. Trong bảy biến có hai CONFIRMED, ba ASSUMED và hai UNKNOWN. Diễn giải Set B theo snapshot có điều kiện, giữ mọi đơn đủ điều kiện kể cả khi thiếu đầu vào. ID, timestamp, target và metadata hậu nghiệm nằm ngoài X ở cả hai Set. [Feature Availability](../../feature_availability.md)

## 2. Cấu hình và preprocessing

Tám cấu hình là LR-A, DT-A, RF-A, LGBM-A, LR-B, DT-B, RF-B và LGBM-B. Mỗi cấu hình có một lượt fit nghiên cứu chính thức trên Effective Train, tuần tự, CPU tối đa hai luồng. Seed 42, không dùng class weight, SMOTE, CV, tuning, early stopping, calibration hoặc refit. Mean/Std CV AP ghi N/A. Factory TASK 06 khớp DEC-052 và config APPROVED. Random Forest trả `criterion=gini` như yêu cầu. Validation chỉ đi qua transform đã fit. [Cấu hình đã khóa](../../../configs/experimental_protocol.json) · [Danh mục tám cấu hình](../../../results/default_models/tables/model_configuration.csv)

| Thuật toán | Before Tuning | Preprocessing trên Effective Train |
| --- | --- | --- |
| Logistic Regression | liblinear, L2, C=1, max_iter=1000 | Median và StandardScaler, giữ weekend nhị phân |
| Decision Tree | gini, max_depth=None, min_samples_split=2, min_samples_leaf=1, max_features=None, ccp_alpha=0 | Median, giữ nguyên thang đo |
| Random Forest | 200 cây, gini, max_depth=None, min_samples_split=2, min_samples_leaf=1, max_features=sqrt, bootstrap, n_jobs=2 | Median, giữ nguyên thang đo |
| LightGBM | binary gbdt, 100 cây, learning_rate=0,1, 31 lá, max_depth=-1, min_child_samples=20, subsample=1 và subsample_freq=0, colsample_bytree=1, n_jobs=2, deterministic và force_col_wise | Native Missing Value, giữ nguyên thang đo |

## 3. Kết quả trên Effective Validation

### Xếp hạng theo AP và chênh lệch với Baseline

Các chỉ số xác suất dưới đây dùng cùng vector điểm ở cả hai ngưỡng. AP, PR-AUC hình thang, ROC-AUC và Brier được tính từ xác suất lớp 1. AP của Baseline bằng tỷ lệ trễ. PR-AUC hình thang của Baseline phản ánh đoạn nối với mút quy ước của đường PR và cần đọc riêng. [Bảng so sánh Baseline](../../../results/default_models/tables/baseline_comparison.csv) · [Biểu đồ AP](../../../results/default_models/figures/01_ap_comparison.png) · [Đường PR và ROC](../../../results/default_models/figures/03_pr_roc_curves.png)

| Model | Hạng trong Set | AP | Δ AP với Baseline | Δ tương đối | ROC-AUC | PR-AUC hình thang | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BASELINE | — | 0,042820 | 0,000000 | — | 0,500000 | 0,521410 | 0,041625 |
| LR-A | 1 | 0,046211 | +0,003392 | +7,92% | 0,532670 | 0,056617 | 0,041619 |
| DT-A | 4 | 0,045448 | +0,002628 | +6,14% | 0,519625 | 0,046472 | 0,041625 |
| RF-A | 2 | 0,045482 | +0,002663 | +6,22% | 0,520324 | 0,046504 | 0,041624 |
| LGBM-A | 3 | 0,045450 | +0,002631 | +6,14% | 0,519655 | 0,046475 | 0,041625 |
| LR-B | 1 | 0,075349 | +0,032530 | +75,97% | 0,629253 | 0,074749 | 0,041108 |
| DT-B | 4 | 0,042894 | +0,000074 | +0,17% | 0,500851 | 0,086879 | 0,124571 |
| RF-B | 3 | 0,053847 | +0,011027 | +25,75% | 0,551668 | 0,053555 | 0,045006 |
| LGBM-B | 2 | 0,055032 | +0,012212 | +28,52% | 0,581541 | 0,054651 | 0,042067 |

**8/8 cấu hình vượt Baseline về AP**, với DT-B chỉ cao hơn khoảng **0,000074**. Kiểm tra sơ bộ DEC-057 dùng AP Baseline và AP cao nhất trong Set A ở TASK 08. **LR-B, LGBM-B và RF-B** vượt cả hai mốc. DT-B chỉ vượt Baseline. Việc chọn mô hình chính thuộc TASK 10 sau tuning.

### Hai ngưỡng và hiệu quả cảnh báo

Áp dụng `score >= threshold`. Ngưỡng tối đa F1 chọn trong các score phân biệt và 0,5, ưu tiên Precision rồi threshold cao hơn khi hòa F1. Các bộ bốn số dưới đây lần lượt là **Precision / Recall / F1 / Accuracy**. Metric có Precision bằng 0 khi không có cảnh báo dương theo zero-division policy. [Bảng hai ngưỡng](../../../results/default_models/tables/threshold_comparison.csv) · [Confusion Matrix TN/FP/FN/TP](../../../results/default_models/tables/confusion_matrix.csv) · [Biểu đồ Precision, Recall, F1](../../../results/default_models/figures/02_threshold_comparison.png) · [Biểu đồ Confusion Matrix](../../../results/default_models/figures/04_confusion_matrix.png)

| Model | P / R / F1 / Acc ở 0,5 | Ngưỡng tối đa F1 | P / R / F1 / Acc tại ngưỡng tối đa F1 |
| --- | --- | ---: | --- |
| BASELINE | 0,0000 / 0,0000 / 0,0000 / 0,9572 | 0,06809046 | 0,0428 / 1,0000 / 0,0821 / 0,0428 |
| LR-A | 0,0000 / 0,0000 / 0,0000 / 0,9572 | 0,06821724 | 0,0473 / 0,6760 / 0,0884 / 0,4029 |
| DT-A | 0,0000 / 0,0000 / 0,0000 / 0,9572 | 0,06670551 | 0,0457 / 0,7263 / 0,0860 / 0,3390 |
| RF-A | 0,0000 / 0,0000 / 0,0000 / 0,9572 | 0,06634409 | 0,0457 / 0,7263 / 0,0860 / 0,3390 |
| LGBM-A | 0,0000 / 0,0000 / 0,0000 / 0,9572 | 0,06670600 | 0,0457 / 0,7263 / 0,0860 / 0,3390 |
| LR-B | 0,0000 / 0,0000 / 0,0000 / 0,9572 | 0,07923155 | 0,1022 / 0,3277 / 0,1558 / 0,8479 |
| DT-B | 0,0436 / 0,0912 / 0,0590 / 0,8754 | 0,00000000 | 0,0428 / 1,0000 / 0,0821 / 0,0428 |
| RF-B | 0,1667 / 0,0019 / 0,0037 / 0,9569 | 0,08000000 | 0,0518 / 0,5009 / 0,0940 / 0,5863 |
| LGBM-B | 0,0000 / 0,0000 / 0,0000 / 0,9572 | 0,08737783 | 0,0625 / 0,3408 / 0,1056 / 0,7529 |

Ở ngưỡng 0,5, LR-B bỏ sót cả 537 đơn trễ. Ở ngưỡng tối đa F1, LR-B cảnh báo đúng 176 đơn trễ và có Precision 10,22%, Recall 32,77% và F1 15,58%. Với DT-B, ngưỡng tối đa F1 là 0, báo trễ toàn bộ và đạt đúng mức F1 của Baseline tại chế độ tương ứng. Đây là ngưỡng khảo sát Before Tuning trên development. Khả năng xếp hạng và các chỉ số xác suất giữ nguyên khi chỉ đổi ngưỡng.

### Đối chiếu Set B với Set A

Các chênh lệch B − A dưới đây dùng ngưỡng tối đa F1 riêng từng cấu hình cho Precision, Recall và F1. Bảng CSV lưu cả đối chiếu tại 0,5 và thời gian fit/inference theo cặp. Đây là so sánh mô tả trên cùng membership. [Bảng A/B](../../../results/default_models/tables/set_ab_comparison.csv)

| Thuật toán | Δ AP | Δ Precision | Δ Recall | Δ F1 | Δ ROC-AUC | Δ Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | +0,029138 | +0,054923 | -0,348231 | +0,067435 | +0,096583 | -0,000511 |
| Decision Tree | -0,002554 | -0,002885 | +0,273743 | -0,003875 | -0,018774 | +0,082946 |
| Random Forest | +0,008364 | +0,006136 | -0,225326 | +0,007960 | +0,031344 | +0,003382 |
| LightGBM | +0,009582 | +0,016795 | -0,385475 | +0,019630 | +0,061885 | +0,000442 |

Logistic Regression tăng AP nhiều nhất khi bổ sung các biến Set B. LightGBM và Random Forest cũng tăng AP. DT-B giảm AP và Brier tăng từ khoảng 0,041625 lên 0,124571. Logistic B và LightGBM B tăng Precision nhưng giảm Recall ở ngưỡng tối đa F1 so với cấu hình A tương ứng, do điểm vận hành ở mỗi cấu hình được chọn riêng. Random Forest B tăng AP với chi phí fit, inference và dung lượng cao hơn rõ rệt. Khác biệt này chưa xác định đóng góp nhân quả của feature hay ý nghĩa thống kê. Điều kiện khả dụng của Set B vẫn áp dụng.

## 4. Benchmark và tài nguyên

Python 3.12.10 x64 trong `.venv`, 18 phụ thuộc đúng pin, `pip check` đạt, CPU Intel Core i5-1135G7 trên Windows 11. Dùng `time.perf_counter()`. Fit đo một lượt, tách preprocessing với estimator. Inference dùng batch 12.541 đơn trong RAM, 31 lượt đo sau ba warm-up, báo median. Cột end-to-end là transform cộng predict_proba, cột model-only dùng đầu vào đã transform. Thời gian mỗi đơn trong CSV suy ra từ batch. Pipeline bytes là model và preprocessing nén, threshold có dung lượng riêng trong manifest. Baseline dùng kết quả đo đã nghiệm thu với đầu vào kỹ thuật và preprocessing không áp dụng. [Runtime CSV](../../../results/default_models/tables/runtime_comparison.csv) · [Biểu đồ thời gian](../../../results/default_models/figures/05_runtime.png) · [Môi trường](../../../results/default_models/runtime_environment.json)

| Model | Fit prep ms | Fit model ms | Fit tổng ms | End-to-end ms | Model-only ms | Model byte | Pipeline byte |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LR-A | 9,667 | 20,493 | 30,161 | 2,622 | 0,542 | 581 | 1718 |
| DT-A | 7,337 | 8,719 | 16,056 | 1,554 | 0,410 | 4109 | 4904 |
| RF-A | 8,402 | 843,012 | 851,414 | 55,881 | 54,477 | 617340 | 618135 |
| LGBM-A | 2,525 | 157,218 | 159,744 | 21,579 | 19,714 | 132973 | 133731 |
| LR-B | 29,136 | 56,299 | 85,435 | 4,178 | 0,538 | 630 | 2036 |
| DT-B | 26,854 | 413,173 | 440,028 | 4,351 | 2,340 | 187682 | 188587 |
| RF-B | 26,285 | 8796,957 | 8823,241 | 222,449 | 231,430 | 35406098 | 35407003 |
| LGBM-B | 5,661 | 216,515 | 222,177 | 21,992 | 19,362 | 150198 | 151023 |

Tám cấu hình chính thức hoàn tất dưới 300 giây mỗi cấu hình. Ghi nhận **0 warning, 0 lỗi**. Windows dùng một tiến trình khởi chạy `.venv` rồi tạo tiến trình Python thực thi. Phép đo RAM ban đầu chỉ ghi nhận tiến trình khởi chạy nên không xác minh được peak RSS của tám lượt chính thức. Cột đó được ghi riêng là launcher và giá trị peak RSS của Python để trống. Đã sửa bộ giám sát lấy PID từ Python worker và kiểm chứng riêng **RF-B** trong đầu ra tách biệt vì đây là cấu hình có fit lâu nhất và artifact lớn nhất. Peak working set của lượt xác minh là **450.248.704 byte (429,4 MiB)**, dưới trần 8 GiB. [Trạng thái và warning](../../../results/default_models/tables/training_status.csv) · [Bằng chứng kiểm tra RAM RF-B](../../../results/default_models/resource_verification_rf_b.json)

## 5. Artifact, kiểm thử và tính toàn vẹn

- Mỗi thư mục `models/before_tuning/<Model ID>/` lưu model, preprocessing, threshold, metadata và bằng chứng theo cấu hình. Manifest gắn hash dataset, Train/Validation, config, model, preprocessing và threshold, lưu class order, phiên bản thư viện, seed, class weight, allowlist và hyperparameters. Cả tám CSV cấp đơn và file joblib đều lưu local theo quy tắc Git ignore. TASK 09 dùng đầu ra riêng để bảo toàn artifact Before Tuning. [Manifest tổng hợp](../../../results/default_models/tables/artifact_manifest.csv) · [Ví dụ LR-B](../../../models/before_tuning/LR-B/manifest.json)
- Chạy lại **20/20 kiểm thử hồi quy** các module thiết kế thực nghiệm liên quan. Xác minh tích hợp **8/8** cấu hình bằng nạp model và preprocessing, chạy lại đủ 12.541 xác suất mỗi cấu hình, đối chiếu dự báo đã lưu, độc lập tính AP, ROC-AUC, PR-AUC hình thang, Brier, hai ngưỡng và confusion matrix. Kiểm tra trung vị và thống kê scaler từ Effective Train, giữ weekend nhị phân và đúng vị trí missing cho LightGBM. **64 mục manifest** khớp SHA-256. [Kiểm chứng tích hợp](../../../tests/verify_default_models.py)
- Lượt xác minh RF-B tái lập **8/8 tệp xác định** theo SHA-256, gồm model, preprocessing, dự báo, threshold, metrics, PR, ROC và manifest. Giữ runtime chính thức riêng. Phạm vi tái lập huấn luyện chỉ gồm RF-B. Bảy cấu hình còn lại được kiểm chứng bằng artifact và dự báo. [Kết quả xác minh RF-B](../../../results/default_models/resource_verification_rf_b.json)
- Rà 173 tệp có trước TASK 08. Có **161 tệp khớp byte** và 12 cập nhật có chủ đích về tài liệu, registry, ignore và hàm kiểm tra đầu vào fit dùng chung. Feature Dataset, target, allowlist, protocol config, membership, purge, Test Access Policy và bằng chứng EXP-01 giữ nguyên. Test Guard từ chối truy cập. Không có Final Test, kết quả Test hoặc Selection Manifest. Thư mục xác minh tạm đã tự thu hồi. Rà workspace không còn đầu ra tạm cần dọn.

## 6. Trạng thái bàn giao

DEC-062–DEC-064 đã LOCKED theo phê duyệt về quy trình quản lý. Có **64 LOCKED**, **12 RESOLVED**, **2 DEFERRED**. W15 tiếp tục tại TASK 13, W16 tiếp tục tại TASK 16, mã kế tiếp **DEC-065**. Không có quyết định nghiên cứu mới cần duyệt. Giữ DEC-057 và Test Lock. Git nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`, index trống. Working tree lưu thay đổi local theo DEC-030–DEC-032. TASK 09 chưa bắt đầu. [Decision Log](../../decisions/DECISION_LOG.md) · [Experiment Registry](../../../results/experimental_design/tables/experiment_registry.csv) · [Mã chạy](../../../src/training/run_default_models.py) · [Mã xuất bảng và hình](../../../src/training/default_summary.py)

## 7. Nghiệm thu và đóng local

Ngày 2026-12-10, sinh viên nghiệm thu tám cấu hình, kết quả Effective Validation, artifact, benchmark và phạm vi tái lập. Giữ bằng chứng 20/20 kiểm thử, 8/8 đối chiếu dự báo và tái lập RF-B khớp 8/8 tệp. Đã kiểm tra lại 64/64 hash manifest, Baseline, Test Lock và môi trường. Cleanup xóa 0 tệp, giải phóng 0 byte. Tám lượt chính thức giữ cờ peak RSS chưa xác minh theo nghiệm thu. Kết quả 429,4 MiB thuộc riêng lượt kiểm chứng RF-B. Trạng thái `APPROVED` và hash xuất bản đóng được lưu riêng để bảo toàn nội dung định lượng và manifest kỹ thuật Before Tuning. TASK 09 được phép bắt đầu theo DEC-062. [Hồ sơ nghiệm thu EXP-02](../../../results/default_models/approval.json)
