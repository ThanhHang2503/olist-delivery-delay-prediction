# Báo cáo TASK 07 — Majority Class Baseline

**CLOSED_LOCAL sau PASS — APPROVED.** Sinh viên đã nghiệm thu EXP-01, gồm Baseline dùng chung A/B, metric, ngưỡng, model artifact, benchmark và tái lập. Kết quả Effective Validation là **AP 0,042820** và **ROC-AUC 0,50**. Test vẫn **LOCKED**. TASK 10 giữ hai ngưỡng và liên kết model khi khóa Selection Manifest.

## 1. Căn cứ, môi trường và điều kiện đầu vào

Đã đọc lại bản đăng ký đề tài và hình yêu cầu đồ án trong thư mục căn cứ. Hai tài liệu quy định Baseline cho phân loại và đánh giá có thể tái lập. Đối chiếu bản đăng ký về Majority Class, chia theo thời gian và chỉnh ngưỡng trên Validation cùng các quyết định đã duyệt về AP và bốn mô hình tiếp theo. Đã rà README, MASTER CONTEXT, roadmap, Decision Log, Research Design, Traceability, Risk Register, Data Card, Data Dictionary, Feature Specification, Feature Availability, giao thức, registry, cấu hình, Test Access Policy và báo cáo TASK 00–06. Hai tệp căn cứ tiếp tục lưu local. [Tài liệu căn cứ](../../references/README.md) · [Giao thức](../../experimental_protocol.md) · [Báo cáo TASK 06](../task_06/TASK_06_REPORT.md)

Python **3.12.10 x64** trong `.venv`, **18 phụ thuộc** đúng phiên bản đã ghim, `pip check` đạt, seed **42**. Chạy CPU Intel Core i5-1135G7 trên Windows 11, giới hạn hai luồng. Feature Dataset và Split Manifest ở trạng thái APPROVED. Theo thống kê đã nghiệm thu, cohort có **96.470** đơn × **11** cột, **7** đặc trưng ứng viên, **6.534** đơn trễ và **89.936** đơn đúng hoặc sớm hạn, tỷ lệ **6,77%**. SHA-256 toàn tệp khớp `8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4`. [Manifest dữ liệu](../../../results/feature_engineering/tables/feature_dataset_manifest.csv) · [Môi trường đo](../../../results/baseline/runtime_environment.json)

| Tập | Nominal | Purge | Effective | Trễ | Đúng hoặc sớm hạn |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 67.529 | 3.100 | 64.429 | 4.387 | 60.042 |
| Validation | 14.470 | 1.929 | 12.541 | 537 | 12.004 |
| Test | 14.471 | — | LOCKED | — | — |

Membership duy nhất theo `order_id`, không overlap. Đã đối chiếu hash nominal, effective, purge và CV với TASK 06. Development Guard chỉ cấp hàng eligible cho `train` hoặc `holdout_selection`. SHA-256 dưới đây tính trên chuỗi ID có thứ tự, UTF-8, mỗi ID kết thúc bằng LF và không có header. [Bảng purge development](../../../results/experimental_design/tables/development_label_purge_summary.csv) · [Artifact Manifest](../../../models/baseline/artifact_manifest.json)

| Membership | SHA-256 danh sách có thứ tự |
| --- | --- |
| Effective Train | `904302933b08e05e1c7483777e10112faff46ee7d215fe57ec61005b221bc989` |
| Effective Validation | `201fc85c165dc16d5f8d10e0b4c9735476787a11177067e70e6c0c45fb1d06b4` |

## 2. Fit và dự báo EXP-01

Một lượt fit nghiên cứu chính thức bằng `DummyClassifier(strategy="prior", random_state=42)` trên đúng **64.429** nhãn Effective Train. Đầu vào API là một cột kỹ thuật toàn số 0 kiểu uint8, độc lập với ID, timestamp và nhãn. Dùng một Baseline cho cả A/B. Không dùng class weight, SMOTE, tuning, imputation, scaling, preprocessing học được, calibration hoặc refit. Cả 5.029 đơn purge đều nằm ngoài fit và dự báo. Mean/Std AP của CV ghi **N/A** vì EXP-01 không chạy CV. [Mã huấn luyện](../../../src/training/train_baseline.py)

