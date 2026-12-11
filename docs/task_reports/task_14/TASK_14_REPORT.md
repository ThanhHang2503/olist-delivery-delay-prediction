# Báo cáo TASK 14 — Explainability & Discussion

**TASK 13 — CLOSED_LOCAL. TASK 14 — PASS, CHỜ NGHIỆM THU. SELECTION — LOCKED. TEST — EVALUATED_LOCKED. QUYỀN HẬU KIỂM DEC-066 — CLOSED.**

Sinh viên đã nghiệm thu TASK 13. Đã xác minh lại SHA-256 và kích thước của 18 artifact, tái sử dụng bằng chứng kiểm tra năm cấu hình, 10 dòng metric và 3.256 cặp What-if. Cleanup xóa 0 tệp. Không chạy lại Ablation hoặc What-if. Theo DEC-068, mọi phép tính mới trong TASK 14 dùng LR-B-before và preprocessing đã khóa, trên 64.429 đơn Effective Train hoặc 12.541 đơn Effective Validation. Phần thảo luận Test dùng bảng tổng hợp đã lưu. [Hồ sơ đóng TASK 13](../task_13/approval.json) · [Manifest TASK 14](../../../results/explainability/manifest.json)

## EX-01 — Hệ số Logistic Regression

Log-odds lớp giao trễ là `b + Σ βⱼzⱼ`, trong đó `zⱼ` là giá trị sau preprocessing. Score lớp 1 là sigmoid của log-odds. Intercept **−2,620029** tương ứng score **0,067860** khi tất cả cột biến đổi bằng 0. Với sáu biến chuẩn hóa, 0 tương ứng trung bình Effective Train sau điền median. Cờ cuối tuần giữ 0/1, với 0 là ngày thường. Vector tham chiếu là điểm trên thang mô hình và có thể không tương ứng một giỏ hàng có thật.

| Đặc trưng | β | Hệ số nhân odds khi tăng 1 đơn vị sau preprocessing | Chiều score khi giữ các biến còn lại |
| --- | ---: | ---: | --- |
| Khoảng cách | +0,197610 | 1,21849 | Tăng |
| Cuối tuần | −0,101748 | 0,90326 | Giảm khi chuyển từ ngày thường sang cuối tuần |
| Số dòng hàng | −0,091344 | 0,91270 | Giảm |
| Phí vận chuyển | +0,062222 | 1,06420 | Tăng |
| Trọng lượng | +0,051639 | 1,05300 | Tăng |
| Giờ đặt | +0,027915 | 1,02831 | Tăng theo mã giờ số học |
| Thể tích | −0,001856 | 0,99815 | Giảm rất nhẹ |

Ví dụ, tăng **100 km** tương ứng khoảng **+0,03375 log-odds**, tức odds nhân khoảng **1,0343**, nếu các biến còn lại giữ nguyên. Diễn giải giờ chỉ áp dụng trong mã 0–23, vì mô hình biểu diễn giờ bằng một hệ số tuyến tính. Mỗi hệ số mô tả quy tắc của mô hình với các biến còn lại cố định. [Hệ số, median và scale](../../../results/explainability/tables/coefficients.csv)

## EX-02 — Global Feature Importance

`|βⱼ|` đo độ nhạy cho một đơn vị trên thang sau preprocessing. `mean(|βⱼzⱼ|)` đo độ lớn đóng góp trung bình từ các giá trị thực tế của từng cohort. Khoảng cách đứng đầu theo cả hai cách, với đóng góp tuyệt đối trung bình **0,14359** log-odds trên Train và **0,14176** trên Validation. Cờ cuối tuần có `|β|` hạng **2**, nhưng `mean(|βz|)` hạng **5** trên Train và **6** trên Validation vì ngày thường có `z=0` và đóng góp bằng 0. Số dòng hàng đứng hạng 2 theo đóng góp trung bình trên cả hai tập. [Xếp hạng theo cohort](../../../results/explainability/tables/global_importance.csv) · [Biểu đồ](../../../results/explainability/figures/coefficients_and_contributions.png)

## EX-03 — Permutation Importance

