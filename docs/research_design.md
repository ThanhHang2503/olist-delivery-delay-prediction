# Đặc tả nghiên cứu — Dự báo nguy cơ giao hàng trễ trong thương mại điện tử

**Phạm vi tài liệu** Đặc tả TASK 01 đã được sinh viên nghiệm thu. Chín mục tiêu M01–M09 và bảy câu hỏi RQ-01–RQ-07 đã LOCKED theo DEC-027. Mười tiêu chí S01–S10 đã LOCKED theo DEC-028. Xem [Decision Log](decisions/DECISION_LOG.md) và [báo cáo TASK 01](task_reports/task_01/TASK_01_REPORT.md).

## 1. Bối cảnh và vấn đề

Ngày giao dự kiến là mốc để khách hàng lên kế hoạch nhận hàng và để đội vận hành theo dõi tiến độ. Khi đơn hàng giao muộn, khách hàng có thể cần đổi kế hoạch hoặc liên hệ hỗ trợ. Đội logistics và chăm sóc khách hàng có thể phải xử lý thêm yêu cầu theo dõi, giải thích và phối hợp. Đây là các tác động tiềm năng trong bối cảnh nghiệp vụ của đề tài.

Phân tích sau giao hàng giúp phát hiện giai đoạn và nhóm đơn hay giao trễ, nhưng kết quả của từng đơn chỉ biết được về sau. Đồ án kiểm tra liệu dữ liệu thực sự có tại **thời điểm tạo đơn** có giúp xếp hạng nguy cơ sớm hay không. Việc đánh giá trên các đơn tạo muộn hơn mô phỏng sử dụng cho đơn tương lai. Bằng chứng dự kiến là khả năng dự báo hồi cứu trên Olist. Ảnh hưởng của việc can thiệp đến tỷ lệ giao trễ cần một nghiên cứu triển khai khác. [Tài liệu căn cứ, bản đăng ký mục 1–2](references/README.md)

## 2. Mục tiêu và sản phẩm

**Mục tiêu tổng quát** Mô tả tình trạng giao trễ trong dữ liệu Olist và đánh giá khả năng dự báo nhị phân lúc tạo đơn. Dùng cùng một giao thức theo thời gian để so sánh phương pháp, giải thích sai số, trình bày kết quả trên Streamlit và hỗ trợ chạy lại nghiên cứu trên máy cá nhân.

| Mục tiêu cụ thể | Câu hỏi hoặc tiêu chí | TASK | Sản phẩm dự kiến |
| --- | --- | --- | --- |
| M01. Mô tả tỷ lệ và phân bố giao trễ theo thời gian, khu vực | RQ-01 | TASK 02–04 | Data Card, Data Dictionary, bảng và biểu đồ EDA |
| M02. Khảo sát mối liên hệ theo thời điểm tạo đơn, vận chuyển và hàng hóa | RQ-02–03 | TASK 03–05 | Bảng đối chiếu theo nhóm, biểu đồ và Feature Dictionary |
| M03. Xây dựng bài toán phân loại và đo tín hiệu dự báo tại lúc tạo đơn | RQ-04 | TASK 04–08, TASK 11 | `clean_orders.csv`, kiểm tra availability, baseline, pipeline và kết quả đánh giá |
| M04. So sánh bốn mô hình và đánh giá tuning, class weight, threshold | RQ-04–05 | TASK 06–11 | Giao thức thực nghiệm, cấu hình và bảng metrics trước/sau tuning |
| M05. Phân tích cảnh báo nhầm, bỏ sót và độ nhạy | RQ-05, RQ-07 | TASK 09–12 | Ma trận nhầm lẫn, đường cong Precision–Recall và bảng lỗi theo nhóm |
| M06. Giải thích kết quả và giới hạn sử dụng | RQ-07 | TASK 12, TASK 14 | Phân tích lỗi, hệ số Logistic Regression, tầm quan trọng đặc trưng và thảo luận |
| M07. Thực hiện thí nghiệm do sinh viên tự thiết kế và khảo sát kịch bản | RQ-06 | TASK 06, TASK 13 | Giả thuyết do sinh viên xác nhận, ma trận Ablation và kết quả What-if |
| M08. Minh họa quy trình phân tích và dự báo trên Streamlit | S10, kết quả RQ-01–07 | TASK 15–16 | Inference pipeline, ứng dụng và bằng chứng đối chiếu đầu ra |
| M09. Bảo đảm khả năng tái lập và đáp ứng yêu cầu đồ án | S08–09 | TASK 00–19, trọng tâm TASK 17–19 | Mã nguồn, hướng dẫn, phiên bản phụ thuộc, kết quả lưu, nhật ký và bộ sản phẩm nộp |

