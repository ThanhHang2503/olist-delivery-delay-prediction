# Danh mục rủi ro nghiên cứu — TASK 01

Trạng thái **Mở** nghĩa là chưa có bằng chứng kiểm soát trên dữ liệu hoặc pipeline. Việc có một phương án trong bảng là bước lập kế hoạch. Khi nghiệm thu TASK 01, sinh viên giữ W09–W16 ở trạng thái **DEFERRED** theo TASK phụ trách. Cập nhật cùng mã khi có kiểm tra, lưu đường dẫn kết quả và ghi rủi ro còn lại. [Decision Log](decisions/DECISION_LOG.md) · [Đặc tả nghiên cứu](research_design.md) · [Lộ trình](TASK_ROADMAP.md)

| Mã | Rủi ro và mô tả | Tác động dự kiến | Phương án kiểm soát và bằng chứng | TASK phụ trách | Trạng thái TASK 01 |
| --- | --- | --- | --- | --- | --- |
| RISK-001 | Data Leakage từ hậu kết quả, fit preprocessing trên Validation/Test hoặc chỉnh mô hình theo Test. | Điểm đánh giá bị thổi phồng, khó tái lập hiệu quả khi chạy cho đơn mới. | Danh sách đầu vào được phép, kiểm tra lineage theo cutoff, log fit theo split/fold và biên bản mở Test sau khi khóa lựa chọn. | TASK 05–06, TASK 10–11, TASK 17 | Mở · quy tắc đã đặc tả, chưa kiểm thử. |
| RISK-002 | Label Availability. Đơn được tạo trước mốc huấn luyện có thể chỉ giao xong hoặc có nhãn quan sát được sau mốc đó. | Huấn luyện hồi cứu dùng thông tin của tương lai dù đã chia theo thời gian. | Định nghĩa mốc quan sát nhãn từ dữ liệu và giả định nguồn. Kiểm tra theo cutoff của từng split/fold, loại các nhãn chưa sẵn có khi cần và báo số đơn bị ảnh hưởng. | TASK 04, TASK 06, TASK 17 | Mở · khoảng đặt–giao quan sát tới 209,63 ngày; chưa có mốc nhập nhãn. |
| RISK-003 | Feature Availability. Phí vận chuyển, dòng hàng, địa chỉ hoặc thông tin sản phẩm có thể phản ánh trạng thái cập nhật sau tạo đơn. | Đầu vào hồi cứu khác dữ liệu lúc suy luận và có thể làm sai đánh giá. | Feature Dictionary ghi nguồn, mốc và lý do khả dụng từng trường. Kiểm tra phiên bản và ý nghĩa dữ liệu. Giữ biến chỉ khi có bằng chứng phù hợp với cutoff. | TASK 02, TASK 04–05, TASK 15, TASK 17 | Mở · đã kiểm kê schema. Phí vận chuyển và khoảng cách vẫn UNKNOWN tại cutoff. |
| RISK-004 | Class Imbalance. Lớp giao trễ có thể ít hơn đáng kể, mức chênh chưa biết. | Accuracy có thể che khuất khả năng nhận diện đơn trễ. Một số fold/nhóm có ít mẫu dương. | Kiểm tra số lớp theo split/fold, dùng AP chính, báo Precision, Recall, F1 và support, kiểm tra class weight theo đối chứng. | TASK 03, TASK 06–09, TASK 11 | Mở · chưa khảo sát tỷ lệ. |
| RISK-005 | Selection Bias do huấn luyện/đánh giá trên đơn có nhãn hợp lệ. | Tập gán nhãn có thể khác toàn bộ đơn tạo, nhất là đơn hủy, chưa giao hoặc ở sát cuối kỳ. | Đối soát số đơn đủ/không đủ nhãn theo kỳ/khu vực và lý do. Mô tả quần thể đích trong EDA, metrics, báo cáo và ứng dụng. | TASK 02–04, TASK 06, TASK 14–16 | Mở · Cohort đã khóa ở 96.470 đơn. Đã đối soát sai lệch theo thời gian, bang và trạng thái. Theo dõi tính đại diện khi đánh giá tại TASK 06. |
| RISK-006 | Missing Values ở mốc, khóa, tọa độ, cân nặng hoặc kích thước. | Mất nhãn, giảm độ phủ mô hình hoặc làm lệch phân bố nhóm. | Thống kê missing theo trường, nguồn và nhóm. Tách quy tắc cho nhãn khỏi imputation cho feature. Fit imputation trên Train/fold tương ứng. | TASK 02–06, TASK 17 | Mở · 2.965 đơn thiếu giao thực tế; mỗi trường khối lượng/kích thước thiếu 2 dòng sản phẩm. |
| RISK-007 | Outliers do sai đơn vị, lỗi thu thập hoặc giao dịch thực sự bất thường. | Méo thống kê, distance/khối lượng và độ nhạy mô hình. | Đối soát đơn vị và mức bất thường. Phân biệt lỗi với trường hợp hợp lệ. Nếu capping được duyệt, fit trên Train và kiểm tra độ nhạy. | TASK 03–06, TASK 12 | Mở · chưa đặt ngưỡng. |
| RISK-008 | Sai lệch ghép nhiều bảng, nhất là quan hệ một-nhiều/nhiều-nhiều và khóa thiếu. | Nhân đơn, trùng mặt hàng hoặc sai tổng phí/khối lượng, làm lệch mẫu số. | Kiểm tra khóa, cardinality, dòng không ghép được, số dòng trước/sau và tính duy nhất `order_id`. Tổng hợp mặt hàng về cấp đơn trước khi kết hợp cần thiết. | TASK 02, TASK 04–05, TASK 17 | Đã kiểm soát tại TASK 04 bằng ZIP duy nhất và kiểm tra cardinality. Kiểm tra lại khi bổ sung các phép ghép ở TASK 05. |
| RISK-009 | Sai số tọa độ hoặc khoảng cách proxy theo mã bưu chính. | Ước lượng không phản ánh tuyến thực tế. Tọa độ trùng, thiếu hoặc sai có thể bóp méo kết quả. | Kiểm tra độ phủ, miền giá trị và phân tán tọa độ theo khóa. Trình cách chọn tọa độ đại diện và kiểm tra độ nhạy giữa các cách hợp lệ. | TASK 02, TASK 04–05, TASK 12 | Mở · Đã chốt median theo DEC-039. Còn giới hạn proxy địa lý, cutoff và cách áp dụng vào khoảng cách ở TASK 05. |
| RISK-010 | Đơn có nhiều người bán hoặc nhiều mặt hàng. | Một giá trị khoảng cách đại diện có thể che mất độ phân tán hoặc gán sai liên hệ người bán–mặt hàng. | Thống kê số người bán mỗi đơn. Trình các cách tổng hợp khoảng cách và kiểm tra độ nhạy. Đối chiếu tổng phí và hàng hóa với dòng hàng thực tế. | TASK 02, TASK 04–05, TASK 13 | Mở · 9.803 đơn nhiều item và 1.278 đơn nhiều người bán; chưa chốt tổng hợp. |
| RISK-011 | Phân bố feature, tỷ lệ nhãn hoặc hiệu quả dự báo có thể thay đổi theo thời gian. | Mô hình phát triển trên giai đoạn đầu có thể hoạt động kém ở giai đoạn sau. | Chia thời gian, kiểm tra độ ổn định trên các fold phát triển, báo kết quả theo kỳ nếu đủ mẫu và kiểm tra Test theo giao thức đã khóa. | TASK 03, TASK 06, TASK 10–12 | Mở · chưa đo biến động. |
| RISK-012 | Khả năng tổng quát bị giới hạn bởi nền tảng, khu vực và thời kỳ của Olist. | Kết quả có thể không phù hợp với doanh nghiệp, thị trường hoặc giai đoạn khác. | Ghi độ phủ thực tế trong Data Card. Công bố phạm vi áp dụng, dùng đánh giá theo thời gian và trình bày giới hạn ngoại suy trong báo cáo. | TASK 02, TASK 11, TASK 14–16, TASK 18 | Mở · chưa có đánh giá ngoài Olist. |
| RISK-013 | Nhầm mối liên hệ, tầm quan trọng đặc trưng hoặc thay đổi điểm What-if với tác động nhân quả. | Dễ đề xuất can thiệp nghiệp vụ chưa được kiểm chứng. | Rà soát cách diễn đạt và số liệu. Mô tả What-if là thay đổi điểm mô hình với đầu vào khả thi, nêu các yếu tố gây nhiễu có thể có. | TASK 03, TASK 12–14, TASK 18 | Mở · chưa có thực nghiệm để diễn giải. |
| RISK-014 | Tuning, CV hoặc giải thích mô hình tốn CPU, RAM và thời gian trên máy cá nhân. | Thực nghiệm gián đoạn hoặc so sánh hao phí khi mỗi phương pháp có ngân sách khác nhau. | Chạy kiểm tra nhỏ ở giai đoạn thiết lập. Ghi ngân sách tìm kiếm, mức song song, thời gian/độ phức tạp và tiêu chí giảm tải vẫn giữ giao thức. | TASK 06, TASK 08–09, TASK 14, TASK 17 | Mở · chưa đo tài nguyên nghiên cứu. |
| RISK-015 | Khả năng tái lập suy giảm nếu thiếu phiên bản, split, seed, artefact hoặc hướng dẫn. | Không chạy lại được kết quả hoặc kết quả lệch mà không giải thích được. | Ghi nguồn/phiên bản dữ liệu, cấu hình fold, tham số, seed, thư viện, mô hình và ngưỡng. Chạy lại, đối chiếu với bản đã ghi. | TASK 06, TASK 10–11, TASK 17–18 | Mở · môi trường nền đã kiểm tra, pipeline chưa có. |
| RISK-016 | Dùng AI sai quy định khi sao chép nguyên văn, tạo kết quả/tài liệu tham khảo giả, bỏ nhật ký hoặc để AI thay lập luận. | Vi phạm quy định học phần và khó bảo vệ kết quả. | Ghi nhật ký, đối chiếu nguồn thật, sinh viên tự thiết kế/xác nhận thí nghiệm, kiểm chứng số liệu và chuẩn bị vấn đáp cá nhân. | TASK 00–19, đối chiếu tại TASK 18–19 | Mở · đã có nhật ký, sinh viên tiếp tục kiểm chứng. |
| RISK-017 | Khác biệt nhãn khi so sánh theo ngày lịch hoặc timestamp, nhất là giao cùng ngày hạn hoặc mốc có giờ mặc định. | Tỷ lệ lớp, tập đủ điều kiện và kết quả đánh giá có thể thay đổi. | Khảo sát tính hợp lệ và cách lưu giờ, định lượng đơn đổi nhãn hoặc bị loại theo từng cách. Trình sinh viên chốt trước khi dùng nhãn chính thức theo DEC-022. | TASK 02, TASK 04, TASK 06 | Mở · tất cả mốc dự kiến là 00:00:00, có 1.292 giao cùng ngày dự kiến. DEC-035 đã chốt cách gán nhãn và W09/W18 đã RESOLVED. Quy ước giờ hết hạn vẫn là giới hạn khi diễn giải. |

