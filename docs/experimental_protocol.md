# Giao thức thực nghiệm ứng viên — TASK 06

Trạng thái **APPROVED**, DEC-046–DEC-061 đã LOCKED. Prediction Cutoff là `order_purchase_timestamp`. Cohort 96.470 đơn có nhãn theo DEC-035. TASK 06 đã đóng CLOSED_LOCAL. EXP-01 đã được nghiệm thu trên development, với ngưỡng chính 0,5 và ngưỡng tối đa F1 làm đối chứng. TASK 10 cần bảo toàn hai ngưỡng và liên kết với model artifact. Test giữ LOCKED. [Cấu hình](../configs/experimental_protocol.json) · [Báo cáo TASK 07](task_reports/task_07/TASK_07_REPORT.md)

## Thời gian, nhãn và các tập hiệu lực

- Giữ DEC-006 70/15/15. Sắp xếp theo timestamp đặt, dùng `order_id` để xuất thứ tự xác định trong cùng thời điểm. Lấy vị trí cắt theo phần nguyên của 70% và 85% số đơn. Nếu vị trí nằm giữa nhóm timestamp bằng nhau, chuyển cả nhóm sang phía sau. Quy tắc chỉ dùng khóa và thời gian, giữ nguyên cohort và thứ tự cho A/B. [Boundary Audit](../results/experimental_design/tables/split_boundary_audit.csv)
- Effective Train giữ đơn trong Train nominal khi mốc đặt và `order_delivered_customer_date` đều **nhỏ hơn** lúc Validation bắt đầu. Effective Validation dùng cùng quy tắc với mốc Test bắt đầu để chọn mô hình, class weight và threshold. Trường hợp bằng mốc bị purge. Tệp purge ghi membership riêng, không sửa Feature Dataset hoặc chuyển đơn sang tập khác. Mốc giao là cận dưới proxy, chưa biết thời điểm hệ thống ghi nhận thực tế. Kịch bản cộng 0/1/3/7 ngày là giả định độ trễ, chỉ áp dụng trên phát triển. [Development purge](../results/experimental_design/tables/development_label_purge_summary.csv) · [Delay sensitivity](../results/experimental_design/tables/label_delay_sensitivity.csv)
- Nominal Test gồm tất cả ID sau ranh giới. Đánh giá hồi cứu một lần trên nhãn quan sát trong snapshot đã khóa. Tập có nhãn để chấm bằng nominal Test nếu kiểm tra sau khi mở xác nhận schema nhị phân hợp lệ trên mọi ID. Dừng và ghi sự cố nếu điều kiện sai. Không đặt ngày chốt không có căn cứ, không loại vì giao lâu hoặc vì lớp trễ. Ghi rõ kết quả chỉ đại diện cho cohort đã giao có nhãn theo DEC-036.
- Expanding CV dùng **Effective Train**, 40% đầu làm lịch sử ban đầu. Chia phần còn lại thành bốn đoạn xác nhận gần bằng nhau theo số đơn và giữ nguyên nhóm cùng timestamp. Tại mỗi fold, chỉ fit trên lịch sử đứng trước đoạn xác nhận với nhãn trưởng thành nghiêm ngặt trước mốc đó. Nhãn dùng chấm CV phải trưởng thành trước mốc Validation holdout bắt đầu, là thời điểm đóng tuning. Mốc trưởng thành dùng để tính điểm hồi cứu CV, không để cung cấp thông tin cho fit sớm hơn. Kiểm tra 3/4/5 fold bằng đủ hai lớp, mốc kiểm tra 100 mẫu dương mỗi fold validation và ngân sách. Không dùng hiệu suất mô hình để chọn số fold. Holdout Validation và Test đều ở ngoài CV. [Fold Summary](../results/experimental_design/tables/cv_fold_summary.csv) · [Phương án 3/4/5 fold](../results/experimental_design/tables/cv_alternatives.csv)

