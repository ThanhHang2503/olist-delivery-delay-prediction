# Báo cáo TASK 10 — Final Model Selection

**TASK 09 — CLOSED_LOCAL. TASK 10 — CLOSED_LOCAL sau PASS — APPROVED. SELECTION — LOCKED.** Sinh viên đã duyệt DEC-065 và đúng tám đại diện trong Selection DRAFT. LR-A-before là đối chứng Set A và LR-B-before là mô hình chính Set B có điều kiện. [Final Selection Manifest](../../../model_selection_manifest.json)

## 1. Nghiệm thu TASK 09 và điều kiện đầu vào

Đã ghi nhận nghiệm thu **192 trial** với 188 hoàn thành và bốn timeout RF-B none-06, none-08, none-11 và balanced-11. Có 766 fit CV đã bắt đầu, 762 fold có AP hợp lệ, 16/16 ứng viên After Tuning. RF-B None có **9/12** trial hợp lệ và Balanced **11/12**. Giữ journal và sự kiện Windows Sleep, tái sử dụng bằng chứng 25/25 test và nạp lại 16/16 pipeline. Đối chiếu **128 hash After Tuning**, **64 Before Tuning** và **14 Baseline**. Rà cleanup không phát hiện tệp rác cần xóa. [Báo cáo TASK 09](../task_09/TASK_09_REPORT.md) · [Hồ sơ APPROVED](../../../results/tuning/approval.json)

Đối chiếu MASTER_CONTEXT, TASK_ROADMAP, Decision Log, Experimental Protocol, Experiment Registry, config và báo cáo TASK 07–09. Feature Dataset có **96.470 đơn × 11 cột**, SHA-256 `8a2b6d2d0abc3591778a005c298dff1301ca8c529c17912e52ecc90a971a48d4`. Effective Train có **64.429** đơn, Effective Validation **12.541** đơn và Test giữ membership **14.471** theo hồ sơ đã duyệt. Test Guard từ chối mở Test trước khi đọc hàng, và policy giữ nguyên hash. [Giao thức](../../experimental_protocol.md) · [Config](../../../configs/experimental_protocol.json)

## 2. Candidate Registry và eligibility

Registry dùng AP đầy đủ `0.042819551869866836` của Baseline và các metric từ nguồn đã nghiệm thu. Có **8 Before Tuning, 8 After None, 8 After Balanced và 1 Baseline**. Cả 24 cấu hình ML đạt kiểm tra toàn vẹn và đủ bằng chứng đánh giá development. Final eligibility vẫn phụ thuộc quy tắc phân xử và điều kiện AP của vai trò chính Set B. Các trường CV của Before giữ `N/A`. Registry lưu đủ hai điểm vận hành, metric và confusion counts, thời gian fit/inference, kích thước model/pipeline, tham số, hash và nguồn. Từng manifest được đối chiếu theo dataset, config, membership, Feature Set, class weight, seed, preprocessing, shortlist CV nếu có, model và threshold gắn đúng SHA-256. [Candidate Registry](../../../results/model_selection/tables/candidate_registry.csv) · [Eligibility Audit](../../../results/model_selection/tables/eligibility_audit.csv) · [AP 24 ứng viên](../../../results/model_selection/figures/01_candidate_ap.png)

## 3. Căn cứ và các phương án trước khi duyệt DEC-065