Lớp theo thứ tự `[0, 1]`, với prior `[0.9319095438389545, 0.06809045616104549]` có tổng bằng 1. Lớp đa số là 0. Tất cả **12.541** điểm Effective Validation đều bằng **0,06809045616104549** cho lớp 1, tính từ `4.387 / 64.429`. Dự báo khớp ID, nhãn và thứ tự membership. Không phát hiện giá trị rỗng, trùng hoặc ngoài miền [0,1]. CSV chứa ID, nhãn, xác suất và hai nhãn dự báo, lưu tại `results/baseline/predictions/effective_validation_predictions.csv` và được Git bỏ qua. [Bảng prior](../../../results/baseline/tables/baseline_prior.csv)

## 3. Kết quả thực nghiệm trên Effective Validation

| Chỉ số | Ngưỡng 0,5 | Ngưỡng tối đa F1 0,06809045616104549 |
| --- | ---: | ---: |
| Average Precision | 0,042820 | 0,042820 |
| Precision | 0 theo quy ước | 0,042820 |
| Recall | 0 | 1,000000 |
| F1-score | 0 | 0,082123 |
| Accuracy | 0,957180 | 0,042820 |
| ROC-AUC | 0,500000 | 0,500000 |
| PR-AUC hình thang | 0,521410 | 0,521410 |
| Brier Score | 0,041625 | 0,041625 |
| TN / FP / FN / TP | 12.004 / 0 / 537 / 0 | 0 / 12.004 / 0 / 537 |

Ở ngưỡng 0,5, mẫu số của Precision bằng 0 vì không có cảnh báo dương. Giao thức báo Precision bằng 0 và ghi `precision_defined=False`. DEC-056 kiểm tra hai ứng viên 0,5 và giá trị score duy nhất. Quy tắc `score >= threshold` đưa toàn bộ đơn vào lớp 1 khi threshold đúng bằng prior. Chọn ngưỡng tối đa F1 trên Effective Validation, ưu tiên Precision cao hơn và sau đó threshold cao hơn nếu hòa F1. Số liệu khớp phép đếm độc lập và công thức toán học. Dùng AP đầy đủ `0.042819551869866836` cho phép so sánh sau này. [Metrics](../../../results/baseline/tables/baseline_metrics.csv) · [Đối chiếu ngưỡng](../../../results/baseline/tables/threshold_comparison.csv) · [Confusion Matrix](../../../results/baseline/tables/confusion_matrix.csv)

### Giới hạn của Baseline

Ở ngưỡng 0,5, tỷ lệ đúng cao đến từ 12.004 đơn thuộc lớp đa số và cả 537 đơn trễ đều bị bỏ sót. Ngưỡng tối đa F1 gửi cảnh báo cho mọi đơn, đạt Recall 100% và phát sinh 12.004 cảnh báo nhầm. Khi score bằng nhau, mọi cặp trễ và đúng hạn hòa thứ hạng, nên ROC-AUC là 0,50. AP bằng tỷ lệ dương `537 / 12.541`. PR-AUC hình thang nối tuyến tính điểm `(recall=1, precision=0,042820)` với mút quy ước `(0, 1)`, cho `(1 + 537 / 12.541) / 2 = 0,521410`. Giá trị này phản ánh phép nội suy. Cả AP, ROC-AUC, PR-AUC hình thang và Brier giữ nguyên khi đổi ngưỡng vì vector score không đổi. Brier độc lập là `[537 × (1 − p)² + 12.004 × p²] / 12.541`, với `p` là prior Train. [Dữ liệu PR](../../../results/baseline/tables/pr_curve.csv) · [Dữ liệu ROC](../../../results/baseline/tables/roc_curve.csv)