TASK 03 từng mô tả toàn kỳ, kể cả giai đoạn được gán Test. Không tuyên bố các đơn đó chưa từng được quan sát. Từ TASK 06, các phép phân tích ảnh hưởng đến mô hình chỉ dùng tập phát triển. Kiểm tra Test hiện tại giới hạn ở khóa, số lượng, khoảng thời gian và hash của bộ đã phê duyệt. [Kiểm tra phát triển](../results/experimental_design/tables/development_feature_coverage.csv)

## Preprocessing, Feature Set và mô hình

| Thuật toán | Bước xử lý đề xuất | Thiết lập mặc định |
| --- | --- | --- |
| Majority Class dùng chung A/B | `DummyClassifier(strategy="prior")` bỏ qua giá trị X. | Học prior lớp trên Effective Train không trọng số. Dự báo lớp đa số và dùng xác suất prior để chấm AP/ROC/Brier. |
| Logistic Regression | Median theo training subset, StandardScaler trên các cột số liên tục và giờ/số dòng. Giữ cờ cuối tuần 0/1. | liblinear, L2, C=1, max_iter=1000, seed 42. |
| Decision Tree | Median, không scaling. | Gini, cây mặc định không giới hạn độ sâu, min split 2, min leaf 1, max_features toàn bộ, ccp_alpha=0, seed 42. |
| Random Forest | Median, không scaling. | 200 cây, max_features=sqrt, bootstrap, độ sâu không giới hạn, min split 2 và min leaf 1, 2 threads, seed 42. |
| LightGBM | Native Missing là chính để giữ cơ chế phân nhánh học từ Train. Median là đối chứng tùy duyệt nếu cần tách ảnh hưởng cách xử lý thiếu. | Binary gbdt, 100 vòng, lr=0,1, 31 lá, depth=-1, min_child_samples=20, không subsample chính, 2 threads, seed 42, deterministic và force_col_wise. |