Hoán vị từng cột đầu vào riêng biệt, giữ nguyên pipeline, nhãn và membership Effective Validation. Dùng AP gốc **0,07534945**, seed **42** và **30 lượt mỗi biến**. Mức giảm AP được tính bằng AP gốc trừ AP sau hoán vị. Độ lệch chuẩn mô tả biến thiên giữa các lượt hoán vị (`ddof=0`).

| Đặc trưng | Mức giảm AP trung bình | Độ lệch chuẩn |
| --- | ---: | ---: |
| Khoảng cách | +0,029443 | 0,001616 |
| Số dòng hàng | +0,004454 | 0,000774 |
| Giờ đặt | +0,000909 | 0,000456 |
| Cuối tuần | +0,000257 | 0,000757 |
| Thể tích | +0,000118 | 0,000033 |
| Trọng lượng | −0,001976 | 0,001234 |
| Phí vận chuyển | −0,002855 | 0,002500 |

Giá trị âm nghĩa là AP trung bình trong thí nghiệm tăng khi xáo cột. Hệ số phí vẫn dương vì nó mô tả chiều thay đổi score khi giữ các đầu vào khác cố định. Hoán vị phá các cặp giá trị đang quan sát, ví dụ tổ hợp phí và khoảng cách. Phụ thuộc giữa các biến và thước đo AP giới hạn khả năng quy kết kết quả cho một cột hoặc suy luận giá trị của việc bỏ cột rồi fit lại. Khoảng ±1 độ lệch chuẩn trên biểu đồ mô tả các lượt lặp, không phải khoảng tin cậy cho quần thể. [Bảng tổng hợp](../../../results/explainability/tables/permutation_importance.csv) · [210 lượt](../../../results/explainability/tables/permutation_repeats.csv) · [Biểu đồ](../../../results/explainability/figures/permutation_importance.png)

## EX-04 — Giải thích cấp đơn

Chọn một ví dụ cho mỗi nhóm TP, TN, FP và FN gần ngưỡng nhất trên Effective Validation, cộng một ví dụ riêng có điền giá trị thiếu. Các ví dụ minh họa cơ chế sát ngưỡng. Hàm `explain_log_odds(pipeline, orders)` nhận một hoặc nhiều hàng với đúng tên cột đầu vào, áp dụng preprocessing đã fit rồi trả lại intercept, biến đổi, đóng góp từng biến, log-odds và score. Hàm độc lập với giao diện và giữ index của đầu vào. Sai số tuyệt đối lớn nhất so với `predict_proba` trên toàn Validation là **8,33 × 10⁻¹⁷**.

| Ví dụ | Score | Tổng đóng góp log-odds | Thành phần có độ lớn lớn nhất |
| --- | ---: | ---: | --- |
| TP | 0,07923155 | +0,16719 | Khoảng cách +0,13616 |
| TN | 0,07922986 | +0,16717 | Khoảng cách +0,13869 |
| FP | 0,07926743 | +0,16769 | Khoảng cách +0,11690 |
| FN | 0,07874314 | +0,16048 | Khoảng cách +0,10009 |
| Có điền giá trị | 0,08328739 | +0,22153 | Phí +0,34301 |

Trong ví dụ FN, **−2,62003 + 0,16048 = −2,45955**, cho score khoảng **0,07874**, dưới ngưỡng khóa **0,07923154557075505**. Ví dụ có missing dùng median Train cho khoảng cách. Đóng góp của khoảng cách khi đó là **−0,05415** log-odds. Chi tiết gắn ID và giá trị cấp đơn được lưu local. [Mã giải thích tái sử dụng](../../../src/experimental_design/logistic_explanation.py) · [Bảng ví dụ](../../../results/explainability/tables/local_cases.csv) · [Biểu đồ FP và FN](../../../results/explainability/figures/local_contributions.png)

## EX-05 — Thảo luận nghiên cứu