[Bằng chứng chất lượng dữ liệu](../results/data_profile/data_quality_summary.csv) · [Phép ghép thử](../results/data_profile/join_cardinality.csv) · [Độ phủ nhãn](../results/data_profile/target_availability.csv) · [Độ phủ và cutoff đặc trưng](../results/data_profile/feature_availability.csv)

Các đầu việc mới vẫn DEFERRED theo [Decision Log](decisions/DECISION_LOG.md). W18 theo dõi RISK-017, W19 theo dõi RISK-008–009, W20 theo dõi RISK-010, W21 theo dõi RISK-003, W22 theo dõi RISK-005–006 và W23 theo dõi tính hợp lệ mốc thời gian liên quan RISK-002/017. Nghiệm thu TASK 02 xác nhận bằng chứng khảo sát. Các rủi ro tương ứng vẫn mở.

## Bằng chứng bổ sung tại TASK 03

Sinh viên đã nghiệm thu các bằng chứng EDA. DEC-034 có phạm vi quy tắc tham chiếu mô tả. Các rủi ro dưới đây vẫn mở và 14 mục W giữ trạng thái DEFERRED. [Decision Log](decisions/DECISION_LOG.md)

- RISK-002 và RISK-017. Hai cách so sánh ngày giao làm đổi nhãn tạm của 1.292 trên 96.470 đơn đủ điều kiện. Trong nhóm này, 1.373 đơn có cờ bất thường thứ tự thời gian. W18 và W23 tiếp tục DEFERRED. [Bảng chuyển nhãn](../results/eda/tables/label_transitions.csv)
- RISK-005–007 và RISK-009–010. Có 497 đơn có nhãn tạm thiếu ít nhất một trường trong phép kiểm tra đủ dữ liệu EDA. Trong 1.269 đơn thiếu khoảng cách tạm, 481 đơn có nhãn. Cách xử lý ZIP và tổng hợp khoảng cách theo người bán chỉ áp dụng cho EDA. [Kiểm tra chất lượng](../results/eda/tables/quality_by_group.csv) · [Đề xuất tiền xử lý](preprocessing_proposals.md)
- RISK-001, RISK-003 và RISK-011. Tỷ lệ theo thời gian và nhóm đặc trưng được mô tả trên toàn kỳ, kèm số đơn có nhãn và độ phủ. Các giả thuyết cần được kiểm chứng trên tập phát triển trước khi dùng để chọn biến hoặc cách tiền xử lý. [Giao thức EDA](eda_findings.md)