`Pipeline` và `ColumnTransformer` chỉ fit trên Effective Train hoặc training fold đã purge. Validation/Test chỉ transform. Nếu một cột hoàn toàn thiếu trong training subset thì dừng thử nghiệm đó và ghi nhận, tránh phát sinh mặc định imputation cho cột rỗng. Thiết kế giờ vẫn là số nguyên trước bước scaling của Logistic. Không thêm one-hot, missing indicator, sin/cos, log, clipping hay tương tác. Lấy xác suất theo vị trí lớp 1 trong `classes_`. Giữ identical membership, purge, folds, metric, ngưỡng và ngân sách per algorithm giữa A/B. A dùng hai biến confirmed làm đối chứng. B dùng bảy biến nghiên cứu chính có điều kiện. Bám ràng buộc DEC-044 khi giải thích kết quả B và khả năng triển khai. [Giao thức A/B](../results/experimental_design/tables/feature_set_protocol.csv) · [Factory](../src/experimental_design/preprocessing.py) · [DummyClassifier](https://scikit-learn.org/1.7/modules/generated/sklearn.dummy.DummyClassifier.html) · [LightGBM Missing](https://lightgbm.readthedocs.io/en/v4.6.0/Advanced-Topics.html)

### Không gian tìm kiếm và chi phí

Dùng sampler seed 42 chọn không hoàn lại từ các tổ hợp hợp lệ. Dùng cùng lịch trial cho A/B và hai chế độ trọng số trong mỗi thuật toán. Với Logistic chỉ dùng liblinear–L1/L2. Với LightGBM loại cấu hình hữu hạn có num_leaves lớn hơn 2^max_depth và đặt subsample_freq=1 trong search để subsample dưới 1 thực sự hoạt động. Random Forest khảo sát bootstrap on/off, không dùng OOB để đánh giá chính. Cấu hình lưu đầy đủ giá trị từng chiều, dùng AP làm mục tiêu và giữ holdout ngoài tuning. [Search space](../results/experimental_design/tables/model_and_evaluation_protocol.json) · [LightGBM Parameters](https://lightgbm.readthedocs.io/en/v4.6.0/Parameters.html)

| Thuật toán | Trial mỗi Set × mỗi chế độ trọng số | Hai Set, hai chế độ, bốn fold |
| --- | ---: | ---: |
| Logistic | 8 | 128 fit CV |
| Decision Tree | 12 | 192 fit CV |
| Random Forest | 12 | 192 fit CV |
| LightGBM | 16 | 256 fit CV |

Tổng dự kiến **768 fit CV**. Thêm 1 baseline, 8 fit cấu hình mặc định và tối đa 16 fit các cấu hình chốt từ CV trên Effective Train trước khi chấm holdout. Tổng kế hoạch **793 fit** cho lõi EXP-01–05, không tính phân tích tùy chọn ở TASK 12–13. Ngưỡng và Test dùng lại artifact đã chọn nên không thêm fit. Mỗi trial tối đa 300 giây theo DEC-060, gồm bốn fold. Có 192 trial A/B × chế độ. Chạy tuần tự trial và tối đa hai luồng trong mỗi fit. Giới hạn sử dụng RAM 8 GiB cho tiến trình tuning, theo dõi peak RSS trước khi tiếp tục batch. Trên i5-1135G7/8 luồng logic/23,69 GiB RAM, dự trù khoảng 30–150 phút để lập lịch, tùy cây và tham số. Đây là dự trù vì TASK 06 chưa đo thời gian fit toàn cohort. Trần timeout CV theo cấu hình là khoảng 16 giờ với 192 trial, không phải thời lượng dự kiến. TASK 09 đo lô thử trên development và trình duyệt nếu cần sửa ngân sách.

Lưu mọi trial kể cả thất bại với experiment/run ID, thuật toán, Set, chế độ trọng số, seed, params, fold, trạng thái, elapsed, peak RSS nếu đo được, thông báo lỗi, hash dữ liệu/cấu hình, AP từng fold và thời gian ISO. Timeout hoặc lỗi khiến trial không được xếp hạng. Không thay thế trial lỗi bằng điểm thuận lợi hoặc mở holdout để bù. Ưu tiên AP trung bình CV, hòa thì độ lệch chuẩn AP nhỏ hơn rồi theo thứ tự trial. Giữ CSV đầy đủ để kiểm toán.

### Class weight, chỉ số và threshold

Đối chiếu `class_weight=None` và `class_weight="balanced"` trên từng training fold và Effective Train, cùng lịch tham số. Dùng công thức nghịch tần suất n/(2n lớp), không cộng thêm scale_pos_weight hay sample_weight. Không dùng SMOTE trong giao thức chính. Báo AP, Precision, Recall, F1, Brier, phân bố xác suất và chi phí. Xác suất từ mô hình có trọng số chưa được xem là hiệu chỉnh. Calibration nằm ngoài giao thức đã khóa.

AP dùng `average_precision_score` với lớp dương 1. PR-AUC hình thang tính riêng trên đường PR. Chỉ số phụ gồm Recall, Precision, F1, Accuracy, ROC-AUC, Brier, TN/FP/FN/TP, thời gian fit, latency infer và byte artifact. Báo curve PR, ROC, calibration đồ họa nếu đủ mẫu, AP trung bình và độ lệch chuẩn fold, chênh AP với baseline, trước/sau tuning và A/B. Khi không có cảnh báo dương, ghi precision_defined=false và quy ước Precision/F1 bằng 0. Fold một lớp, metric NaN, xác suất ngoài [0,1] hoặc không hữu hạn đều làm kết quả không đủ điều kiện xếp hạng. [AP](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.average_precision_score.html) · [Mã đánh giá](../src/experimental_design/evaluation.py)

Báo hai chế độ threshold 0,5 và threshold tối đa F1 trên Effective Validation. Ứng viên là toàn bộ điểm phân biệt cộng 0,5, dùng quy tắc score ≥ threshold. Hòa F1 đến sai số số học thì ưu tiên Precision cao hơn, rồi threshold cao hơn. Báo trade-off Precision–Recall. Recall/Precision tối thiểu và chi phí sai số cần sinh viên duyệt trước nếu có yêu cầu nghiệp vụ. AP không đổi khi đổi threshold cùng vector điểm. Lưu threshold JSON gắn hash estimator và preprocessing, và ghi Effective Validation là nguồn lựa chọn. Không hiệu chỉnh trên Test.

### Mô hình chính và chính sách fit cuối

Theo DEC-057, loại cấu hình vi phạm contract/giao thức, huấn luyện thất bại hoặc có metric không hợp lệ. Trên Effective Validation, chọn đối chứng tốt nhất riêng trong Set A và báo chênh lệch so với Baseline dùng chung. Theo phê duyệt bổ sung trong chỉ thị TASK 07, **mô hình chính chỉ được chọn từ các cấu hình Set B hợp lệ có AP cao hơn cả Baseline và đối chứng tốt nhất Set A**. Nếu thiếu đối chứng A hợp lệ hoặc thiếu ứng viên B đủ điều kiện, báo sinh viên quyết định. Công bố đầy đủ A/B. Test dành cho phiên đánh giá cuối đã duyệt.

Trong từng Set, lấy ứng viên có AP cao nhất làm mốc của chính Set đó và giữ nhóm chênh không quá 0,005 AP. Đây là dung sai chính sách, không phải ngưỡng ý nghĩa thống kê. Thứ tự tie-break là độ lệch chuẩn AP CV thấp hơn, F1 cao hơn, Recall cao hơn, Precision cao hơn, Brier thấp hơn, thời gian fit và kích thước mô hình thấp hơn, khả năng giải thích theo Logistic → Decision Tree → Random Forest → LightGBM, cuối cùng là ID trial. [Quy tắc chọn mô hình](../src/experimental_design/model_selection.py)

DEC-061 giữ model và preprocessing đã fit trên Effective Train, cùng threshold đã khóa trên Effective Validation, cho cả chín cấu hình cuối. Phương án Train + Validation có thể thêm dữ liệu trưởng thành nhưng làm đổi preprocessing, xác suất và ngưỡng. Giao thức đã khóa cấm refit hoặc calibration sau lựa chọn, cả trước và sau Final Test.

DEC-065 được sinh viên duyệt sau Effective Validation và trước mở Test. Nếu một ứng viên trong nhóm near-tie thiếu Std CV AP, bỏ tiêu chí đó cho toàn nhóm. Giữ Std CV AP khi cả nhóm có số đo. Tiêu chí F1, Recall và Precision của ML dùng điểm vận hành Max F1 Development. Ngưỡng chính ML là Max F1 đã lưu, ngưỡng chính Baseline là 0,5. Chọn đại diện Algorithm × Set trước khi chọn đối chứng A và mô hình chính B trong các đại diện. Biên chính thức vẫn là 0,005 AP. [Final Selection Manifest](../model_selection_manifest.json)

## Thứ tự, phân tích bổ sung và Test Lock

[Experiment Registry](../results/experimental_design/tables/experiment_registry.csv) ghi tập dùng, đầu vào, đầu ra và điều kiện kết thúc của EXP-01–EXP-10. Thứ tự lõi đã khóa là EXP-01 → EXP-02 → EXP-03 → EXP-04 → EXP-05 → khóa TASK 10 → EXP-10/TASK 11. Mọi phần EXP-06–09 có thể đổi mô hình, biến, pipeline hoặc ngưỡng phải hoàn thành trên development trước khi mở Test, sau khi sinh viên duyệt thay đổi thứ tự. TASK 12–13 mô tả kết quả và mô hình khóa theo giao thức đã duyệt. DEC-067 giải quyết W15. DEC-070 giải quyết W16.

DEC-066 là ngoại lệ hậu kiểm được sinh viên phê duyệt sau khi biết kết quả EXP-10. Phạm vi chỉ gồm EA-02–EA-04, đúng 14.471 ID và năm đặc trưng được duyệt. EXP-10 thiếu snapshot có provenance hợp lệ, nên đã trích xuất một lượt từ Feature Dataset đã khóa, xác minh SHA-256 và ghép 1:1 với cohort và dự báo lưu sẵn. Quyền hậu kiểm đã đóng. Test Guard chính thức tiếp tục EVALUATED_LOCKED. Snapshot cấp đơn chỉ lưu local. [Ủy quyền](../results/error_analysis/diagnostic_access/authorization.json) · [Manifest hậu kiểm](../results/error_analysis/diagnostic_access/snapshot_manifest.json)

DEC-062–DEC-064 điều chỉnh quy trình nghiệm thu từ TASK 08. Có thể gộp đóng TASK đã duyệt và triển khai TASK tiếp theo trong một chỉ thị, dùng lại bằng chứng còn phù hợp và xác minh thay đổi hoặc sai lệch. Decision Log, MASTER_CONTEXT và giao thức này là căn cứ chung. Các điều kiện truy cập Test và thiết kế nghiên cứu tiếp tục áp dụng.

```mermaid
flowchart LR
  A["Baseline và mô hình mặc định"] --> B["Tuning và trọng số trên development"]
  B --> C["Chọn trên Effective Validation"]
  C --> D["Khóa model, preprocessing, threshold"]
  E["Phân tích có thể đổi quyết định, nếu được duyệt trước"] --> D
  D --> F["Sinh viên duyệt mở Test"]
  F --> G["Một phiên Final Test cho 8 cấu hình A/B và Baseline"]
  G --> H["Phân tích mô tả, không đổi lựa chọn"]
```

- **Error Analysis:** TP, TN, FP, FN theo giờ/cuối tuần, khoảng cách, phí, số dòng, trọng lượng, thể tích và cờ thiếu. Công bố mẫu số mỗi nhóm, gắn cờ nhóm n<30 là mô tả thận trọng. Dùng bin nghiệp vụ đã định trước hoặc ranh giới học từ training subset, áp dụng bất biến lên Validation/Test. Cờ chronology chỉ là metadata theo khóa, được duyệt ở TASK phân tích, không vào X.
- **Sensitivity:** so cận hyperparameter lân cận, chế độ trọng số, threshold, purge, giả định delay và đối chứng loại chronology trong development. Timestamp target A ở TASK 04 chỉ có thể dùng như đối chứng riêng, giữ target ngày lịch và cohort chính. Đối chiếu khả năng liệu phương án làm thay đổi lựa chọn hay chỉ làm đổi diễn giải.
- **Ablation:** Full B, Without Time, Without Transportation, Without Product, Time Only A. DEC-067 dùng LR-B-before làm tham chiếu, giữ hyperparameter, class weight, seed, membership và quy tắc preprocessing. Fit preprocessing trên Effective Train riêng cho từng tập biến. Tái sử dụng AB-01/AB-05 nếu artifact hoàn toàn tương đương. Báo AP và chỉ số phụ ở 0,5 và Max F1 Development riêng cho mỗi cấu hình. [Cấu hình EXP-06 và EXP-08](../results/ablation/protocol.json)
- **What-if:** Đổi khoảng cách trong miền quan sát Train và chỉ khi điểm nguồn khả thi. Phí không âm, số dòng nguyên dương. Khi đổi số dòng, điều chỉnh trọng lượng/thể tích/phí đồng thời nếu mô tả một giỏ hàng thực. Khi đổi ngày và giờ, cập nhật cờ cuối tuần nhất quán. Chỉ thay một yếu tố khi tổ hợp còn hợp lý. Cảnh báo ngoại suy và diễn giải như thay đổi điểm mô hình, không suy luận nhân quả.
- **Explainability và thảo luận:** DEC-068 dùng LR-B-before cùng pipeline khóa. Tách chính xác log-odds thành intercept và tích hệ số với giá trị sau preprocessing. Xếp hạng theo độ lớn hệ số, đóng góp tuyệt đối trung bình trên development và mức giảm AP qua 30 lượt hoán vị mỗi biến trên Effective Validation với seed 42. Thảo luận Test dùng kết quả tổng hợp đã lưu. [Báo cáo TASK 14](task_reports/task_14/TASK_14_REPORT.md)
- **Streamlit Core:** DEC-069 kiểm chứng APP-01–APP-09 local trên dữ liệu nhập hoặc CSV mẫu. SHA-256 gắn LR-B-before, preprocessing và ngưỡng chính thức với Selection Manifest. Kết quả nghiên cứu được đọc từ bảng và hình tổng hợp đã lưu. [Báo cáo TASK 15](task_reports/task_15/TASK_15_REPORT.md)
- **Streamlit UI:** DEC-070 dùng kết quả Validation/Test đã lưu cho so sánh và nhận xét mô hình. Nhóm dữ liệu mới chỉ tính trên Effective Validation với bin Effective Train. Random chỉ dùng các bộ đặc trưng đầy đủ trong Effective Train. [Báo cáo TASK 16](task_reports/task_16/TASK_16_REPORT.md)

DEC-059 khóa **một phiên Final Test chung** gồm `BASELINE`, `LR-A`, `DT-A`, `RF-A`, `LGBM-A`, `LR-B`, `DT-B`, `RF-B` và `LGBM-B`. Mỗi cấu hình lấy đúng một ứng viên cuối được chọn trên development. Tất cả dùng cùng 14.471 ID và nhãn. Nếu một cấu hình thất bại, phải lưu lý do và xin phê duyệt phạm vi ngoại lệ trước khi mở Test. Phiên ngoại lệ vẫn cần Baseline, ứng viên nghiên cứu chính hợp lệ thuộc B và đối chứng hợp lệ thuộc A.

`test_access_policy.json` hiện `EVALUATED_LOCKED` và lưu local. Test Guard đã dùng quyền `final_evaluation` đúng một phiên sau khi nhận phê duyệt nghiệm thu TASK 10 và mở Test tại TASK 11. Hồ sơ phê duyệt riêng gắn SHA-256 của manifest khóa và membership. [Selection Manifest Schema](../results/experimental_design/tables/selection_manifest_schema.json) và [Final Selection Manifest](../model_selection_manifest.json) ghi scope chín cấu hình, vai trò A/B và các hash liên kết. Baseline prior khai báo preprocessing `not_applicable` và khóa threshold 0,5. Threshold ML gắn đúng hash model, preprocessing và nguồn Effective Validation. [Báo cáo TASK 11](task_reports/task_11/TASK_11_REPORT.md)

Loader phát triển chỉ chấp nhận train, holdout_selection, cv_train và cv_score. Guard kiểm hash trước khi đọc Test và tạo nhật ký một lần bằng chế độ tạo độc quyền. Một phiên trả cùng nhãn/membership và chỉ cấp cột theo cấu hình. Không cho đổi config, manifest hay artifact sau khóa. Lần hai bị từ chối. Nếu lần đầu gián đoạn, ghi sự cố và xin duyệt khôi phục. Sau Test cấm chọn lại, retune, đổi ngưỡng, đổi Set, refit hoặc calibration. Đây là kiểm soát theo quy trình vì quyền đọc CSV cục bộ vẫn tồn tại. [Test Guard](../src/experimental_design/test_guard.py)

## Tái lập

Dùng seed 42 và CPU. Mỗi fit giới hạn hai luồng cấu hình cho ensemble/LightGBM và BLAS. Tách metadata thời gian chạy khỏi các tệp cần hash deterministically. Phiên bản thư viện lưu trong `requirements.txt` và [môi trường quan sát](../results/experimental_design/environment_observed.json). [PyPI LightGBM 4.6.0](https://pypi.org/project/lightgbm/4.6.0/) · [PyPI scikit-learn 1.7.2](https://pypi.org/project/scikit-learn/1.7.2/)

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m src.experimental_design.run_experimental_design
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests
.\.venv\Scripts\python.exe -B -X utf8 tests/verify_experimental_design.py
```