Train nominal có 7,83% đơn trễ, giảm còn 6,81% sau purge. Validation nominal có 4,31%, còn 4,28% sau purge. Khác biệt tỷ lệ đã xuất hiện giữa hai giai đoạn nominal và thay đổi sau khi áp dụng maturity. Trong Train, tỷ lệ trễ ở 3.100 đơn purge là 29,13% theo audit đã nghiệm thu, cho thấy nguy cơ chọn lọc nhóm giao nhanh. Đây là quan sát về tỷ lệ lớp giữa các giai đoạn và nhóm, chưa đủ xác định nguyên nhân hoặc concept drift. Mốc giao thực tế là proxy cho Label Availability. Baseline học một prior cho cả tập, nên đóng vai trò mốc chung đo chênh lệch AP của A/B. Chưa có so sánh với Logistic Regression, Decision Tree, Random Forest hay LightGBM. [Audit purge development](../../../results/experimental_design/tables/development_label_purge_summary.csv)

## 4. Chi phí đo và artifact

| Phép đo | Mẫu mỗi batch | Số lần đo | Thời gian đo |
| --- | ---: | ---: | ---: |
| Fit | 64.429 | 1 | 2,788 ms |
| Predict_proba và lấy cột lớp 1 | 12.541 | 31 | 0,387 ms |
| Áp dụng ngưỡng trên vector xác suất có sẵn | 12.541 | 31 | 0,0098 ms |
| Inference gồm predict_proba và gán nhãn ở 0,5 | 12.541 | 31 | 0,395 ms |
| Inference gồm predict_proba và gán nhãn ở ngưỡng tối đa F1 | 12.541 | 31 | 0,396 ms |

Inference đo bằng `time.perf_counter()` trên batch đã ở RAM, lấy median của 31 lượt sau 3 warm-up. Bình quân suy ra từ median khoảng **31,5 ns/đơn** ở cả hai ngưỡng, đây là throughput chia theo batch. Phép đo không bao gồm đọc dữ liệu, dựng ma trận kỹ thuật, I/O hay preprocessing. Fit đo một lượt và không warm-up. Runtime là quan sát trên máy chạy, lưu riêng khỏi các kết quả xác định. Dung lượng `baseline.joblib` là **418 byte**. [Runtime Metrics](../../../results/baseline/tables/runtime_metrics.csv) · [Môi trường đo](../../../results/baseline/runtime_environment.json)

`models/baseline/baseline.joblib` lưu cục bộ với SHA-256 `5545fd94c53045117984d2e6532b8034bf443c04859ea20beaea5208d17a556d`. `threshold.json` gắn hash model, Effective Validation, split manifest và protocol. Ngưỡng chính là **0,5** theo DEC-059. Mục `max_f1_development` lưu ngưỡng đối chứng **0,06809045616104549**. Cả bộ ở trạng thái `APPROVED`. Preprocessing là `not_applicable`. TASK 10 bảo toàn hai giá trị khi khóa Selection Manifest. Nếu Final Test báo cáo hai chế độ, cả hai dùng ngưỡng đã định trên development. [Threshold Artifact](../../../models/baseline/threshold.json) · [Model Metadata](../../../models/baseline/model_metadata.json) · [Artifact Manifest](../../../models/baseline/artifact_manifest.json)

Metadata và manifest đổi SHA-256 do chuyển `PENDING_TASK07_APPROVAL` sang `APPROVED` và cập nhật hash, dung lượng của các tệp liên kết.