## 3. Câu hỏi nghiên cứu đã phê duyệt

Bảy câu hỏi bao phủ tám hướng trong chỉ thị. RQ-04 gộp kiểm tra tín hiệu dự báo với so sánh mô hình vì cả hai dùng một giao thức, cùng dữ liệu và cùng baseline. RQ-01 mô tả **giai đoạn và khu vực**. RQ-02 tập trung vào **giờ tạo đơn và ngày trong tuần** để tránh trả lời lặp.

| Mã và câu hỏi | Mục đích và dữ liệu cần | Phương pháp dự kiến | Chỉ số hoặc bằng chứng | TASK và sản phẩm |
| --- | --- | --- | --- | --- |
| RQ-01. Giao trễ phân bố thế nào theo giai đoạn và khu vực trong các đơn Olist đủ điều kiện? | Mô tả thực trạng. Dùng Orders và Customers, mốc tạo/giao/dự kiến, nhóm khu vực đã xác minh. | Tổng hợp theo kỳ tạo đơn và khu vực, ghi độ phủ nhãn và cỡ nhóm. | Số đơn trễ, số đơn có nhãn hợp lệ, tỷ lệ trễ và số đơn thiếu nhãn theo nhóm. | TASK 02–04. Data Card, bảng tỷ lệ và biểu đồ theo giai đoạn/khu vực. |
| RQ-02. Giờ tạo đơn và cuối tuần liên hệ thế nào với tỷ lệ giao trễ? | Khảo sát tín hiệu thời gian. Dùng Orders và hai biến thời gian dự kiến. | Đối chiếu nhóm giờ và ngày làm việc/cuối tuần, xem mức ổn định theo giai đoạn hoặc khu vực khi đủ mẫu. | Tỷ lệ, chênh lệch tỷ lệ, mẫu số và nhóm có ít quan sát. | TASK 03–05. Bảng chéo và biểu đồ nhóm thời gian. |
| RQ-03. Các đặc điểm vận chuyển và hàng hóa liên hệ thế nào với giao trễ? | Khảo sát khoảng cách, phí vận chuyển, số mặt hàng, khối lượng và thể tích ở cấp đơn. Dùng khóa liên kết của sáu bảng dự kiến. | Đối chiếu phân bố theo lớp và tỷ lệ theo nhóm giá trị, xem missing/outlier và đơn nhiều người bán. | Cỡ nhóm, tỷ lệ trễ, mô tả phân bố và mức thiếu dữ liệu. | TASK 03–05. Bảng EDA, biểu đồ và Feature Dictionary. |
| RQ-04. Các đặc trưng có tại lúc tạo đơn cung cấp khả năng dự báo đến đâu, và các mô hình khác nhau thế nào so với Majority Class? | Đo tín hiệu dự báo và đối chiếu phương pháp. Dùng dữ liệu đã gán nhãn, chia theo thời gian và chỉ chứa đặc trưng đủ điều kiện. | So sánh Majority Class, Logistic Regression, Decision Tree, Random Forest và LightGBM theo cùng giao thức. Chọn mô hình trên Validation, đánh giá cuối trên Test khóa. | AP theo mô hình và chênh lệch tuyệt đối so với baseline. Báo cáo thêm PR Curve, chỉ số theo ngưỡng và chi phí tính toán theo giao thức. | TASK 05–11. Bảng xếp hạng Validation, cấu hình đã chốt và kết quả Test. |
| RQ-05. Tuning, class weight và ngưỡng cảnh báo thay đổi kết quả ra sao? | Phân biệt thay đổi khả năng xếp hạng và thay đổi quyết định cảnh báo. Dùng điểm dự báo và nhãn trên các tập phát triển. | So sánh trước/sau tuning và có/không class weight theo các cặp cấu hình đối chứng. Quét ngưỡng trên Validation với điểm dự báo cố định. | So sánh AP cho cấu hình mô hình. Dùng Precision, Recall, F1, FP/FN cho ngưỡng. Thay ngưỡng trên cùng điểm dự báo giữ nguyên AP. | TASK 06, TASK 09–10, TASK 12. Bảng tuning, class weight, đường cong và bảng độ nhạy. |
| RQ-06. Từng nhóm đặc trưng đóng góp thế nào và điểm dự báo phản ứng ra sao trước các kịch bản đầu vào hợp lệ? | Đo giá trị bổ sung của các nhóm thời gian, vận chuyển, hàng hóa. Dùng đặc trưng đã thẩm định và các đầu vào What-if có căn cứ. | Đối chiếu Full Model với từng biến thể bỏ một nhóm theo thiết kế đã duyệt. Giữ thuật toán, tham số, split và giao thức, fit lại pipeline tương ứng. Dùng What-if cho các đầu vào nhất quán và khả thi. | Chênh lệch AP và chỉ số phụ theo giao thức, mức thay đổi điểm dự báo theo kịch bản. | TASK 06, TASK 13. Giả thuyết do sinh viên xác nhận, bảng Ablation và kết quả What-if. |
| RQ-07. Mô hình hay bỏ sót hoặc cảnh báo nhầm trong những nhóm đơn nào và kết quả có giới hạn gì? | Nhận diện điều kiện mô hình có thể kém tin cậy. Dùng nhãn, điểm dự báo, dự đoán đã khóa, biến phân nhóm và mô hình. | Đối chiếu FP/FN theo giai đoạn, khu vực và đặc điểm đơn. Dùng hệ số Logistic Regression và tầm quan trọng đặc trưng phù hợp để diễn giải. | Số lỗi và mẫu số theo nhóm, FNR trong nhóm thực tế trễ, FPR trong nhóm thực tế đúng hạn, bằng chứng giải thích và giới hạn. | TASK 11–14. Confusion Matrix, bảng lỗi theo nhóm, hình giải thích và thảo luận. |