| Loại | Phát hiện | Diễn giải và phạm vi |
| --- | --- | --- |
| Bằng chứng · TASK 11 | AP của LR-B-before từ 0,07535 trên Validation xuống 0,03876 trên Test, giảm 48,57%. Baseline đạt 0,04284, LR-A-before đạt 0,04930 trên Test. | Mô hình chính khóa theo development có khả năng xếp hạng kém hơn hai đối chứng trên cửa sổ Test đã duyệt. |
| Bằng chứng · TASK 12 | Spearman khoảng cách với nhãn trễ từ +0,0935 ở Validation xuống −0,1617 tháng 8/2018. Phí từ +0,0470 xuống −0,1300. LR-B bỏ sót 372/393 đơn trễ trong phần tháng 8 của Test. | Mối liên hệ đơn biến thay đổi theo thời gian. Khoảng cách ngắn và phí thấp là hai nhóm có nhiều FN, với khả năng chồng lấp mẫu. |
| Bằng chứng · TASK 13 | Bỏ nhóm vận chuyển làm AP Validation giảm 0,03035. Tăng đồng thời khoảng cách và phí trong các cặp What-if khả thi làm score tăng trung vị 0,977 điểm phần trăm. | Ablation đo ảnh hưởng của việc fit lại pipeline theo tập biến. What-if đo phản ứng của pipeline khóa trên development. |
| Bằng chứng · TASK 14 | Khoảng cách dẫn đầu theo `|β|`, đóng góp tuyệt đối trung bình và hoán vị. Phí có hệ số dương nhưng mức giảm AP khi hoán vị âm. | Khoảng cách là tín hiệu nổi trội của LR-B-before trên development. Kết quả nhóm vận chuyển chưa tách được phần AP riêng của phí. |
| Giả thuyết | Mô hình giữ chiều xếp hạng tăng đối với khoảng cách và phí khi liên hệ quan sát với nhãn đổi chiều. | Phù hợp với kết quả TASK 11–14 và cần bằng chứng độc lập để lượng hóa nguyên nhân suy giảm. |
| Giới hạn | Drift được mô tả trên một Test lịch sử, phần tháng 8 không trọn tháng. | Dữ liệu chưa xác lập thay đổi của toàn bộ phân bố điều kiện, tỷ lệ suy giảm quy riêng cho từng biến hoặc quan hệ nhân quả. |

[Final Test](../task_11/TASK_11_REPORT.md) · [Hậu kiểm](../task_12/TASK_12_REPORT.md) · [Ablation và What-if](../task_13/TASK_13_REPORT.md)

## EX-06 — Ý nghĩa nghiệp vụ và giới hạn

- **Đánh đổi cảnh báo.** Tại ngưỡng khóa trên Test, LR-B có 96 TP, 2.186 FP và 524 FN. Đội vận hành sẽ phải xem xét 2.282 cảnh báo theo kịch bản đó, với Precision khoảng 4,21% và Recall 15,48%. LR-A phát hiện 420 đơn trễ nhưng có 8.345 FP. Giá trị nghiệp vụ phụ thuộc chi phí bỏ sót, chi phí rà cảnh báo và khả năng can thiệp sau cảnh báo. Chi phí trong TASK 12 là kịch bản giả định. [Bảng lỗi](../../../results/error_analysis/tables/official_error_counts.csv) · [Kịch bản chi phí](../../../results/sensitivity/tables/business_cost.csv)
- **Conditional snapshot và khả năng tổng quát hóa.** Set B có 2 CONFIRMED, 3 ASSUMED, 2 UNKNOWN tại mốc đặt hàng. Việc các trường có giá trị hồi cứu chưa xác nhận được thời điểm hệ thống vận hành biết chúng. Khoảng cách Haversine là proxy địa lý, không phải chiều dài tuyến giao. Kết quả dựa vào các đơn giao thành công đáp ứng điều kiện phân tích của Olist Brazil trong giai đoạn lịch sử, nên giới hạn khi áp dụng cho cohort khác, giai đoạn mới hoặc địa bàn khác. [Feature Availability](../../feature_availability.md) · [Data Card](../../data_card.md)
- **Label Availability và score.** Mốc giao thực tế được dùng làm proxy cho thời điểm nhãn có thể sử dụng, nên độ trễ cập nhật nhãn nghiệp vụ vẫn có thể khác. Mô hình chưa calibration và chất lượng xếp hạng suy giảm trên Test. Cách hiển thị phù hợp ở phạm vi nghiên cứu là điểm rủi ro của mô hình kèm điều kiện sử dụng. Cần đánh giá forward-in-time, khả dụng đầu vào và hiệu quả nghiệp vụ trước khi dựa vào score để tự động ra quyết định. [Giao thức thực nghiệm](../../experimental_protocol.md)