## Bằng chứng đã nghiệm thu tại TASK 04

- RISK-002/003/017. Đã đối chiếu timestamp với ngày lịch trên cùng cohort và ghi vai trò các cột. Khả dụng của nhãn theo thời gian và xác minh năm ứng viên tại cutoff vẫn mở. [Đối chiếu nhãn chính thức](../results/data_preparation/tables/target_summary.csv) · [Column Roles](../results/data_preparation/tables/column_roles.csv)
- RISK-005/006/007. Đã đối soát nguyên nhân mất nhãn, giữ nhóm thiếu đầu vào và tách điểm hiếm ra khỏi lỗi miền giá trị. Phân bố theo tháng và bang còn ảnh hưởng bởi cohort chỉ gồm đơn đã giao. [Funnel](../results/data_preparation/tables/cohort_funnel.csv) · [Phân bố](../results/data_preparation/tables/selection_bias_by_group.csv)
- RISK-008/009/010. Đã kiểm tra grain qua các phép ghép và độ nhạy mean–median, còn giả định tham chiếu ZIP tĩnh và cách tính khoảng cách nhiều người bán. [Join Audit](../results/data_preparation/tables/join_audit.csv) · [Geolocation Audit](../results/data_preparation/tables/geolocation_audit.csv)

## Trạng thái sau đóng TASK 04