**Quy tắc đối chiếu** Theo DEC-028, khi báo tỷ lệ theo nhóm, ghi tổng số đơn, số đơn trễ, mẫu số là số đơn có nhãn hợp lệ và độ phủ nhãn (số đơn có nhãn hợp lệ chia cho tổng số đơn trong nhóm). Báo cáo số đơn không có nhãn và lý do loại. Các thực nghiệm có thể ảnh hưởng đến lựa chọn mô hình phải hoàn thành trên dữ liệu phát triển trước khi mở Test. TASK 06 chốt thứ tự thực hiện theo W14. TASK 03 có thể khảo sát chất lượng mốc thời gian trước khi TASK 04 phê duyệt nhãn. Tỷ lệ giao trễ dùng để kết luận phải theo quy tắc đã duyệt tại TASK 04. Sau khi mở Test, phân tích chỉ phục vụ đánh giá và thảo luận kết quả đã khóa. Dữ liệu quan sát hỗ trợ phân tích **mối liên hệ**. Kết quả Ablation và What-if mô tả hoạt động của mô hình trong các cấu hình đã xét.

## 4. Phạm vi và dữ liệu

Đối tượng nghiên cứu là đơn hàng thương mại điện tử trong **Brazilian E-Commerce Public Dataset by Olist**. Đơn vị quan sát là `order_id`. Khoảng thời gian, phạm vi địa lý, cỡ mẫu và tỷ lệ nhãn hợp lệ cần được xác minh tại TASK 02–04. Các kết luận mô tả chỉ áp dụng cho quần thể đủ điều kiện của dữ liệu nghiên cứu. Mức đại diện cho thị trường, nền tảng khác hoặc giai đoạn mới chưa được kiểm chứng. [Tài liệu căn cứ, bản đăng ký mục 2](references/README.md)