## EX-07 — Nghiên cứu liên quan

| Chủ đề | Đối chiếu |
| --- | --- |
| Giao trễ trên Olist và khả năng tổng quát hóa theo thời gian | Lan và Wang (2026) ghi nhận suy giảm rõ của Olist từ đánh giá ngẫu nhiên sang đánh giá tương lai và tách xếp hạng, calibration, thời điểm có nhãn. Đồ án cùng đánh giá đơn giao thành công theo trục thời gian, nhưng dùng cohort, đặc trưng, mô hình và giao thức khóa riêng. So sánh định tính về rủi ro suy giảm theo thời gian. |
| Mất cân bằng lớp | Saito và Rehmsmeier (2015) chỉ ra giá trị của đường Precision–Recall khi lớp dương hiếm. Điều này phù hợp với việc dùng AP làm chỉ số chính và công bố thêm Precision, Recall và confusion counts. AP trong đồ án được trình bày riêng với PR-AUC hình thang. |
| Temporal drift | Gama et al. (2014) hệ thống hóa sự thay đổi theo thời gian và các phương pháp thích ứng. TASK 12 ghi nhận đảo chiều đơn biến và giảm hiệu suất. TASK 14 dùng các dấu hiệu đó để xây dựng giả thuyết về suy giảm, với bằng chứng hiện có giới hạn ở kiểm tra mô tả. |
| Explainability | Fisher et al. (2019) đặt permutation importance trong ngữ cảnh mức độ phụ thuộc của mô hình vào biến. Ribeiro et al. (2016) minh họa giải thích cục bộ bằng LIME với các bộ phân loại tổng quát. LR-B-before có cấu trúc tuyến tính trên log-odds nên có thể tách đóng góp chính xác từ chính pipeline đã fit. |

### Tài liệu tham khảo APA 7

Fisher, A., Rudin, C., & Dominici, F. (2019). All models are wrong, but many are useful: Learning a variable’s importance by studying an entire class of prediction models simultaneously. *Journal of Machine Learning Research, 20*(177), 1–81. [JMLR](https://www.jmlr.org/papers/v20/18-760.html)

Gama, J., Žliobaitė, I., Bifet, A., Pechenizkiy, M., & Bouchachia, A. (2014). A survey on concept drift adaptation. *ACM Computing Surveys, 46*(4), Article 44. [https://doi.org/10.1145/2523813](https://doi.org/10.1145/2523813)

Lan, Z., & Wang, Y. (2026). When do e-commerce prediction models fail over time? Cross-task evidence on temporal reliability and model maintenance. *Scientific Reports*. Advance online publication. [https://doi.org/10.1038/s41598-026-80365-9](https://doi.org/10.1038/s41598-026-80365-9) · [Bản Article in Press đã đối chiếu](https://www.nature.com/articles/s41598-026-80365-9_reference.pdf)

Ribeiro, M., Singh, S., & Guestrin, C. (2016). “Why should I trust you?”: Explaining the predictions of any classifier. In J. DeNero, M. Finlayson, & S. Reddy (Eds.), *Proceedings of the 2016 Conference of the North American Chapter of the Association for Computational Linguistics: Demonstrations* (pp. 97–101). Association for Computational Linguistics. [https://doi.org/10.18653/v1/N16-3020](https://doi.org/10.18653/v1/N16-3020)

Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLOS ONE, 10*(3), Article e0118432. [https://doi.org/10.1371/journal.pone.0118432](https://doi.org/10.1371/journal.pone.0118432)

## Xác minh và bàn giao

Kiểm thử mục tiêu **7/7 đạt**. Đã kiểm tra input một hàng, hoán đổi thứ tự cột, từ chối schema không hợp lệ, median imputation, cờ cuối tuần, tái tạo score toàn Validation, ví dụ cấp đơn, xếp hạng, thống kê permutation, SHA-256 và khóa truy cập. Ba PNG và sáu CSV có trong manifest, gồm một CSV cấp đơn được Git ignore. Phương pháp trực tiếp dùng môi trường hiện có. TASK 14 chờ nghiệm thu, TASK 15 chưa bắt đầu. [Kiểm thử](../../../tests/verify_explainability.py) · [Manifest](../../../results/explainability/manifest.json)
