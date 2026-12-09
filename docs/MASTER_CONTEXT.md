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

Sử dụng Brazilian E-Commerce Public Dataset by Olist.

Các bảng dữ liệu dự kiến:

- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_geolocation_dataset.csv`

Có thể đề xuất sử dụng thêm bảng dữ liệu nếu có lý do phù hợp với mục tiêu nghiên cứu, nhưng phải được tôi duyệt trước.

Đơn vị quan sát là một đơn hàng (`order_id`).

Dữ liệu nhiều mặt hàng và nhiều người bán phải được tổng hợp về cấp đơn hàng. Kiểm tra cardinality khi join để tránh nhân bản dữ liệu.

Không mặc định số lượng mẫu hoặc tỷ lệ giao trễ trước khi thực hiện khảo sát thực tế.

Phải xây dựng Data Card, Data Dictionary và tài liệu mô tả quá trình xử lý dữ liệu.

## 4. Target và thời điểm dự báo

Target: `is_delayed`.

Ý nghĩa lớp và điều kiện gán nhãn dự kiến:

- `is_delayed = 1` nếu ngày giao thực tế muộn hơn ngày dự kiến theo quy tắc so sánh được duyệt tại TASK 04. Hai mốc nguồn là `order_delivered_customer_date` và `order_estimated_delivery_date`.
- `is_delayed = 0` nếu ngày giao thực tế không muộn hơn ngày giao dự kiến.
- Chỉ gán nhãn cho các đơn hàng có đầy đủ mốc thời gian hợp lệ.
- DEC-022 giao TASK 04 khảo sát và định lượng sự khác biệt giữa so sánh theo ngày lịch và theo timestamp trước khi trình quy tắc thực thi.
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

Các đặc trưng dự kiến theo bản đăng ký:

1. `purchase_hour`.
2. `is_weekend_order`.
3. `seller_customer_distance_km`.
4. `freight_value`.
5. Số lượng mặt hàng.
6. `order_weight_g`.
7. `order_volume_cm3`.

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

AP là chỉ số chính theo DEC-008. TASK 06 cụ thể hóa tiêu chí lựa chọn mô hình, ngưỡng và cách báo cáo các chỉ số còn lại.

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

Chưa quyết định:

- Số lượng trang.
- Bố cục giao diện.
- Màu sắc.
- Thành phần hiển thị.
- Bộ lọc.
- Biểu đồ cụ thể.
- Hình thức nhập liệu dự báo.
- Cách tương tác với người dùng.

Không tự ý thiết kế giao diện.

Chỉ triển khai giao diện sau khi tôi cung cấp và duyệt yêu cầu riêng.

Ưu tiên xây dựng logic xử lý, inference pipeline và các thành phần nghiệp vụ độc lập với giao diện để thuận tiện thay đổi sau này.

Không cần xây dựng frontend, backend hoặc database riêng nếu không có yêu cầu bổ sung.

## 11. Quy trình thực hiện dự án

Dự án gồm 20 TASK thuộc 7 giai đoạn. Xem [TASK ROADMAP](TASK_ROADMAP.md) để biết nội dung từng TASK.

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
- Video demo bắt buộc của dự án tại TASK 19 theo DEC-029. Thời lượng, kịch bản chi tiết và phương pháp quay chờ TASK 19.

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
- [Decision Log](decisions/DECISION_LOG.md) ghi đủ DEC-001–DEC-029 do sinh viên xác nhận. Các quyết định đó đã LOCKED. Mã tiếp theo bắt đầu từ DEC-030. W09–W16 vẫn DEFERRED theo TASK phụ trách.
- Thực hiện từng TASK theo thứ tự và phạm vi được giao. Khảo sát repo trước mỗi TASK, trình phương án cho quyết định còn mở, và ghi lại quyết định quan trọng sau khi được duyệt.
- Dự báo tại `order_purchase_timestamp`. Quy tắc gán nhãn theo ngày lịch hoặc timestamp được khảo sát tại TASK 04. Tách riêng việc rà soát thời điểm nhãn có sẵn và thời điểm đặc trưng có sẵn.
- Bảo toàn dữ liệu gốc. Chỉ sử dụng mã nguồn, mô hình, kết quả và quyết định kỹ thuật của dự án trước nếu được sinh viên phê duyệt riêng.
- Triển khai giao diện Streamlit sau khi sinh viên cung cấp và duyệt yêu cầu TASK 16. Duy trì logic nghiệp vụ và suy luận độc lập với giao diện.
- Báo cáo dựa trên bằng chứng thực tế. Tài liệu ưu tiên tiếng Việt, mã nguồn và tên biến dùng tiếng Anh. Ghi AI Use Log và Contribution Log trong suốt dự án.
- Báo cáo lỗi của TASK trước nếu phát hiện. Lưu kết quả đúng thư mục. Giữ một báo cáo tổng hợp cho mỗi TASK. Tuyệt đối không đóng gói ZIP.

## 17. Nghiệm thu và đóng TASK

Mỗi TASK có một báo cáo gồm mục tiêu, phạm vi, phương pháp, quyết định, tệp thay đổi, kết quả, bằng chứng kiểm tra, hạn chế, trạng thái và nội dung cần nghiệm thu. Khi đóng TASK, lưu báo cáo hiện có trong thư mục theo mã TASK, ví dụ `docs/task_reports/task_01/TASK_01_REPORT.md`. Chỉ ghi PASS khi đủ bằng chứng. Quy trình sau đó là `PASS → APPROVED → CLEANED → PUSHED → CLOSED`.

1. **Nghiệm thu.** Dừng sau khi trình báo cáo để sinh viên duyệt. Phê duyệt TASK đồng thời cấp quyền cleanup, commit và push cho TASK đó.
2. **Dọn dẹp.** Quét toàn bộ repo. Kiểm tra mục đích và phụ thuộc trước khi xóa tệp tạm, cache, log debug, tệp trung gian, script/notebook thử nghiệm, biểu đồ, CSV, báo cáo thừa hoặc thư mục rỗng. Giữ và báo cáo khi chưa xác định chắc chắn. Cập nhật `.gitignore` khi cần.
3. **Bảo toàn bằng chứng.** Giữ dữ liệu gốc, dữ liệu xử lý cần thiết, mã đang dùng, pipeline, mô hình, kết quả đối chứng, các tệp phân tích và tái lập, Data Card, Data Dictionary, Decision Log, AI Use Log, Contribution Log và báo cáo nghiệm thu.
4. **Kiểm thử lại.** Kiểm tra đường dẫn, phụ thuộc, tính toàn vẹn và chạy các kiểm thử liên quan. Rà soát nội dung chuẩn bị commit để bảo vệ bí mật, tệp môi trường và dữ liệu lớn.
5. **Commit và push.** Kiểm tra trạng thái Git và diff. Commit với mã TASK, push lên repo được chỉ định và so sánh SHA local với remote. Không force push hoặc reset phá hủy lịch sử.
6. **Đóng TASK.** Báo cáo tệp đã xóa và tệp quan trọng giữ lại, dung lượng thu hồi nếu đo được, kết quả kiểm thử, commit message, SHA, branch, trạng thái push và working tree. Push lỗi thì báo nguyên nhân và giữ TASK ở trạng thái chưa đóng. Chờ chỉ thị trước khi triển khai TASK kế tiếp.