| Bảng dự kiến | Vai trò trong nghiên cứu |
| --- | --- |
| `olist_orders_dataset.csv` | Mốc tạo, giao thực tế và dự kiến. Khóa đơn và khách hàng. |
| `olist_order_items_dataset.csv` | Liên kết đơn, mặt hàng, sản phẩm và người bán. Nguồn số mặt hàng và phí vận chuyển dự kiến. |
| `olist_products_dataset.csv` | Thuộc tính khối lượng và kích thước sản phẩm dự kiến. |
| `olist_sellers_dataset.csv` | Liên kết người bán với khu vực và mã bưu chính. |
| `olist_customers_dataset.csv` | Liên kết khách hàng với khu vực và mã bưu chính. |
| `olist_geolocation_dataset.csv` | Tọa độ theo mã bưu chính cho biến khoảng cách. |

Bài toán giới hạn ở **phân loại nhị phân giao trễ**. Hoàn trả hàng, đánh giá khách hàng, phát hiện gian lận, dự báo doanh thu, tối ưu tuyến đường và dự báo chính xác thời gian giao hàng nằm ngoài phạm vi. Quan hệ giữa các khóa, quy tắc tổng hợp và khả năng dùng từng trường phải được kiểm tra trước khi tạo một hàng cho mỗi đơn.

## 5. Đặc tả dự báo và bảy đặc trưng dự kiến

| Thành phần | Đặc tả |
| --- | --- |
| Target | `is_delayed`, phân loại nhị phân. Lớp 1 là giao muộn hơn mốc dự kiến, lớp 0 là giao đúng hoặc sớm hơn mốc dự kiến theo quy tắc sẽ được duyệt. |
| Điều kiện nhãn | Dùng `order_delivered_customer_date` và `order_estimated_delivery_date` có giá trị hợp lệ. Đơn chưa giao, hủy hoặc thiếu mốc hợp lệ không mặc định là lớp 0. TASK 04 trình quy tắc đủ điều kiện và định lượng khác biệt giữa so sánh ngày lịch và timestamp theo DEC-022. |
| Prediction Cutoff | `order_purchase_timestamp`, lúc tạo đơn, theo DEC-004 và DEC-021. |
| Đầu vào | Chỉ dùng trường có bằng chứng khả dụng tại cutoff. Mốc giao thực tế, mốc bàn giao đơn vị vận chuyển, trạng thái cuối, review và các biến suy ra từ kết quả giao hàng bị loại khỏi đầu vào. |
| Đầu ra | Xác suất ước lượng giao trễ và nhãn theo threshold đã khóa. AP đánh giá xếp hạng rủi ro. Chất lượng xác suất cần bằng chứng riêng, chẳng hạn Brier Score nếu phù hợp theo giao thức TASK 06. |
| Label Availability | Nhãn do dữ liệu giao hàng xác định sau cutoff. TASK 06 phải kiểm tra thời điểm nào nhãn đã quan sát được cho từng tập/fold, riêng với việc kiểm tra feature có tại lúc tạo đơn. |

Kiểu và trường dưới đây là dự kiến. TASK 02 xác minh schema và khóa. TASK 04 kiểm chứng tích hợp. TASK 05 xác minh provenance, tính khả dụng và quy tắc tổng hợp trước khi trình Feature Set chính thức.