| Tệp | SHA-256 trước | SHA-256 sau |
| --- | --- | --- |
| [threshold.json](../../../models/baseline/threshold.json) | `3db6c26c029194e313a9857671f9da2cfd0cad0dc3bf55686bb0424efb60c267` | `885e420dc22bc42bbd3e68cbe0e9b7b7a5bf52f916fea9cf183fccfc45ef78f0` |
| [model_metadata.json](../../../models/baseline/model_metadata.json) | `6e5c95514478becf25e776192a6a93fb3fee79bfd986dbea2006f81c8b123793` | `180831d82c43c00dfb9ca7114ac17082cbe0e5acb8acbdc5687fd4dd003ff495` |
| [artifact_manifest.json](../../../models/baseline/artifact_manifest.json) | `d76361e3151ba45a37de9291d0f284b3d09abaab1959472229829a48b1e18bb1` | `13119f96d514050175b4013786dae28ddbdff40e64c94675aebd0aaf0b033933` |
| [baseline_manifest.csv](../../../results/baseline/tables/baseline_manifest.csv) | `9b557ec68c145cec42ce2ad3cdba4fbbfb9602635c5e94f8e9f042b1361b8518` | `ab507bb4b6493469eb20ce6b6ff55662a65c02f320a773c2659c6891d2aabcf6` |

Benchmark chính thức dùng batch 12.541 đơn. Số **31,5 ns/đơn** là bình quân từ batch. TASK 08–09 kế thừa module benchmark và ghi rõ phạm vi preprocessing khi so sánh inference. [Mã benchmark](../../../src/training/benchmark.py)

## 5. Kiểm thử và tái lập

- **51/51 unit test đạt**, gồm 47 test TASK 04–06 và 4 test Baseline. Các assertion của DEC-057 đã cập nhật theo yêu cầu B vượt cả hai đối chứng. Unit test dùng fixture cho các thuật toán khác, và không fit bốn mô hình nghiên cứu trên dữ liệu Olist.
- Kiểm chứng độc lập từ nhãn development do Guard cấp và membership gốc bằng phép đếm, tỷ lệ lớp, công thức F1/Brier, các điểm PR/ROC, nhãn ở hai ngưỡng và từng dòng dự báo Validation. Test Guard thực từ chối yêu cầu mở Final Test trước khi đọc hàng, không có access log.
- **15 tệp kết quả xác định khớp byte và SHA-256** giữa lượt chính thức và **hai** lượt tái lập ở thư mục riêng, chạy qua hai tiến trình mới. Phạm vi gồm class prior, dự báo, ngưỡng, metrics, confusion matrix, dữ liệu đường cong, ba hình, joblib, metadata và manifest. Hai lượt xác minh không phải cấu hình hay fit nghiên cứu bổ sung.
- Rà SHA-256 của 149 tệp có trước TASK 07. Có **136 tệp khớp byte**, gồm dữ liệu và các kết quả đã nghiệm thu TASK 02–06, cohort, target, Feature Set, config APPROVED, Test Access Policy, split, CV và purge. Các thay đổi trong 13 tệp còn lại thuộc tài liệu quản lý, quy tắc ignore, hàng EXP-01 trong Experiment Registry và mã cùng fixture của DEC-057.