- W09, W18, W22 và W23 đã RESOLVED theo DEC-035–DEC-038. Rủi ro đại diện theo cohort và thời điểm ghi nhận nhãn tiếp tục theo dõi trong TASK 06.
- W11 và W19 đã hoàn tất phần tích hợp và chuẩn hóa ZIP theo DEC-039–DEC-040. Cách áp dụng vào đặc trưng, khả dụng tại cutoff và xử lý khoảng cách nhiều người bán vẫn chờ TASK 05. [Decision Log](decisions/DECISION_LOG.md)

## Bằng chứng TASK 05 đã nghiệm thu

- RISK-001/003. Set A đối chứng dùng hai biến đã xác nhận. Set B nghiên cứu chính có điều kiện trên snapshot. Khoảng cách, phí và dữ liệu dòng/danh mục có thể phản ánh cập nhật sau cutoff. W21 đã giải quyết chính sách, rủi ro thời điểm dữ liệu của năm biến vẫn mở. Các trường hậu cutoff và ID chỉ giữ vai trò metadata hoặc khóa, không dùng làm X. [Feature Availability](feature_availability.md) · [Leakage Audit](../results/feature_engineering/tables/leakage_audit.csv)
- RISK-009/010. Trong 1.275 đơn nhiều người bán có 1.249 đơn đủ tọa độ. Cả ba phương án giữ thiếu khi một cặp không xác định được. DEC-042 đã khóa max, có thể giải thích theo chặng xa, còn điều kiện triển khai phụ thuộc nguồn địa chỉ và phân công tại cutoff. [Multi-seller Audit](../results/feature_engineering/tables/multi_seller_audit.csv)