| Đặc trưng | Ý nghĩa và kiểu dự kiến | Nguồn dự kiến | Khả dụng tại lúc tạo đơn | Rủi ro leakage | Cần xác minh tại TASK 02–05 |
| --- | --- | --- | --- | --- | --- |
| `purchase_hour` | Giờ tạo đơn, số nguyên 0–23 | Orders, `order_purchase_timestamp` | Suy trực tiếp từ cutoff nếu timestamp hợp lệ. | Dùng nhầm giờ xử lý hoặc giờ giao thay cho giờ tạo đơn. | Định dạng, quy ước thời gian, múi giờ và mốc nguồn. |
| `is_weekend_order` | Đơn tạo vào cuối tuần, boolean hoặc 0/1 | Orders, `order_purchase_timestamp` | Suy từ ngày tạo đơn sau khi xác minh quy ước lịch và múi giờ. | Lấy ngày từ mốc xảy ra sau cutoff. | Quy ước lịch và múi giờ của nguồn, kể cả đơn gần nửa đêm. |
| `seller_customer_distance_km` | Khoảng cách địa lý ước lượng giữa người bán và khách hàng, số thực km | Order Items → Sellers, Orders → Customers, khóa mã bưu chính → Geolocation | Có điều kiện nếu vai trò người bán, địa chỉ giao và tọa độ đại diện phản ánh thông tin tại cutoff. | Dùng địa chỉ hoặc phân công người bán sau tạo đơn. | Cardinality, nhiều tọa độ trên mỗi mã và phương án cho đơn nhiều người bán. |
| `freight_value` | Phí vận chuyển ở cấp đơn sau tổng hợp, số thực theo đơn vị tiền tệ của nguồn | Order Items, trường `freight_value` dự kiến | Có điều kiện nếu là chi phí đã biết tại cutoff. | Phí đối soát hay điều chỉnh sau giao. | Mốc ghi nhận, đơn vị, trùng dòng và cấp tổng hợp. |
| Số lượng mặt hàng | Số mặt hàng trong đơn tại cutoff, số nguyên | Order Items, khóa hoặc định danh mặt hàng | Có điều kiện nếu danh sách dòng hàng phản ánh đơn tại cutoff. | Dùng dòng thêm hoặc hủy sau cutoff. | Ý nghĩa số dòng, khóa và số lượng trước/sau join. |
| `order_weight_g` | Tổng khối lượng hàng hóa ở cấp đơn, số thực theo gram | Khối lượng trong Products, liên kết và số lượng trong Order Items | Có điều kiện nếu thuộc tính danh mục và danh sách hàng đã có tại cutoff. | Dùng bản danh mục cập nhật sau cutoff hoặc trọng lượng cân lúc giao. | Đơn vị, missing, sự khác biệt giữa khối lượng danh mục và kiện đóng gói thực tế, cách tổng hợp theo số lượng. |
| `order_volume_cm3` | Tổng thể tích ước lượng từ kích thước sản phẩm, số thực cm³ | Chiều dài, rộng, cao trong Products, liên kết và số lượng trong Order Items | Có điều kiện tương tự khối lượng. | Dùng kích thước kiện hàng ghi sau đóng gói. | Chiều bị thiếu, giá trị bất thường, cách tổng hợp và giới hạn của thể tích ước lượng từ danh mục. |

## 6. Giá trị ứng dụng dự kiến

| Đối tượng | Cách dùng kết quả | Điều kiện diễn giải |
| --- | --- | --- |
| Nhân viên vận hành đơn hàng và logistics | Xếp thứ tự đơn cần theo dõi sớm, kiểm tra các nhóm đơn có nguy cơ trễ cao. | Cần ngưỡng theo năng lực theo dõi và bằng chứng FP/FN trước khi dùng trong vận hành. |
| Bộ phận CSKH và trải nghiệm khách hàng | Chuẩn bị theo dõi hoặc thông báo chủ động khi đơn được gắn cảnh báo. | Điểm dự báo biểu thị rủi ro ước lượng. Cần kiểm chứng lợi ích của việc thông báo bằng bằng chứng triển khai. |
| Quản lý thương mại điện tử | Đối chiếu tình trạng giao trễ theo giai đoạn/khu vực, xem giới hạn của mô hình và chi phí cảnh báo nhầm hoặc bỏ sót. | Dùng mẫu số và độ phủ khi so sánh giữa nhóm. |
| Người phân tích dữ liệu | Kiểm tra kết quả theo cấu hình, tái lập đánh giá và tra cứu mô hình, ngưỡng, đầu vào dùng để dự báo. | Dùng cùng pipeline và phiên bản artifact đã kiểm thử. |

