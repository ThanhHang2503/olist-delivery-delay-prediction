# MASTER CONTEXT — OLIST DELIVERY DELAY PREDICTION

## 1. Bối cảnh dự án

Bạn đóng vai trò AI Coding Agent đồng hành cùng tôi trong toàn bộ quá trình thực hiện đồ án môn Phân tích dữ liệu.

- Tên sinh viên: Bùi Thị Thanh Hằng.
- MSSV: xem bản đăng ký lưu cục bộ.
- Tên repository: `olist-delivery-delay-prediction`.
- Tên đề tài: DỰ BÁO NGUY CƠ GIAO HÀNG TRỄ TRONG THƯƠNG MẠI ĐIỆN TỬ (Delivery Delay Prediction).
- Dataset: Brazilian E-Commerce Public Dataset by Olist.
- Loại bài toán: Binary Classification.
- Ngôn ngữ lập trình chính: Python.
- Ứng dụng hỗ trợ: Streamlit.
- Môi trường triển khai: Máy tính cá nhân, ưu tiên chạy local.
- Quản lý mã nguồn: Git và GitHub.

Đây là đồ án phân tích dữ liệu đa phương pháp, yêu cầu xây dựng pipeline hoàn chỉnh, so sánh nhiều mô hình, giải thích kết quả, thực hiện thí nghiệm và bảo đảm khả năng tái lập.

Hai tài liệu căn cứ đã được đối chiếu tại PRE-00.

1. File `DangKyDeTai.docx`.
2. Hình yêu cầu đồ án môn Phân tích dữ liệu của giảng viên.

Nguồn và bản sao được ghi trong [danh mục tài liệu căn cứ](references/README.md). Báo cáo sinh viên nếu phát hiện mâu thuẫn mới có thể ảnh hưởng đến quyết định đã khóa.

## 2. Mục tiêu nghiên cứu

Xem [đặc tả TASK 01](research_design.md) về ánh xạ M01–M09, RQ-01–RQ-07 và S01–S10 đã được sinh viên phê duyệt theo DEC-027 và DEC-028.

- Phân tích thực trạng giao hàng trễ trong thương mại điện tử.
- Xác định các yếu tố liên quan đến nguy cơ giao hàng trễ.
- Phân tích tỷ lệ giao trễ theo thời gian, khu vực và đặc điểm đơn hàng.
- Xây dựng mô hình dự báo nguy cơ giao hàng trễ ngay tại thời điểm tạo đơn.
- So sánh nhiều phương pháp Machine Learning theo cùng giao thức thực nghiệm.
- Phân tích lỗi, độ nhạy và khả năng giải thích của mô hình.
- Rút ra các Insight có ý nghĩa đối với hoạt động logistics.
- Xây dựng ứng dụng Streamlit hỗ trợ phân tích, trực quan hóa và dự báo.
- Bảo đảm toàn bộ kết quả có thể tái lập.

Không mở rộng sang bài toán dự báo hoàn trả hoặc đánh giá khách hàng.

## 3. Dữ liệu và phạm vi nghiên cứu

Sử dụng Brazilian E-Commerce Public Dataset by Olist, Kaggle Version 2, theo DEC-033. Bản dữ liệu nghiên cứu được cố định bằng [SHA-256 của chín CSV nguồn](../results/data_profile/dataset_manifest.csv). Giữ dữ liệu gốc tại `data/raw_data/` và truy vết các kết quả về bản này.

Sáu bảng dữ liệu đã duyệt:

- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_geolocation_dataset.csv`

Có thể đề xuất sử dụng thêm bảng dữ liệu nếu có lý do phù hợp với mục tiêu nghiên cứu, nhưng phải được tôi duyệt trước.

Order Payments, Order Reviews và Product Category Name Translation chỉ thuộc phạm vi kiểm kê. Đồ án tập trung vào dự báo giao trễ. Đánh giá khách hàng, hoàn trả, thanh toán và doanh thu nằm ngoài phạm vi dự báo. [Data Card](data_card.md)

Đơn vị quan sát là một đơn hàng (`order_id`).

Dữ liệu nhiều mặt hàng và nhiều người bán phải được tổng hợp về cấp đơn hàng. Kiểm tra cardinality khi join để tránh nhân bản dữ liệu.

Không mặc định số lượng mẫu hoặc tỷ lệ giao trễ trước khi thực hiện khảo sát thực tế.

Phải xây dựng Data Card, Data Dictionary và tài liệu mô tả quá trình xử lý dữ liệu.

## 4. Target và thời điểm dự báo

Target: `is_delayed`.

Ý nghĩa lớp và điều kiện gán nhãn đã chốt theo DEC-035–DEC-037.

- `is_delayed = 1` nếu ngày lịch của `order_delivered_customer_date` muộn hơn ngày lịch của `order_estimated_delivery_date`. Dùng ngày trong snapshot nguồn. So timestamp là đối chứng. Giờ hết hạn cam kết thực tế của Olist chưa xác minh.
- `is_delayed = 0` nếu ngày giao thực tế không muộn hơn ngày giao dự kiến.
- Cohort yêu cầu khóa đơn hợp lệ và duy nhất, mốc đặt hợp lệ, trạng thái `delivered`, đủ hai mốc giao và chronology trực tiếp hợp lệ. Có 96.470 đơn, gồm 6.534 đơn giao trễ (6,77%). Giữ đơn có nhãn bị thiếu đặc trưng.
- DEC-022 giao TASK 04 đối chiếu hai quy tắc. DEC-034 giữ phạm vi tham chiếu EDA, còn DEC-035 chốt quy tắc cho target chính thức.
- Không mặc định đơn bị hủy, chưa giao hoặc thiếu ngày giao thực tế là giao đúng hạn.

Thời điểm dự báo là `order_purchase_timestamp`, tức thời điểm tạo đơn hàng.

Không sử dụng làm feature các thông tin chỉ phát sinh sau thời điểm dự báo, bao gồm:

- Ngày giao hàng thực tế.
- Thời gian giao hàng thực tế.
- Ngày bàn giao cho đơn vị vận chuyển.
- Trạng thái cuối cùng của đơn hàng.
- Đánh giá của khách hàng.
- Các biến được tính trực tiếp hoặc gián tiếp từ kết quả giao hàng.

Phải kiểm tra tính khả dụng theo thời gian của từng feature.

## 5. Feature Engineering

Bảy đặc trưng ứng viên giữ theo bản đăng ký và nghiệm thu TASK 02:

1. `purchase_hour`.
2. `is_weekend_order`.
3. `seller_customer_distance_km`.
4. `freight_value`.
5. Số lượng mặt hàng.
6. `order_weight_g`.
7. `order_volume_cm3`.

DEC-044 khóa hai phạm vi. Set A — Confirmed dùng hai biến thời gian làm đối chứng. Set B — Extended dùng bảy biến làm phạm vi nghiên cứu chính có điều kiện. Giờ đặt và cuối tuần là CONFIRMED, khoảng cách và phí là UNKNOWN, còn số dòng, trọng lượng và thể tích là ASSUMED. Chỉ diễn giải B là dự báo khi đặt nếu chứng minh đầu vào phản ánh đúng cutoff. A và B dùng cùng cohort, temporal split, quy tắc Label Availability và giao thức đánh giá. Chi tiết thuộc TASK 06. [Feature Availability](feature_availability.md) · [Feature Contract](feature_specification.md)

Có thể đề xuất thêm đặc trưng nếu có cơ sở nghiệp vụ và không gây Data Leakage.

Khảo sát và trình phương án tổng hợp khoảng cách đối với đơn nhiều người bán, xử lý tọa độ, outlier và mở rộng Feature Set tại TASK liên quan.

## 6. Phương pháp Machine Learning

Triển khai một Baseline và bốn mô hình Machine Learning:

- Majority Class Baseline.
- Logistic Regression.
- Decision Tree.
- Random Forest.
- LightGBM.

Decision Tree được bổ sung nhằm đáp ứng cấu hình phương pháp đề xuất trong yêu cầu đồ án của giảng viên.

Yêu cầu:

- Huấn luyện các mô hình theo cùng giao thức thực nghiệm.
- So sánh kết quả trước và sau Hyperparameter Tuning.
- Xem xét Class Weight để xử lý mất cân bằng dữ liệu.
- Không mặc định trước mô hình nào tốt nhất.
- Không lựa chọn mô hình dựa trên Test.
- Lưu mô hình, preprocessing pipeline, hyperparameter và threshold.
- Phân tích thời gian huấn luyện, thời gian dự báo, độ phức tạp và khả năng giải thích.

## 7. Thiết kế thực nghiệm

Chia dữ liệu theo thời gian tạo đơn hàng:

- Train: 70%.
- Validation: 15%.
- Test: 15%.

Không sử dụng Random Split.

Dùng Time-series Cross-validation trên tập Train phục vụ tuning theo DEC-007.

Phải kiểm tra thời điểm nhãn thực sự có sẵn và đề xuất cơ chế Label Availability Purging nếu cần để tránh sử dụng kết quả giao hàng chưa thể biết tại thời điểm huấn luyện giả định.

Các bước imputation, encoding, scaling, capping và phép biến đổi có học từ dữ liệu phải được fit trên tập huấn luyện tương ứng.

Validation được sử dụng để lựa chọn mô hình và threshold.

Test phải được khóa cho đến khi hoàn tất toàn bộ quyết định lựa chọn mô hình, tham số và threshold.

Các chỉ số đánh giá:

- Average Precision (AP).
- PR-AUC.
- Precision.
- Recall.
- F1-score.
- Accuracy.
- ROC-AUC.
- Confusion Matrix.
- Brier Score nếu phù hợp.
- Training Time.
- Inference Time.
- Model Size.

Phải phân biệt Average Precision và PR-AUC tính bằng tích phân hình thang nếu báo cáo cả hai.

AP là chỉ số chính theo DEC-008. Theo DEC-057, xếp hạng A/B riêng trên Effective Validation. Ứng viên chính thuộc Set B phải vượt AP của cả Baseline và đối chứng tốt nhất Set A. Nếu thiếu ứng viên đạt, báo sinh viên quyết định. DEC-059 duyệt một phiên Final Test chung cho tám cấu hình ML và Baseline sau khóa TASK 10 và phê duyệt mở vào TASK 11. DEC-061 giữ fit trên Effective Train và ngưỡng từ Effective Validation, không refit hoặc calibration sau chọn. [Experimental Protocol](experimental_protocol.md)

## 8. Các nhóm thực nghiệm cần thực hiện

- EXP01: Majority Class Baseline.
- EXP02: So sánh bốn mô hình trước tuning.
- EXP03: Hyperparameter Tuning.
- EXP04: Phân tích ảnh hưởng của Class Weight.
- EXP05: Threshold Analysis.
- EXP06: Ablation Study.
- EXP07: Sensitivity Analysis.
- EXP08: What-if Analysis.
- EXP09: Error Analysis.
- EXP10: Final Evaluation.

Danh mục thực nghiệm bao gồm Ablation Study, What-if và Sensitivity Analysis theo DEC-009. Trước mỗi nhóm thực nghiệm, xác định giả thuyết, mục tiêu, biến kiểm soát, phương pháp và tiêu chí đánh giá.

Giảng viên yêu cầu ít nhất một thí nghiệm do nhóm tự thiết kế. Đề xuất thực hiện Ablation Study để đánh giá đóng góp của ba nhóm đặc trưng:

- Nhóm thời gian.
- Nhóm vận chuyển.
- Nhóm hàng hóa.

So sánh Full Model với các kịch bản lần lượt loại bỏ từng nhóm đặc trưng.

Giữ nguyên thuật toán, hyperparameter và giao thức đánh giá để bảo đảm so sánh công bằng.

Phương án này phải được tôi xem xét, xác nhận giả thuyết và duyệt trước khi thực hiện.

Các thực nghiệm có khả năng ảnh hưởng đến lựa chọn mô hình phải hoàn thành trước khi mở Test.

## 9. Phân tích và giải thích kết quả

Phải thực hiện:

- Phân tích khám phá dữ liệu (EDA).
- Thống kê mô tả.
- Phân tích missing values, outliers và phân bố dữ liệu.
- Phân tích tương quan và mất cân bằng lớp.
- Phân tích False Positive và False Negative.
- Phân tích độ nhạy tham số.
- Phân tích sự đánh đổi Precision và Recall.
- Feature Importance.
- Giải thích hệ số Logistic Regression.
- SHAP nếu phù hợp.
- Business Insights.
- Hạn chế và rủi ro của nghiên cứu.
- Đối chiếu với các nghiên cứu liên quan.

Các nhận xét phải có bằng chứng định lượng, không suy diễn tùy tiện.

Phân biệt mối liên hệ thống kê với quan hệ nhân quả.

## 10. Ứng dụng Streamlit

Bắt buộc sử dụng Streamlit thay cho Power BI.

Streamlit đóng vai trò hỗ trợ phân tích, trình bày và ứng dụng kết quả nghiên cứu.

Các chức năng dự kiến:

- Tổng quan dữ liệu.
- Phân tích dữ liệu.
- Trực quan hóa kết quả thực nghiệm.
- So sánh các mô hình.
- Giải thích kết quả.
- Dự báo nguy cơ giao hàng trễ.

DEC-071 chốt giao diện tiếng Việt ba trang với sidebar mặc định mở và có thể thu gọn. Tổng quan dùng kết quả xác thực và kiểm thử đã lưu. Phân tích theo 1–2 đặc trưng lấy tỷ lệ cảnh báo của LR-B-before trên Effective Validation và phân nhóm theo đơn vị gốc. Sáu chuyên mục mô hình dùng kết quả đã lưu. Dự báo một đơn hoặc CSV dùng chung kiểm tra thiếu dữ liệu, giải thích theo từng đơn và tạo mẫu từ Effective Train. CSV tiếng Việt dùng UTF-8 BOM, CSV tiếng Anh tiếp tục được hỗ trợ. [Báo cáo TASK 16](task_reports/task_16/TASK_16_REPORT.md)

Ưu tiên xây dựng logic xử lý, inference pipeline và các thành phần nghiệp vụ độc lập với giao diện để thuận tiện thay đổi sau này.

Không cần xây dựng frontend, backend hoặc database riêng nếu không có yêu cầu bổ sung.

## 11. Quy trình thực hiện dự án

Dự án gồm các TASK 00–20 thuộc 7 giai đoạn. TASK 19 tách riêng phần minh họa Việt Nam theo DEC-072. Xem [TASK ROADMAP](TASK_ROADMAP.md).

## 12. Cấu trúc thư mục dự kiến

```text
olist-delivery-delay-prediction/
├── data/
│   ├── raw_data/
│   ├── interim/
│   ├── processed/
│   └── splits/
├── notebooks/
│   ├── eda/
│   └── experiments/
├── src/
│   ├── data_processing/
│   ├── feature_engineering/
│   ├── preprocessing/
│   ├── training/
│   ├── evaluation/
│   ├── explainability/
│   └── prediction/
├── models/
├── results/
│   ├── eda/
│   ├── metrics/
│   ├── tuning/
│   ├── figures/
│   ├── error_analysis/
│   ├── sensitivity/
│   └── ablation/
├── app/
│   ├── app.py
│   ├── services/
│   └── utils/
├── configs/
├── tests/
├── docs/
│   ├── data_card.md
│   ├── data_dictionary.md
│   ├── experimental_protocol.md
│   ├── ai_use_log.md
│   ├── contribution_log.md
│   ├── decisions/
│   ├── task_reports/
│   └── final_report/
├── deliverables/
├── requirements.txt
├── README.md
└── .gitignore
```

Đây là cấu trúc đề xuất, không bắt buộc tạo trước tất cả thư mục rỗng. TASK 00 chỉ tạo các thư mục có tệp thực tế theo DEC-024.

Không đưa dữ liệu lớn, file môi trường, cache, thông tin bí mật hoặc file không cần thiết lên GitHub.

## 13. Công nghệ dự kiến

- Python 3.12.x bản phát hành ổn định, 64-bit.
- Pandas.
- NumPy.
- Scikit-learn.
- LightGBM.
- Jupyter Notebook.
- Matplotlib.
- Seaborn.
- Plotly.
- SHAP nếu phù hợp.
- Joblib.
- Streamlit.
- Git/GitHub.
- Pytest.
- Python venv.

Ưu tiên công nghệ miễn phí, phù hợp với máy tính cá nhân.

Không tự ý bổ sung công nghệ làm tăng độ phức tạp nếu không mang lại giá trị cho đồ án.

## 14. Sản phẩm cuối cùng

- Báo cáo đồ án DOCX/PDF.
- Mã nguồn Python và Jupyter Notebook.
- Dữ liệu hoặc link nguồn dữ liệu.
- Data Card và Data Dictionary.
- Dữ liệu sau tiền xử lý.
- Kết quả thực nghiệm CSV.
- Biểu đồ PNG.
- Mô hình đã huấn luyện.
- Preprocessing pipeline.
- Ứng dụng Streamlit.
- README.md.
- requirements.txt.
- AI Use Log.
- Contribution Log.
- Slide thuyết trình.
- Video demo bắt buộc theo DEC-029, thực hiện tại TASK 20 theo DEC-072.

## 15. Quy định sử dụng AI

Tuân thủ yêu cầu của giảng viên:

- AI được phép hỗ trợ ý tưởng, giải thích thuật toán, sinh mã, sửa lỗi và tối ưu.
- AI được phép hỗ trợ trực quan hóa, định dạng và tìm hiểu tài liệu.
- Không bịa đặt dữ liệu, kết quả thực nghiệm hoặc tài liệu tham khảo.
- Không sao chép nguyên văn nội dung AI tạo ra vào báo cáo nộp.
- Không để AI thay thế hoàn toàn việc phân tích và lập luận của sinh viên.
- Phải ghi AI Use Log, bao gồm công cụ, ngày sử dụng, mục đích và nội dung hỗ trợ.
- Phải có ít nhất một thí nghiệm do sinh viên tự xác nhận giả thuyết và thiết kế.
- Sinh viên phải hiểu, kiểm chứng và chịu trách nhiệm về kết quả.
- Chuẩn bị trả lời ít nhất hai câu hỏi cá nhân khi bảo vệ.

## 16. Quy định làm việc và quyết định đã duyệt

- PRE-00 đã được sinh viên nghiệm thu `PASS — CLOSED`. Repo độc lập là `ThanhHang2503/olist-delivery-delay-prediction`, Public, nhánh chính `main`.
- Decision Log ghi 73 quyết định LOCKED đến DEC-073 và 14 mục RESOLVED. W15 đã giải quyết thiết kế Ablation và What-if. W16 đã giải quyết thiết kế giao diện Streamlit. W21 đã giải quyết chính sách dùng A/B. Mã tiếp theo là DEC-074. [Decision Log](decisions/DECISION_LOG.md)
- Từ TASK 08, DEC-062 cho phép gộp đóng TASK trước và triển khai TASK kế tiếp trong một chỉ thị sau nghiệm thu và xác minh. DEC-063 tái sử dụng bằng chứng đã có, kiểm thử các phần bị ảnh hưởng và xác minh sai lệch. DEC-064 dùng MASTER_CONTEXT, Decision Log và Experimental Protocol làm căn cứ chung cho từng TASK.
- Thực hiện từng TASK theo thứ tự và phạm vi được giao. Khảo sát repo trước mỗi TASK, trình phương án cho quyết định còn mở, và ghi lại quyết định quan trọng sau khi được duyệt.
- Prediction Cutoff là `order_purchase_timestamp`. TASK 04 đã khóa nhãn chính thức và cohort. Label Availability ở TASK 06 và Feature Availability theo DEC-044 giữ nguyên mức bằng chứng của từng biến. Việc dùng B trong dự báo thực tế cần kiểm chứng các đầu vào tại cutoff.
- TASK 03 đã quan sát toàn kỳ Olist để mô tả và hình thành giả thuyết. Phần dữ liệu sau này thuộc Test đã nằm trong phạm vi mô tả. Trước khi chọn đặc trưng, mô hình hoặc ngưỡng, kiểm chứng lại giả thuyết trên dữ liệu phát triển theo TASK 06. Dành nhãn Test cho đánh giá cuối, tuyệt đối tránh dùng để chọn mô hình hoặc điều chỉnh pipeline. Học tham số tiền xử lý phụ thuộc phân bố từ tập Train tương ứng.
- Bảo toàn dữ liệu gốc. Chỉ sử dụng mã nguồn, mô hình, kết quả và quyết định kỹ thuật của dự án trước nếu được sinh viên phê duyệt riêng.
- Giao diện Streamlit đã nghiệm thu theo DEC-071. Logic nghiệp vụ và suy luận độc lập với giao diện.
- Báo cáo dựa trên bằng chứng thực tế. Tài liệu ưu tiên tiếng Việt, mã nguồn và tên biến dùng tiếng Anh. Ghi AI Use Log và Contribution Log trong suốt dự án.
- Báo cáo lỗi của TASK trước nếu phát hiện. Lưu kết quả đúng thư mục. Giữ một báo cáo tổng hợp cho mỗi TASK. Tuyệt đối không đóng gói ZIP.

## 17. Nghiệm thu và đóng TASK

Mỗi TASK có một báo cáo gồm mục tiêu, phạm vi, phương pháp, quyết định, tệp thay đổi, kết quả, bằng chứng kiểm tra, hạn chế, trạng thái và nội dung cần nghiệm thu. Lưu báo cáo theo mã TASK, ví dụ `docs/task_reports/task_02/TASK_02_REPORT.md`. Chỉ ghi PASS khi đủ bằng chứng.

TASK 00–01 và TASK 17 là `CLOSED`. TASK 02–17 đã đồng bộ tại mốc DEC-032. Selection giữ LOCKED theo DEC-065, Test giữ EVALUATED_LOCKED và quyền hậu kiểm DEC-066 đã đóng. TASK 18 là `PROVISIONALLY_COMPLETED`, TASK 19.1 là `APPROVED`, TASK 19.2–19.7 là `CLOSED_LOCAL`. TASK 20 dành cho slide, video demo và chuẩn bị phản biện. [Báo cáo TASK 17](task_reports/task_17/TASK_17_REPORT.md) · [Báo cáo TASK 18](task_reports/task_18/TASK_18_REPORT.md) · [Báo cáo TASK 19.7](task_reports/task_19/TASK_19_7_REPORT.md) · [Final Selection Manifest](../model_selection_manifest.json)

DEC-072 chốt chế độ minh họa Việt Nam chỉ cho dự báo một đơn tại Trang 3, offline, vẫn giữ toàn bộ chế độ Brazil. Đầu vào dùng 34 điểm trung tâm hành chính, Haversine hoặc khoảng cách nhập tay và phí VND quy đổi ngầm. DEC-073 thay mốc mặc định 2018 bằng tỷ giá chéo tháng 12/2026. Bốn mốc WDI trung bình năm giữ để phân tích EXP12. Cùng tỉnh phải nhập tay. Tỷ giá, năm tham chiếu và BRL không hiển thị. Cảnh báo dùng Min–Max và P01–P99 của Effective Train. Khi chỉ nhập khoảng cách, không suy ra thông tin tuyến. OSRM dùng OSM, MLD và profile car để phân tích 1.122 tuyến có hướng. Khoảng cách đường bộ, thời gian lái và hệ số vòng đường chỉ phục vụ phân tích. GHN/GHTK cung cấp tham chiếu và LPI dùng để so sánh bối cảnh logistics Brazil–Việt Nam, không hiệu chỉnh score. Giữ mô hình, pipeline, bảy biến và ngưỡng. Chưa có nhãn thực tế để đánh giá hiệu suất ở Việt Nam. EXP11–EXP15 lần lượt dành cho mô phỏng tuyến, độ nhạy tỷ giá, What-if, kiểm tra miền và so sánh khoảng cách địa lý–đường bộ. [Báo cáo TASK 19.2](task_reports/task_19/TASK_19_2_REPORT.md)

TASK 19.8 đạt **READY_FOR_REVIEW**. Bản Word hiện tại đã được sao lưu, bổ sung kết quả mô phỏng Việt Nam và xuất PDF 67 trang. Giữ TASK 18 ở PROVISIONALLY_COMPLETED tới khi sinh viên duyệt. [Hồ sơ TASK 19.8](task_reports/task_19/TASK_19_8_REPORT.md)

### TASK 02–17 theo DEC-030–DEC-032

Quy trình là `PASS → APPROVED → CLEANED → VERIFIED → CLOSED_LOCAL`.

1. **Nghiệm thu.** Trình báo cáo và quyết định đề xuất. Cập nhật Decision Log, AI Use Log, Contribution Log và báo cáo sau khi có phê duyệt.
2. **Dọn dẹp.** Quét toàn bộ repo. Kiểm tra mục đích và phụ thuộc trước khi xóa tệp tạm, cache, log debug, tệp trung gian, script/notebook thử nghiệm, biểu đồ, CSV, báo cáo thừa hoặc thư mục rỗng. Giữ và báo cáo khi chưa xác định chắc chắn. Cập nhật `.gitignore` khi cần.
3. **Bảo toàn bằng chứng.** Giữ dữ liệu gốc, dữ liệu xử lý cần thiết, mã đang dùng, pipeline, mô hình, kết quả đối chứng, các tệp phân tích và tái lập, Data Card, Data Dictionary, Decision Log, AI Use Log, Contribution Log và báo cáo nghiệm thu.
4. **Kiểm thử lại.** Kiểm tra đường dẫn, phụ thuộc, tính toàn vẹn và chạy các kiểm thử liên quan. Rà soát nội dung chuẩn bị commit để bảo vệ bí mật, tệp môi trường và dữ liệu lớn.
5. **Đóng local.** Báo cáo tệp đã xóa, tệp cần giữ, dung lượng thu hồi nếu đo được và kết quả kiểm thử. Dùng Git ở chế độ kiểm tra trạng thái và diff. Không commit, push, tạo checkpoint, tag hoặc branch riêng cho từng TASK. Working tree có thể chứa kết quả đã duyệt của các TASK trước. Không reset, restore hoặc xóa những thay đổi tích lũy này. Chờ sinh viên cho phép trước khi chuyển TASK.

### Đồng bộ sau nghiệm thu TASK 17

Kiểm tra toàn bộ kết quả TASK 02–17, chạy lại pipeline và Streamlit, kiểm tra tái lập, cleanup tổng thể và rà bí mật/dung lượng. Sau đó tạo một commit tổng hợp, push `origin/main` một lần, xác minh SHA local và remote, xác nhận working tree sạch rồi ghi nhận TASK 02–17 đã đồng bộ. Báo lỗi nếu chưa đồng bộ thành công.

DEC-030–DEC-032 thay thế quy định commit, push và xác minh trước khi đóng từng TASK tại DEC-018–019 trong phạm vi TASK 02–17. DEC-016–017 vẫn áp dụng sau mỗi lần nghiệm thu. TASK 00–01 đã CLOSED theo quy trình lịch sử. TASK 18–19 có quy trình đồng bộ riêng khi triển khai.