DEC-053 dành CV cho search, còn tám fit mặc định tại TASK 08 dùng Effective Train và Holdout. DEC-057 lấy AP cao nhất trong phạm vi đang xét làm mốc, giữ khoảng cách tối đa **0,005 AP** rồi phân xử theo Std CV AP, F1, Recall, Precision, Brier, fit time, dung lượng model, thứ tự LR/DT/RF/LightGBM và trial ID. Dải lấy trực tiếp từ AP cao nhất. DEC-057 và config APPROVED chưa chỉ cách xử lý Std CV AP thiếu, cũng chưa gắn các chỉ số phân xử với một trong hai ngưỡng. Code hiện hành của TASK 06–07 dùng AP của **đối chứng A được chọn sau tie-break** làm mốc của B, cùng AP Baseline. TASK 10 yêu cầu đưa Before vào từng nhóm Algorithm × Set và yêu cầu đối chứng A cùng mô hình chính B thuộc tám đại diện. [Decision Log](../../decisions/DECISION_LOG.md) · [DEC-057 trong giao thức](../../experimental_protocol.md#mô-hình-chính-và-chính-sách-fit-cuối) · [Code chọn mô hình](../../../src/experimental_design/model_selection.py)

| Phương án CV Std N/A | Công bằng và khả năng tái lập | Ngân sách và ảnh hưởng |
| --- | --- | --- |
| **A. Bỏ tiêu chí Std cho cả nhóm gần hòa có ít nhất một ứng viên N/A.** Giữ Std nếu mọi ứng viên trong nhóm có số đo. | Mọi ứng viên trong một nhóm được so bằng cùng bộ tiêu chí. Giữ N/A và truy vết được nhóm nào bỏ Std. Khi bỏ Std, F1 và các tiêu chí sau có thể đổi đại diện. | **0 fit** bổ sung. Có thể tái tạo toàn bộ từ bằng chứng đã lưu. Đây là phương án đề xuất. |
| **B. CV bổ sung trên bốn fold khóa sẵn** cho các Before cần phân xử. | Có Std so sánh trên cùng fold, nhưng bổ sung phép đo sau khi đã biết Holdout, cần khóa trước phạm vi và ghi riêng để tái lập. | Năm Before xuất hiện trong các nhóm phân xử hiện tại, tương đương **20 fit CV bổ sung**. Chỉ thực hiện khi được duyệt, rồi mới biết lựa chọn thay đổi ra sao. |
| **C. Chỉ dùng AP thô để phân xử nhóm thiếu Std.** | Dùng metric sẵn có nhưng bỏ tác dụng của toàn bộ tie-break trong nhóm đó. Hồ sơ hiện hành chưa có căn cứ cho cách này. | 0 fit. Ưu tiên cấu hình AP cao nhất có thể tạo kết quả khác. |

Đề xuất dùng **Max F1 Development** cho F1, Recall và Precision của tất cả ML trong tie-break. So sánh giả định với ngưỡng 0,5 cho thấy cả đối chứng A lẫn mô hình chính B đổi ở biên 0,005, vì vậy cần chỉ rõ điểm vận hành trước khi khóa. DEC-056 quy định báo cả hai ngưỡng, DEC-061 giữ ngưỡng đã xác định trên Effective Validation và config đặt mục tiêu `max_f1_on_effective_validation`. DRAFT dùng ngưỡng Max F1 đã lưu làm ngưỡng vận hành ML và 0,5 làm đối chứng, Baseline giữ ngưỡng chính **0,5** theo nghiệm thu và Max F1 chỉ để đối chiếu.

Đề xuất chốt theo thứ tự **đại diện từng nhóm → đối chứng A → lọc B theo hai mốc AP → near-tie trong B đạt mốc**. Ghi riêng AP cao nhất A và AP của đối chứng A đã chọn. Mốc của B dùng AP của đối chứng A theo bộ chọn hiện hành. Trong sáu kịch bản, dùng AP cao nhất A thay mốc đối chứng đã chọn cũng không loại thêm đại diện B vì tất cả B đều cao hơn cả hai mốc A. Khi bước cuối phải dùng Trial ID, Before giữ ID ổn định `<Model ID>-before`, After dùng ID trial CV đã lưu.

## 4. Tám đại diện và hai vai trò trong DRAFT

Bảng dưới giả định phương án A, Max F1 và biên chính thức 0,005. Mỗi nhóm gồm Before, After None và After Balanced. Tệp kiểm toán ghi AP cao nhất, khoảng cách, thành viên near-tie, tiêu chí quyết định và lý do không được chọn của từng ứng viên. [Đại diện DRAFT](../../../results/model_selection/tables/draft_representative_selection.csv) · [Kiểm toán đầy đủ](../../../results/model_selection/tables/near_tie_audit.csv) · [Đối chiếu tám đại diện và Baseline](../../../results/model_selection/figures/02_draft_comparison.png)

| Model ID | Nguồn DRAFT | AP Effective Validation | Ngưỡng vận hành giả định |
| --- | --- | ---: | ---: |
| BASELINE | BASELINE | 0,042820 | 0,5 |
| LR-A | LR-A-before | 0,046211 | 0,0682172411590179 |
| DT-A | DT-A-before | 0,045448 | 0,06670550538887271 |
| RF-A | RF-A-balanced | 0,045769 | 0,4890308346164792 |
| LGBM-A | LGBM-A-balanced | 0,046682 | 0,4970027404698579 |
| LR-B | LR-B-before | 0,075349 | 0,07923154557075505 |
| DT-B | DT-B-balanced | 0,064707 | 0,5503803471862144 |
| RF-B | RF-B-none | 0,068403 | 0,09035783659936925 |
| LGBM-B | LGBM-B-balanced | 0,069225 | 0,5842907365043857 |

- **Set A.** LGBM-A-balanced đứng đầu về AP **0,046682**. Cả bốn đại diện nằm trong biên gần hòa. Do có Std CV AP N/A, DRAFT bỏ Std cho cả nhóm. LR-A-before có F1 Max F1 **0,088386**, cao nhất trong nhóm, nên là đối chứng DRAFT. [Set A](../../../results/model_selection/tables/draft_best_set_a_selection.csv)
- **Set B.** Cả bốn đại diện vượt AP Baseline và đối chứng A DRAFT. LR-B-before thắng trong nhóm Logistic Set B nhờ F1 **0,155821** ở Max F1 theo phương án A, dù LR-B-none có AP cao hơn trong toàn bộ Set B. Sau bước đại diện, LR-B-before là đại diện B duy nhất cách AP dẫn đầu trong Set B không quá 0,005. [Set B](../../../results/model_selection/tables/draft_main_model_selection.csv) · [Biểu đồ near-tie](../../../results/model_selection/figures/03_draft_near_tie.png)

Set A có hai đặc trưng CONFIRMED. Set B là nghiên cứu có điều kiện trên snapshot với **2 CONFIRMED, 3 ASSUMED, 2 UNKNOWN**. Chênh lệch quan sát dùng để chọn theo quy tắc nghiên cứu, chưa phải bằng chứng có ý nghĩa thống kê hay bằng chứng dùng được toàn bộ feature tại thời điểm đặt. [Feature Availability](../../feature_availability.md)

## 5. Độ nhạy và trạng thái khóa

| Biên AP | Max F1 · đối chứng A / chính B | Ngưỡng 0,5 · đối chứng A / chính B |
| ---: | --- | --- |
| 0,002 | LR-A-before / LR-B-before | DT-A-balanced / LR-B-balanced |
| 0,005 | LR-A-before / LR-B-before | DT-A-balanced / LGBM-B-balanced |
| 0,010 | LR-A-before / LR-B-before | DT-A-balanced / RF-B-none |

Trong kịch bản Max F1, B có thêm đại diện vào nhóm gần hòa tại 0,010 và LR-B-before tiếp tục dẫn trong phân xử bằng F1. Kịch bản 0,5 đổi kết quả B giữa ba mức. Chính sách chính thức vẫn là 0,005. Phần phân tích dùng metric đã lưu, giữ các đầu ra TASK 12–13 ở mục đích giải thích và đánh giá bổ sung theo DEC-058–059. W15 và W16 tiếp tục tại TASK 13 và TASK 16. [Sáu kịch bản](../../../results/model_selection/tables/near_tie_sensitivity.csv) · [Thành viên và tiêu chí từng kịch bản](../../../results/model_selection/tables/near_tie_audit.csv)

Selection DRAFT ghi chín tham chiếu, cả hai ngưỡng, metric và lý do tại bước trình duyệt. Bản nháp được giữ nguyên làm hồ sơ đối chiếu với manifest chính thức ở mục 7. [Selection DRAFT](../../../results/model_selection/draft_selection_proposal.json) · [Ngưỡng DRAFT](../../../results/model_selection/tables/draft_threshold_summary.csv) · [Artifact DRAFT](../../../results/model_selection/tables/draft_selection_artifact_manifest.csv)

## 6. Kiểm thử và bàn giao

**26/26 kiểm thử đạt**, gồm năm kiểm thử logic mới, một kiểm thử tích hợp và 20 kiểm thử hồi quy thiết kế/guard. Kiểm tra biên đúng và vượt 0,005, AP bằng nhau, N/A, ứng viên thiếu artifact, điều kiện B vượt nghiêm ngặt hai mốc, trường hợp không có B hợp lệ, và đủ chín tham chiếu DRAFT. Kiểm toán xác nhận dữ liệu, split, cấu hình, artifact, benchmark và journal TASK 07–09 giữ nguyên. [Kiểm thử logic](../../../tests/test_selection_review.py) · [Xác minh tích hợp](../../../tests/verify_selection_review.py)

Decision Log có **65 LOCKED**, **12 RESOLVED**, **2 DEFERRED**. Mã kế tiếp **DEC-066**. Git nhánh `main`, HEAD `e38646219d793c2c2570862c7571c23557b51c15`, index trống. Kết quả lưu local và TASK 11 chưa bắt đầu. [Decision Log](../../decisions/DECISION_LOG.md)

## 7. Khóa lựa chọn đã được duyệt

Ngày 2026-12-10, sinh viên duyệt DEC-065 và Selection DRAFT sau Effective Validation, trước mở Test. Kết quả chính thức là tám đại diện đúng như mục 4. Bỏ Std CV AP cho toàn bộ nhóm near-tie nếu có ít nhất một ứng viên N/A, giữ Std khi toàn nhóm có số đo. Dùng F1, Recall và Precision tại Max F1 trên Effective Validation. Giữ biên chính thức 0,005, thứ tự đại diện → đối chứng A → lọc và chọn B, cùng giới hạn khả dụng của Set B.

| Vai trò | Model ID | Nguồn đã fit | AP Effective Validation | Threshold chính thức |
| --- | --- | --- | ---: | ---: |
| Baseline | BASELINE | BASELINE | 0,042819551869866836 | 0,5 |
| Đối chứng Set A | LR-A | LR-A-before | 0,04621113965278148 | 0,0682172411590179 |
| Mô hình chính Set B | LR-B | LR-B-before | 0,07534945093908305 | 0,07923154557075505 |

Final Selection Manifest có SHA-256 `04d66d951d71f26843e9d98fc50bf5ef8bafc8e75e177288ede9ff964d6a2ab6`, gồm đúng một Baseline và tám đại diện ML. Tệp nằm ở gốc workspace để Test Guard phân giải đường dẫn artifact theo gốc repo. Model, preprocessing, hai ngưỡng và metric trong từng cấu hình khớp bản DRAFT được duyệt. Ngưỡng Max F1 đã lưu là ngưỡng chính của ML và 0,5 là đối chứng. Baseline giữ ngưỡng chính 0,5, Max F1 để đối chiếu và preprocessing `not_applicable`. [Final Selection Manifest](../../../model_selection_manifest.json)

Tái sử dụng **26/26 kiểm thử** và **sáu kịch bản near-tie**. **3/3 kiểm thử bổ sung đạt**, gồm so manifest với toàn bộ tham chiếu, ngưỡng và metric đã duyệt, từ chối draft sai lệch và ghi đè lock, và xác minh Test Guard từ chối trước khi đọc membership hoặc hàng Test. Không phát sinh phiên Final Test, huấn luyện, CV, tuning, refit hoặc calibration. Test Access Policy giữ nguyên SHA-256; các trường phê duyệt nghiệm thu TASK 10 và mở Test vẫn chờ theo DEC-059. Rà tệp tạm và giữ toàn bộ bằng chứng nghiên cứu. [Xác minh bổ sung](../../../tests/verify_locked_selection.py)

## 8. Nghiệm thu và đóng TASK 10

Sinh viên nghiệm thu TASK 10, cho phép đóng local và duyệt đúng một phiên EXP-10 theo DEC-059. Đối chiếu nguyên trạng Final Selection Manifest và các artifact với bản đã khóa. Tái sử dụng 26/26 và 3/3 kiểm thử, cùng sáu kịch bản near-tie. Cleanup xóa 0 tệp và giải phóng 0 byte. Hồ sơ phê duyệt lưu riêng, liên kết SHA-256 của manifest và membership Test đã khóa. [Hồ sơ phê duyệt](../../../results/final_test/authorization.json)