Streamlit hỗ trợ trình bày EDA, so sánh kết quả, giải thích và minh họa suy luận từ pipeline đã chốt. TASK 15–16 phụ trách triển khai, và thiết kế giao diện chờ phê duyệt riêng tại TASK 16.

## 7. Tiêu chí thành công đã phê duyệt

| Mã | Nhóm | Bằng chứng cần đạt | TASK |
| --- | --- | --- | --- |
| S01 | Chất lượng dữ liệu | Schema, đơn vị, khóa và missing/outlier được kiểm tra. Có báo cáo cardinality, số dòng trước/sau tích hợp và kiểm tra duy nhất theo `order_id`. | TASK 02–05 |
| S02 | Target đúng | Có quy tắc được duyệt, ví dụ kiểm tra điều kiện biên, nhóm không có nhãn và số đơn theo từng lý do. | TASK 04 |
| S03 | Kiểm soát leakage | Có bằng chứng availability của đặc trưng và nhãn, kiểm tra tách thời gian và log fit preprocessing trên dữ liệu huấn luyện tương ứng. | TASK 04–06, TASK 17 |
| S04 | Giao thức công bằng | Dùng split thời gian 70/15/15, Time-series CV trên Train, tiêu chí chọn trên Validation. Cùng quy tắc dữ liệu/đánh giá, ghi khác biệt preprocessing hợp lý theo mô hình. Test khóa đến khi chốt. | TASK 06–11 |
| S05 | Hiệu quả dự báo | Báo AP và chênh lệch AP so với Baseline, chỉ số theo ngưỡng, độ ổn định và chi phí trên cùng tập, kể cả với thực nghiệm không cải thiện. | TASK 06–11 |
| S06 | Khả năng giải thích | Có giải thích phương pháp, hệ số Logistic Regression, importance khi phù hợp, Ablation và phân tích FP/FN. Ghi rõ giới hạn diễn giải. | TASK 12–14 |
| S07 | Giá trị nghiệp vụ | Mỗi insight có tỷ lệ/mẫu số hoặc bằng chứng thực nghiệm và dẫn tới hành động có thể cân nhắc. Có ghi phạm vi và độ phủ. | TASK 03, TASK 12–16 |
| S08 | Tái lập | Môi trường, seed, split, dữ liệu nguồn, pipeline, model, tham số, ngưỡng và kết quả có đường dẫn/phiên bản. Chạy lại trên máy cá nhân đối chiếu kết quả. | TASK 06, TASK 17–18 |
| S09 | Đáp ứng môn học | Ma trận truy vết gắn bằng chứng thực tế. Có Data Card, nhật ký, thí nghiệm do sinh viên thiết kế, báo cáo và tài liệu bảo vệ. | TASK 01–19 |
| S10 | Mô hình và ứng dụng nhất quán | Cùng đầu vào và artifact được khóa, pipeline nghiên cứu và Streamlit cho ra điểm xác suất và nhãn phù hợp trong giới hạn sai số xác định khi kiểm thử. | TASK 15–17 |

**Average Precision (AP)** là chỉ số chính đã LOCKED. Nếu báo cáo cả PR-AUC tính bằng tích phân hình thang, ghi tên và cách tính riêng. TASK 06 chốt tiêu chí định lượng, cách xử lý khi kết quả gần nhau và phương án chọn ngưỡng theo Precision/Recall hoặc đánh đổi nghiệp vụ. TASK 01 để mở các ngưỡng này. [Decision Log](decisions/DECISION_LOG.md) · [Ma trận yêu cầu](requirements_traceability.md) · [Danh mục rủi ro](risk_register.md)