## Bằng chứng TASK 06 đã nghiệm thu

- RISK-001/002/005. Đã triển khai split theo thời gian và hai ranh giới purge bằng proxy giao thực tế. Giữ rủi ro chọn lọc đơn giao nhanh và thiếu bằng chứng thời điểm hệ thống ghi nhận nhãn. [Bảng purge](../results/experimental_design/tables/development_label_purge_summary.csv)
- RISK-003/011. A/B dùng cùng membership, và thống kê drift mới chỉ ở development. Rủi ro thời điểm của năm biến Set B vẫn mở. Test LOCKED bằng manifest chín cấu hình và phê duyệt theo quy trình. DEC-057 giữ lựa chọn chính trong B và đối chứng riêng trong A. DEC-061 cấm refit hoặc calibration sau chọn. [Giao thức](experimental_protocol.md)
- RISK-014/015. Đặt ngân sách dự kiến và kiểm thử tái lập trên CPU. Thời lượng tuning chính thức chưa đo, theo dõi ở TASK 09. [Môi trường](../results/experimental_design/environment_observed.json)

## Bằng chứng TASK 07 đã nghiệm thu

- RISK-004. Effective Validation có 537 đơn trễ trên 12.541 đơn. Ở ngưỡng 0,5, Accuracy đạt 95,72% và Recall bằng 0. Khi phát cảnh báo cho cả tập ở ngưỡng tối đa F1, Recall đạt 100% và Precision bằng 4,28%. Giữ AP làm mốc so sánh chính và công bố support cùng metric theo ngưỡng. [Kết quả EXP-01](../results/baseline/tables/baseline_metrics.csv)
- RISK-002/005/011. Tỷ lệ trễ Effective Train là 6,81%, Effective Validation là 4,28%. Khác biệt gắn với giai đoạn quan sát và quy tắc maturity. Giữ giới hạn đại diện của cohort giao thành công và rủi ro chọn lọc theo proxy giao thực tế. [Bảng purge development](../results/experimental_design/tables/development_label_purge_summary.csv)

## Bằng chứng TASK 08 đã nghiệm thu

- RISK-003/004. LR-B, LGBM-B và RF-B vượt cả hai mốc AP Before Tuning. DT-B giảm AP so với DT-A. Khả dụng của các biến Set B vẫn có điều kiện và chênh lệch AP trên development mang tính mô tả. [So sánh A/B](../results/default_models/tables/set_ab_comparison.csv)
- RISK-014/015. Tiến trình khởi chạy venv trên Windows có thể làm sai phạm vi đo RSS. Đã xác minh cách đo theo PID Python worker trên RF-B, đạt 429,4 MiB trong lượt kiểm chứng. Runtime và RSS phát sinh khi xác minh được lưu riêng. [Bằng chứng RF-B](../results/default_models/resource_verification_rf_b.json)

## Bằng chứng TASK 09 đã nghiệm thu

- RISK-014/015. Có bốn trial RF-B timeout theo trần 300 giây. Một trường hợp trùng với Windows vào chế độ chờ. Giữ bằng chứng từng fold, loại trial thiếu kết quả khỏi xếp hạng và để lịch đã đăng ký chạy hết. Cả 16 nhóm có ứng viên hợp lệ. [Lượt timeout](../results/tuning/tables/failed_timeout_trials.csv) · [Sự kiện gián đoạn](../results/tuning/execution_interruptions.json)

## Bằng chứng TASK 11 chờ nghiệm thu

- RISK-003/004/011. Bốn cấu hình Set B giảm AP trên Test còn bốn cấu hình Set A tăng. Kết quả mô tả hai giai đoạn, với điều kiện khả dụng của Set B và tỷ lệ dương tương đương giữa Validation và Test. Giữ vai trò đã khóa, phân tích tiếp trên dự báo đã lưu khi được duyệt. [So sánh Validation–Test](../results/final_test/tables/validation_test_comparison.csv)
