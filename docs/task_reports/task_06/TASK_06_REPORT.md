# Báo cáo TASK 06 — Thiết kế thực nghiệm, chia theo thời gian và chống rò rỉ

**CLOSED_LOCAL sau nghiệm thu PASS — APPROVED.** Split/CV đã khóa, giữ nguyên Feature Dataset và cohort. **Test vẫn LOCKED.** TASK 06 chỉ fit estimator và preprocessing trên fixture giả lập để kiểm thử.

## 1. Điều kiện đầu vào và môi trường

TASK 00–01 CLOSED, TASK 02–05 CLOSED_LOCAL. Khi triển khai có 45 quyết định LOCKED, 9 mục RESOLVED, 5 mục DEFERRED. Sau nghiệm thu lần lượt là 61, 12 và 2. Nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`. Feature Dataset APPROVED có 96.470 đơn × 11 cột, trong đó 6.534 nhãn trễ và 89.936 nhãn 0. Có 1.166 ô feature thiếu trên 1.150 đơn. SHA-256 `8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4`. Khớp kiểm tra upstream TASK 02–05. [Feature Dataset Manifest](../../../results/feature_engineering/tables/feature_dataset_manifest.csv)

Windows 11 AMD64 build 26300, Intel Core i5-1135G7, 8 luồng logic, 23,69 GiB RAM, Python 3.12.10 x64 trong `.venv`. Giữ 13 phiên bản cũ, bổ sung scikit-learn 1.7.2, LightGBM 4.6.0, SciPy 1.16.3, joblib 1.5.2 và threadpoolctl 3.6.0. Các wheel tương thích đã cài trong môi trường dự án. `pip check` đạt. [Phiên bản và môi trường](../../../results/experimental_design/environment_observed.json) · [Requirements](../../../requirements.txt)

## 2. Kết quả TASK 06.1–06.17

| Mục | Kết quả | Bằng chứng |
| --- | --- | --- |
| 06.1 | Xác minh mốc khóa, dataset và bộ kiểm thử TASK 04–05. | Mục 1 và 7 |
| 06.2 | Chia đúng số tham chiếu 67.529 / 14.470 / 14.471. Không trùng nhóm giữa các tập. | [Split Summary](../../../results/experimental_design/tables/split_summary.csv) |
| 06.3 | Purge nghiêm ngặt. Đo 0/1/3/7 ngày với development. | [Delay sensitivity](../../../results/experimental_design/tables/label_delay_sensitivity.csv) |
| 06.4 | Phân bố nhãn, thời gian, độ phủ và miền của bảy biến trên Train/Validation. | [Coverage](../../../results/experimental_design/tables/development_feature_coverage.csv) |
| 06.5 | So 3/4/5 fold. Chọn ứng viên 4 expanding fold và kiểm tra maturity, lớp, overlap. | [CV Alternatives](../../../results/experimental_design/tables/cv_alternatives.csv) |
| 06.6 | Factory có imputation/scale riêng, giới hạn fit trên training subset. | [Preprocessing](../../../src/experimental_design/preprocessing.py) |
| 06.7 | 8 cấu hình ML trên A/B theo lịch trial và membership chung. | [Set Protocol](../../../results/experimental_design/tables/feature_set_protocol.csv) |
| 06.8 | Dummy prior và 4 factory, có xác suất lớp dương trong kiểm thử fixture. | [Cấu hình](../../../configs/experimental_protocol.json) |
| 06.9 | Lịch lấy mẫu có seed, tổ hợp hợp lệ, quy định lưu lỗi và timeout. | [Search Space](../../../results/experimental_design/tables/model_and_evaluation_protocol.json) |
| 06.10 | Chế độ none/balanced trên tập fit. Giữ ghi nhận rủi ro xác suất. | [Giao thức](../../experimental_protocol.md) |
| 06.11 | AP, PR-AUC hình thang và chỉ số phụ với test tính tay. | [Metrics](../../../src/experimental_design/evaluation.py) |
| 06.12 | F1 trên Effective Validation, báo thêm 0,5 và kiểm tra hòa điểm. | [Threshold](../../../src/experimental_design/evaluation.py) |
| 06.13 | Cổng hợp lệ/vượt baseline, AP chính, dải gần hòa và tie-break. | [Giao thức](../../experimental_protocol.md) |
| 06.14 | Thiết kế Error Analysis, Sensitivity, Ablation và What-if. | [Experiment Registry](../../../results/experimental_design/tables/experiment_registry.csv) |
| 06.15 | Test Lock mặc định, hash model/preprocessor/threshold, một lần truy cập được duyệt. | [Test Guard](../../../src/experimental_design/test_guard.py) |
| 06.16 | Ghi môi trường và pin, seed 42, 1 trial, tối đa 2 luồng. | [Môi trường](../../../results/experimental_design/environment_observed.json) |
| 06.17 | Unit test, kiểm chứng độc lập và hai thư mục tái lập. | [Verifier](../../../tests/verify_experimental_design.py) |

## 3. Split, purge và độ phủ trên development

| Phân vùng | Nominal | Khoảng timestamp đặt | Effective | Purged |
| --- | ---: | --- | ---: | ---: |
| Train | 67.529 (70%) | 2016-09-15 12:16:38 đến 2018-04-15 20:12:35 | 64.429 | 3.100 (4,59%) |
| Validation | 14.470 (xấp xỉ 15%) | 2018-04-15 20:17:11 đến 2018-06-21 08:29:29 | 12.541 | 1.929 (13,33%) |
| Test khóa | 14.471 (xấp xỉ 15%) | 2018-06-21 08:41:07 đến 2018-08-29 15:00:37 | Đánh giá sau mở khóa | Chưa dùng để phân tích |

Mốc 2018-04-15 20:17:11 và 2018-06-21 08:41:07 đều có một đơn tại timestamp ranh giới. Không có đơn dịch do trùng. Lúc đánh giá Test, đề xuất dùng nhãn đã quan sát trong snapshot khóa trên mọi ID hợp lệ. Không đặt ngày chốt giả định và không loại vì đơn giao lâu. Kiểm tra Test hiện chỉ dùng khóa, thời gian, số lượng và hash. [Ranh giới](../../../results/experimental_design/tables/split_boundary_audit.csv) · [Split SHA-256](../../../data/splits/split_manifest.json)

Train nominal có 5.290 giao trễ (7,83%), Effective Train 4.387 (6,81%). Validation nominal có 624 giao trễ (4,31%), Effective Validation 537 (4,28%). 903 đơn trễ bị purge ở Train, 87 ở Validation. Thời gian giao median ở Train bị purge là 18,06 ngày so với 11,27 ngày ở Effective Train. Ở Validation là 10,74 so với 8,49 ngày. Các đơn giao lâu dễ bị purge hơn, nên đây là thay đổi mẫu theo khả dụng nhãn. Delay 7 ngày giả lập nâng số bị purge lên 5.064 Train và 3.588 Validation. Giữ toàn cohort nguồn. [Nhãn và purge](../../../results/experimental_design/tables/development_label_purge_summary.csv) · [Phân bố theo tháng](../../../results/experimental_design/tables/development_monthly_audit.csv)

Set A đủ toàn bộ trên cả hai tập hiệu lực. Set B đủ bảy cột ở 63.632/64.429 Train (98,76%) và 12.416/12.541 Validation (99,00%). Không loại riêng đơn thiếu. Effective Train/Validation có median khoảng cách 444,01/380,15 km và median phí 16,60/18,23 BRL. Kết quả thể hiện khác biệt phân bố mô tả, chưa suy ra concept drift hay tác động lên mô hình. Không phát hiện feature ngoài miền trong development. [Độ phủ và phân vị](../../../results/experimental_design/tables/development_feature_coverage.csv)

## 4. Expanding CV

| Fold | Mốc validation fold | Train hiệu lực | Train purge | Validation hiệu lực | Validation trễ |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | 2017-09-26 10:30:40 | 24.136 | 1.635 | 9.664 | 626 |
| 2 | 2017-11-24 15:43:35 | 32.569 | 2.866 | 9.665 | 932 |
| 3 | 2018-01-08 12:23:30 | 42.246 | 2.854 | 9.664 | 721 |
| 4 | 2018-02-19 13:39:17 | 51.051 | 3.713 | 9.665 | 1.171 |

Ba fold có 784–1.507 nhãn dương mỗi validation fold. Năm fold có 347–1.050. Đề xuất bốn fold để lấy thêm một giai đoạn so với ba fold và ít tốn chi phí hơn năm fold, vẫn có ít nhất 626 nhãn dương. Không chọn theo hiệu suất. Validation fold đã nằm trong Effective Train ở thời điểm đóng tuning, nên không purge thêm trên 4 đoạn validation khi delay chính bằng 0. Phần train từng fold vẫn bị purge theo mốc validation của fold. Tất cả kiểm tra overlap, hai lớp và thời gian đạt. [Fold Summary](../../../results/experimental_design/tables/cv_fold_summary.csv) · [CV Leakage Audit](../../../results/experimental_design/tables/cv_leakage_audit.csv) · [Hình temporal split, purge và CV](../../../results/experimental_design/figures/temporal_design.png)

## 5. Thiết kế mô hình, tìm kiếm và đánh giá

A Confirmed 2 biến đối chứng, B Extended 7 biến nghiên cứu chính có điều kiện. Dùng cùng cohort, Effective Train/Validation, folds, chính sách maturity, ngân sách và cách chọn. Baseline prior dùng chung. Logistic dùng Median và StandardScaler, giữ cờ cuối tuần nhị phân. Decision Tree và Random Forest dùng Median, không scale. LightGBM dùng Missing native chính và Median làm phương án đối chứng nếu duyệt. [Ma trận A/B](../../../results/experimental_design/tables/feature_set_protocol.csv) · [Factory và mặc định](../../experimental_protocol.md#preprocessing-feature-set-và-mô-hình)

Ngân sách 8/12/12/16 trial theo Logistic/DT/RF/LightGBM mỗi Set mỗi chế độ trọng số, xấp xỉ **768 fit CV, tối đa 793 fit lõi** gồm các đối chứng và fit ứng viên trên Effective Train. Các ước tính CPU/RAM, timeout và điều kiện lưu trial thất bại nằm trong giao thức. Không phát sinh chạy tuning thật. Dùng AP làm chính, phân biệt PR-AUC hình thang, báo Recall, Precision, F1, Accuracy, ROC-AUC, Brier, Confusion Matrix và chi phí. Đề xuất chọn threshold tối đa F1 trên Effective Validation, giữ mốc 0,5 và tie-break được định nghĩa trước. Đề xuất dải AP gần hòa 0,005 và ưu tiên CV ổn định. Không refit sau lựa chọn để giữ nhất quán preprocessing, xác suất và threshold. [Giao thức và ngân sách](../../experimental_protocol.md) · [Cấu hình máy đọc được](../../../results/experimental_design/tables/model_and_evaluation_protocol.json)

## 6. Test Lock, phân tích bổ sung và rủi ro

Thứ tự EXP-01–05 trên development, khóa model/preprocessor/threshold tại TASK 10, đến EXP-10/TASK 11 khi sinh viên duyệt mở Test. Các phân tích Error, Sensitivity, Ablation và What-if có khả năng thay đổi quyết định phải thực hiện trên development trước khóa nếu được duyệt. Sau Test, chỉ mô tả mô hình đã khóa. Điều kiện Test Lock ràng buộc hash của feature, split, cấu hình, model, preprocessing và threshold, cùng phê duyệt và nhật ký một lần. [Experiment Registry](../../../results/experimental_design/tables/experiment_registry.csv) · [Test Lock local](../../../data/splits/test_access_policy.json)

TASK 03 đã từng mô tả toàn kỳ. Giai đoạn Test vì vậy đã có mặt trong EDA mô tả trước khi đánh giá được khóa. Không dùng kết quả đó để chọn. Label Availability chỉ có proxy, xử lý purge có thể chọn lọc đơn giao nhanh. Với Set B vẫn có 3 ASSUMED, 2 UNKNOWN. Đánh giá B chỉ có ý nghĩa dự báo khi đặt nếu xác minh được toàn bộ đầu vào đúng cutoff. Test Lock kiểm soát lối chạy phần mềm và nhật ký, không ngăn người dùng có quyền truy cập cục bộ đọc CSV thủ công.

## 7. Kiểm thử, tái lập và sản phẩm

- **40 test đạt** gồm 27 test TASK 04–05 và 13 test TASK 06. Kiểm tra split, timestamp trùng, strict maturity, expanding CV, contract A/B, ngăn fit trên validation/Test, chế độ Missing của LightGBM, estimator factory, metric tính tay, threshold tie-break và Test Lock trên fixture. Chưa huấn luyện, fit preprocessing chính thức, chọn mô hình hoặc chấm điểm Test.
- Đối chiếu độc lập từ CSV bằng thư viện chuẩn cho toàn bộ khóa, maturity, CV membership và độ trễ giả định. Hai lần chạy trong thư mục riêng cho **18 tệp deterministic trùng SHA-256**, gồm CSV membership, bảng audit, PNG, manifest và policy khóa. [Script kiểm chứng](../../../tests/verify_experimental_design.py).
- SHA-256 nominal membership `bcfa06eaccaeb0b656a6361d7aff6cc09257e984dc59c14143cedeec80d9b216`. SHA-256 membership Test (CSV lọc theo thứ tự canonical) `900762d2546eb2d35b80409879b7251966f19a841a1624e4cff6868580efd564`. Hai hash là cấu trúc, không dùng để chấm hiệu suất. [Manifest local](../../../data/splits/split_manifest.json)
- 9 CSV gốc khớp Data Manifest. 8 CSV TASK 02, 13 CSV và 7 PNG EDA, 16 đầu ra TASK 04 và cả 11 đầu ra APPROVED TASK 05 giữ nguyên. Lưu local mọi membership cấp đơn và kiểm tra `.gitignore`. [Hướng dẫn thư mục split](../../../data/splits/README.md)
- Tệp mới gồm [mã thiết kế](../../../src/experimental_design/run_experimental_design.py), [giao thức](../../experimental_protocol.md), [cấu hình](../../../configs/experimental_protocol.json), báo cáo, bộ test, bằng chứng tổng hợp và sơ đồ. Metadata môi trường được lưu riêng. README, MASTER CONTEXT, Roadmap, Decision Log, Risk Register, Requirements Traceability và hai nhật ký đã cập nhật. `.gitignore` bảo vệ split local; `requirements.txt` bổ sung phiên bản cần dùng.

## 8. Quyết định đã khóa

| Mã | Phương án đã duyệt | Phương án thay thế, đánh đổi và tác động |
| --- | --- | --- |
| DEC-046 · LOCKED | Cắt 70/15/15 theo thời gian, chuyển trọn nhóm timestamp tại vị trí cắt sang tập sau. | Cắt đúng chỉ số cho số lượng chính xác nhưng có thể tách nhóm cùng thời điểm. Dịch sang sau bảo toàn thời gian và có thể đổi tỷ lệ nhẹ. Hai mốc hiện chỉ có một đơn mỗi mốc. |
| DEC-047 · LOCKED | Purge khi mốc đặt và giao quan sát không cùng nhỏ hơn cutoff tương ứng. Đối chứng delay 0/1/3/7 ngày. | Không purge giữ nhiều đơn nhưng có nhãn chưa thể quan sát. Điều kiện ≤ dùng nhãn đúng tại mốc với thứ tự sự kiện chưa rõ. Điều kiện < thận trọng hơn, có selection bias. |
| DEC-048 · LOCKED | Effective Train/Validation theo maturity và Test đánh giá hồi cứu trên cohort đã khóa. | Không dùng ngày snapshot suy đoán hoặc loại đơn giao lâu. Kết quả Test về cohort đã giao, việc ghi nhãn thực tế không chứng minh được. |
| DEC-049 · LOCKED | Expanding CV bốn fold trên Effective Train, khởi đầu 40%, purge mỗi train fold, validation fold trưởng thành trước đóng tuning. | 3 fold rẻ và số dương cao hơn nhưng ít mốc; 5 fold tăng fit và fold nhỏ hơn. Bốn fold có 626–1.171 nhãn trễ ở validation. |
| DEC-050 · LOCKED | Median và scale với Logistic, median không scale với DT/RF, Missing native LightGBM. | Median LightGBM là đối chứng nếu duyệt riêng. Native giữ cơ chế xử lý thiếu và tạo khác biệt preprocessing phải ghi nhận. Không fit theo Test hoặc toàn tập. |
| DEC-051 · LOCKED | Cả 4 thuật toán trên A/B, tổng 8 cấu hình ML và 1 baseline dùng chung. | So cùng membership và ngân sách giám sát được tác động thêm feature trên snapshot. Nhiều cấu hình hơn phạm vi A-only, điều kiện cutoff của B vẫn giữ. |
| DEC-052 · LOCKED | Baseline prior không trọng số, bốn estimator và mặc định CPU trong cấu hình. | Dummy most_frequent chỉ cho dự báo cứng dễ gây nhầm khi cần xác suất. Prior từ fit subset có xác suất hằng để đối chiếu AP/Brier. |
| DEC-053 · LOCKED | Seeded sampling 8/12/12/16 trial mỗi Set mỗi mode, AP trên CV. 768 fit CV và 793 fit lõi. | Grid đầy đủ đắt. Mẫu cố định giảm chi phí và công bằng A/B, có thể bỏ sót vùng tốt. Đo thời gian thật ở TASK 09 và ghi mọi trial lỗi. |
| DEC-054 · LOCKED | Cân bằng lớp None/balanced chỉ từ training subset, không SMOTE. | Weight có thể giúp Recall và làm đổi xác suất. Giữ đối chứng không weight và ghi AP, Brier và chi phí. |
| DEC-055 · LOCKED | AP là chính, PR-AUC hình thang báo riêng cùng các chỉ số phụ và chính sách lỗi. | Accuracy đơn lẻ khó diễn giải dưới mất cân bằng. Từ chối kết quả một lớp/NaN cho xếp hạng và ghi Precision không xác định khi thiếu cảnh báo. |
| DEC-056 · LOCKED | Báo threshold 0,5 và tối đa F1 trên Effective Validation, hòa theo Precision rồi ngưỡng cao. | Recall/Precision tối thiểu hoặc chi phí FP/FN cần căn cứ nghiệp vụ. F1 là lựa chọn cân bằng ứng viên, giữ AP cố định theo điểm. |
| DEC-057 · LOCKED | Chọn chính trong B từ cấu hình hợp lệ vượt baseline và đối chứng riêng trong A. Dải gần hòa 0,005 áp dụng trong từng Set. | 0,002/0,010 là lựa chọn nhạy/chấp nhận chênh lớn hơn. 0,005 là dung sai chính sách nửa điểm phần trăm, không là ý nghĩa thống kê. |
| DEC-058 · LOCKED | Đăng ký trước Error Analysis, Sensitivity, Ablation theo ba nhóm và What-if hợp lệ. | Chọn tham chiếu trên development, không retune từng ablation khi cô lập nhóm. Giới hạn suy luận thực tế và giữ W15 DEFERRED. |
| DEC-059 · LOCKED | Giữ roadmap chính, hoạt động có thể đổi quyết định chỉ ở development trước khóa với phê duyệt. Final Test chung một phiên cho chín cấu hình theo hash. | Thay roadmap cần duyệt. Sau TASK 11 chỉ mô tả, không retune. Cơ chế khóa theo quy trình, người có quyền vẫn đọc CSV local được. |
| DEC-060 · LOCKED | Python 3.12.10 x64, 18 bản ghim, seed 42, tối đa 2 luồng, 1 trial đồng thời và log phân biệt biến động. | CPU phù hợp máy đã kiểm tra. Sai số khác môi trường cần ghi riêng. Không đòi tương đương hash cho thời gian chạy. |
| DEC-061 · LOCKED | Giữ fit từ Effective Train, ngưỡng từ Effective Validation, không refit sau chọn. | Refit Train+Validation thêm dữ liệu nhưng đổi preprocessing, điểm và ngưỡng. Chỉ xét khi có đề cương maturity và nguồn chọn threshold/calibration mới. |

W12, W13, W14 đã RESOLVED theo DEC-047–DEC-049, DEC-057 và DEC-059. W15 và W16 tiếp tục DEFERRED. DEC-001–DEC-045 và chín mục RESOLVED trước TASK 06 giữ nguyên.

**Git và trạng thái cuối.** HEAD và `main` giữ nguyên, Git index trống. Kết quả ở local, chưa stage, commit, push, tạo checkpoint, tag hoặc branch. TASK 06 đã đóng local. TASK 07 chưa bắt đầu.

## 9. Nghiệm thu và đóng TASK 06

Sinh viên nghiệm thu **PASS — APPROVED** và khóa toàn bộ **DEC-046–DEC-061**. Hoàn tất **APPROVED → SYNCED → CLEANED → VERIFIED → CLOSED_LOCAL**. Có **61 LOCKED, 12 RESOLVED và 2 DEFERRED**, mã tiếp theo DEC-062. [Decision Log](../../decisions/DECISION_LOG.md)

### DEC-057, DEC-059 và DEC-061

- **Lựa chọn riêng theo Set.** Mô hình nghiên cứu chính chỉ chọn trong B từ các ứng viên hợp lệ vượt Baseline. Chọn đối chứng tốt nhất riêng trong A và công bố kết quả cả hai Set. Dải gần hòa AP 0,005 áp dụng trong từng Set và dùng thứ tự tie-break đã khóa. Nếu B chưa vượt Baseline, báo cáo và trình sinh viên, không lấy A thay thế. Hiện sinh viên đã duyệt quy tắc chọn, chưa có mô hình cụ thể. [Model Selection Policy](../../../src/experimental_design/model_selection.py)
- **Một phiên Final Test.** Scope chín ID gồm BASELINE, LR/DT/RF/LGBM-A và LR/DT/RF/LGBM-B. Manifest cần khóa ID chính/đối chứng và artifact cho từng cấu hình. Gắn hash model, preprocessing, threshold và thông tin feature, seed, tham số, class weight; Baseline khai báo preprocessing không áp dụng. Một scope thiếu cấu hình chỉ hợp lệ nếu báo rõ cấu hình thất bại, lý do và có phê duyệt ngoại lệ. Phải có đủ phê duyệt TASK 10 và TASK 11 trước khi guard chấp nhận. Chín cấu hình dùng cùng Test membership và nhãn trong một phiên. [Selection Manifest Schema](../../../results/experimental_design/tables/selection_manifest_schema.json) · [Test Guard](../../../src/experimental_design/test_guard.py)
- **Không refit.** Giữ model/preprocessing đã fit trên Effective Train và ngưỡng đã chọn trên Effective Validation. Không refit trên Train + Validation, không refit/calibration sau Test, không thay lựa chọn sau khi xem Test.

### Split, môi trường và kiểm thử

Split nominal **67.529 / 14.470 / 14.471**. Effective Train/Validation là **64.429 / 12.541**, purge **3.100 / 1.929**. Hai ranh giới và bốn fold Expanding Window giữ nguyên toàn bộ membership như mục 3–4. Thời điểm ghi nhãn còn là proxy. TASK 03 đã quan sát toàn kỳ, kể cả thời gian sau này thuộc Test. Điều kiện khả dụng của Set B và giới hạn đại diện do purge vẫn giữ nguyên.

- **47/47 test đạt**, gồm 40 test đã nghiệm thu và 7 test bổ sung DEC-057/059. Fixture xác minh A không tự trở thành mô hình chính, B phải vượt Baseline, xếp hạng riêng từng Set, đủ chín cấu hình hoặc ngoại lệ có duyệt, từ chối artifact/threshold sai, đổi config và truy cập lần hai. Không dùng Test thực để kiểm thử điểm.
- **19 đầu ra deterministic tái lập** qua hai lượt chạy trong thư mục riêng, gồm 18 đầu ra cũ và schema mới. Kiểm chứng độc lập khớp split, cutoff, purge, CV và delay sensitivity. Feature Dataset vẫn `8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4`. Nominal Membership vẫn `bcfa06eaccaeb0b656a6361d7aff6cc09257e984dc59c14143cedeec80d9b216`. Test Membership vẫn `900762d2546eb2d35b80409879b7251966f19a841a1624e4cff6868580efd564`.
- **Toàn vẹn TASK 02–05.** Giữ hash chín CSV nguồn, tám CSV TASK 02, 13 CSV và bảy PNG TASK 03, 16 đầu ra TASK 04 và 11 đầu ra APPROVED TASK 05. `.venv` vẫn Python 3.12.10 x64 và 18 phiên bản đã ghim. `pip check` đạt.

### Hash thay đổi có chủ đích

Các tệp chính sách, cấu hình, registry, schema và hướng dẫn split dưới đây thay đổi khi đóng. Bảng định lượng, hình, membership, purge và ranh giới giữ nguyên SHA-256.

| Tệp | SHA-256 trước | SHA-256 sau | Lý do |
| --- | --- | --- | --- |
| [experiment_registry.csv](../../../results/experimental_design/tables/experiment_registry.csv) | `20bb4f2036a053d3eee7737b247037b202f42946c9b3fb9e8db7ee6822126f96` | `72c95925d3a2fdb95dfd855d0be1b05feb1252ca7efd0daafb64739d83198779` | EXP-10 ghi tám cấu hình A/B và Baseline trong một phiên đã được duyệt. |
| [model_and_evaluation_protocol.json](../../../results/experimental_design/tables/model_and_evaluation_protocol.json) | `52dd5bd0d690a948f56a6a52688a825c0acf866babd06f95a31e7bca66dd06e8` | `7ff496a8525d16fd2e12bc65513b980e79fc37a8d409b5a426c477f1cc1220f9` | Đồng bộ trạng thái APPROVED, lựa chọn riêng A/B, phạm vi Final Test và chính sách không refit/calibration. |
| [split_manifest.json](../../../data/splits/split_manifest.json) | `6758bf70a7c8f2ad30d96f83defe4b7c05f9adb3efc389b152f25ececf615a87` | `2fc1c621ac1735b2c8b6590aa418fcfd89620412074b2ed9e4fde2ad67f18786` | Trạng thái APPROVED và hash mới của cấu hình, bảng chính sách và schema. Không đổi hash membership. |
| [test_access_policy.json](../../../data/splits/test_access_policy.json) | `5badb518fab9dbb1dbf81a015bcefb4d18f3bb978bed404b0188530ee5f03fa6` | `29ef522998044ae2630c4a689fc7143772be4a4c12aafe226aea95c940683b67` | Giữ LOCKED. Ghi scope chín cấu hình và trường duyệt TASK 10/TASK 11. |
| [experimental_protocol.json](../../../configs/experimental_protocol.json) | `a5ec73da2e3720717fca4263b99fd3d8393c7d1d2906399d8c51dde9c05cacb7` | `5603c89d85d57aec5780f6b349eb2515873672d3e11831275e486ff59691fd35` | Phiên bản APPROVED, khóa DEC-057, DEC-059 và DEC-061 cùng giới hạn tài nguyên. |
| [selection_manifest_schema.json](../../../results/experimental_design/tables/selection_manifest_schema.json) | Tệp mới | `762f89e9964a46a6aba974f36b7c384ba0f2f6464d6e29112675470eb9f04028` | Schema mới cho chín cấu hình, hash, artifact Baseline và phê duyệt ngoại lệ. Không chứa artifact hoặc kết quả mô hình. |
| [README thư mục split](../../../data/splits/README.md) | `0be1e25508d29e3f85c3fe7324e076c17b41992f1a791938a1dfab5e23577e19` | `154a8b3d744f75eb44111a6c631cbb2ba53c39d3628886e36875ef6a6635a26f` | Đồng bộ điều kiện mở một phiên và phạm vi chín cấu hình trong hướng dẫn local. |

### Cleanup, Git và trạng thái cuối

Đã rà workspace, loại trừ Python runtime, `.venv` và Git nội bộ khỏi phạm vi xóa. Kiểm tra 81 CSV/PNG không phát hiện bản trùng. Không có cache/tệp tạm dư thừa hay thư mục rỗng cần xóa. **Xóa 0 tệp, giải phóng 0 byte.** Các thư mục scratch của kiểm thử tự được thu hồi. Giữ nguồn, split/CV/purge, bảng audit, mã, cấu hình, test, hình, tài liệu tham chiếu và toàn bộ báo cáo đã nghiệm thu.

**Test vẫn LOCKED**. Chưa có phiên Final Test thực, dự báo hoặc metric Test mới, model/threshold/preprocessing artifact nghiên cứu hay manifest giả. Nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`, index trống. Bảo toàn thay đổi local và ignore dữ liệu cấp đơn. Không stage, commit, push hoặc tạo checkpoint. **TASK 07 chờ phê duyệt.**