Chạy kiểm thử và tái lập từ thư mục dự án. Lệnh xác minh giữ nguyên artifact chính thức và dùng đầu ra tách biệt.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -X utf8 tests/verify_baseline.py
```

## 6. Quyết định, sản phẩm và trạng thái bàn giao

DEC-057 đã ghi nhận phê duyệt bổ sung của sinh viên. Xếp hạng A/B riêng trên Effective Validation. Ứng viên chính Set B phải vượt cả Baseline và đối chứng tốt nhất Set A theo AP. Nếu không đủ điều kiện, trình sinh viên quyết định. Không refit hoặc calibration sau lựa chọn. TASK 07 chưa chọn mô hình chính. Tổng cộng **61 LOCKED**, **12 RESOLVED**, **2 DEFERRED**. W15 và W16 giữ nguyên, mã tiếp theo **DEC-062**. Không có quyết định mới cần phê duyệt. [Decision Log](../../decisions/DECISION_LOG.md) · [Experiment Registry](../../../results/experimental_design/tables/experiment_registry.csv)

| Sản phẩm | Đường dẫn |
| --- | --- |
| Mã thực nghiệm và đo thời gian | [Train Baseline](../../../src/training/train_baseline.py) · [Benchmark](../../../src/training/benchmark.py) · [Xuất bằng chứng](../../../src/training/baseline_outputs.py) |
| Bảng và chữ ký kết quả | [Manifest tổng hợp](../../../results/baseline/tables/baseline_manifest.csv) · [Bảng kết quả](../../../results/baseline/tables/baseline_metrics.csv) · [Runtime](../../../results/baseline/tables/runtime_metrics.csv) |
| Biểu đồ | [Confusion Matrix](../../../results/baseline/figures/01_confusion_matrix.png) · [PR Curve](../../../results/baseline/figures/02_precision_recall_curve.png) · [ROC Curve](../../../results/baseline/figures/03_roc_curve.png) |
| Model và threshold | [Artifact Manifest](../../../models/baseline/artifact_manifest.json) · [Threshold](../../../models/baseline/threshold.json) |
| Kiểm thử | [Unit Test](../../../tests/test_baseline.py) · [Xác minh độc lập và tái lập](../../../tests/verify_baseline.py) |

Git nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`, index trống. Working tree lưu các thay đổi local của TASK 02–07 theo DEC-030–DEC-032. File cấp đơn, membership, joblib và hai tài liệu căn cứ tiếp tục được bỏ qua. TASK 08 chưa bắt đầu. [AI Use Log](../../ai_use_log.md) · [Contribution Log](../../contribution_log.md)

## 7. Dọn dẹp và xác minh sau nghiệm thu

- **Cleanup** — Rà toàn workspace ngoài các thư mục runtime và quản lý môi trường được bảo vệ. Đối chiếu 94 CSV, PNG và model theo nội dung, không phát hiện bản trùng, cache, log, tệp tạm hoặc thư mục rỗng cần xóa. **0 tệp, 0 byte**. Giữ chín CSV nguồn, dữ liệu và membership, model và dự báo chính thức, benchmark, bảng và hình, mã, kiểm thử, nhật ký, báo cáo, môi trường và tài liệu căn cứ.
- **Kiểm thử** — Chạy lại **51/51 unit test**. Kiểm chứng độc lập đạt cho prior, AP, hai confusion matrix, ngưỡng, membership và hash liên kết. Xác suất của model nạp lại khớp vector dự báo đã nghiệm thu. Model 418 byte và benchmark chính thức giữ nguyên. `pip check` đạt với Python 3.12.10 x64 và 18 phiên bản đã ghim.
- **Tái lập** — Hai tiến trình dùng hai thư mục riêng tạo lại **15/15 đầu ra khớp SHA-256** với bộ chính thức sau đồng bộ APPROVED. Báo cáo năm phép đo runtime lấy từ lượt chính thức. Mã tái lập dùng trạng thái trong manifest chính thức cho đầu ra xác minh. Artifact model chính thức và prediction vector không bị ghi đè.
- **Toàn vẹn** — Đối chiếu audit 149 tệp từ trước TASK 07, gồm **136 tệp giữ nguyên byte** và **13 cập nhật có chủ đích**. Dữ liệu và kết quả TASK 02–06, config, cohort, target, Feature Set, Test policy và split/CV/purge giữ nguyên. Bốn thay đổi hash của metadata và manifest Baseline được ghi ở mục 4. Các đầu ra định lượng và benchmark giữ nguyên byte.
- **Test và Git** — Test Guard thực từ chối truy cập trước khi đọc hàng. Test vẫn LOCKED, chưa có phiên đánh giá, prediction, metric mới hay Selection Manifest chính thức. Bốn thuật toán nghiên cứu chưa chạy trên Olist. Git index trống, giữ thay đổi local; chỉ dùng Git để kiểm tra. TASK 08 chờ phê duyệt.
