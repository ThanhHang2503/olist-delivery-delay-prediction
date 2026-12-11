# Báo cáo TASK 16 — Streamlit UI Design

**TASK 15 — CLOSED_LOCAL. TASK 16 — CLOSED_LOCAL. SELECTION — LOCKED. TEST — EVALUATED_LOCKED. QUYỀN DEC-066 — CLOSED. W16 — RESOLVED.**

Sinh viên đã nghiệm thu TASK 15. Khi đóng local, đã đối chiếu 14 tham chiếu bàn giao và SHA-256 của LR-B-before, preprocessing và threshold. Tái sử dụng bằng chứng 13/13 kiểm thử APP-01–APP-09. Cleanup xóa 0 tệp. Giao diện TASK 16 dùng điểm vào `streamlit_ui.py`, tái sử dụng các module xử lý và giữ nguyên điểm vào kiểm chứng của TASK 15. [Hồ sơ đóng TASK 15](../task_15/approval.json) · [Manifest TASK 16](../../../results/streamlit_ui/manifest.json)

## 1. Ba trang

| Trang | Chức năng |
| --- | --- |
| **Tổng quan** | Phần mở đầu nêu bài toán, mục tiêu nghiên cứu và nguồn dữ liệu Brazilian E-Commerce Public Dataset by Olist. Bốn KPI gồm 96.470 đơn hàng nghiên cứu, 4 thuật toán thực nghiệm, 7 đặc trưng đầu vào và mô hình chính Logistic Regression. Khu vực so sánh chứa AP và các chỉ số xác thực, kiểm thử khác. Tập A dùng giờ đặt và cờ cuối tuần. Tập B bổ sung khoảng cách, phí vận chuyển, số dòng mặt hàng, trọng lượng và thể tích. Bảng mở rộng có ngưỡng và thời gian xử lý đã lưu. Phần kết luận giữ lý do chọn LR-B-before và mức giảm AP 48,57% trên kiểm thử. |
| **Phân tích và nhận xét** | Bảy ô chọn hiển thị trong hai hàng, giới hạn một hoặc hai đặc trưng. Biểu đồ cột đơn và cột nhóm hiển thị tỷ lệ đơn được LR-B-before dự báo giao trễ. Di chuột xem số đơn, số cảnh báo và tỷ lệ. Bấm cột để xem nhận xét theo nhóm hoặc bấm **Bỏ chọn** để trở về tổng thể. Chế độ chuyên sâu giữ sáu nội dung. |
| **Dự báo** | Ngày và giờ tạo hai biến thời gian theo Feature Contract. Random chọn nguyên một bộ đặc trưng hợp lệ trong Effective Train, điền các trường và xóa kết quả trước đó. Dự báo đơn hiện hai khu vực gồm điểm rủi ro và giải thích. Chế độ nhiều đơn có CSV mẫu, tải lên, bảng kết quả, giải thích theo dòng và xuất CSV. |

Giao diện dùng nền sáng, xanh đậm cho điều hướng và màu đất để nhấn các nhóm cần chú ý. Sidebar Olist Analytics mặc định mở, có ba mục với biểu tượng riêng và đánh dấu trang đang xem. Nút mũi tên thu gọn sidebar để tăng chiều rộng vùng biểu đồ. Tổng quan có phần giới thiệu nền xanh và bốn thẻ KPI. Phân tích đặt bộ chọn chế độ và đặc trưng trong một thẻ, tách biểu đồ khỏi kết luận. Trang Dự báo theo cùng hệ bố cục với biểu mẫu, vùng thả CSV, thẻ kết quả và biểu đồ giải thích. Tiêu đề, bộ lọc, biểu đồ, chú giải, tooltip, bảng, lỗi và nhận xét dùng tiếng Việt. [Tổng quan với sidebar](../../../results/streamlit_ui/screenshots/01_tong_quan.png) · [Khi thu gọn](../../../results/streamlit_ui/screenshots/01b_tong_quan_thu_gon.png) · [Stylesheet dùng chung](../../../assets/olist_dashboard.html)

Trang Dự báo đặt bộ chọn chế độ thành một hàng ngay dưới tiêu đề. Mục **Phạm vi sử dụng** đã được gỡ khỏi cả hai chế độ. Dự báo một đơn đặt kết luận **Không giao trễ** màu xanh lá hoặc **Có nguy cơ giao trễ** màu đỏ trước điểm rủi ro. Bảng nhiều đơn có cột **Kết quả dự báo** với cùng quy ước màu, và CSV có cùng kết luận bằng tiếng Việt. Cả ba dùng trực tiếp cờ phân loại từ pipeline ở ngưỡng đã khóa. Hai score hiển thị giống nhau sau làm tròn vẫn có thể nhận hai kết luận khác nhau ở sát ngưỡng.

Ngay dưới biểu đồ đóng góp, cả hai chế độ nêu các yếu tố tăng điểm màu đỏ cam và giảm điểm màu xanh, đánh dấu yếu tố nổi bật nhất mỗi chiều, giải thích hướng thay đổi so với điểm nền và kết luận theo điểm so với ngưỡng. Mỗi chiều hiển thị tối đa hai yếu tố, với độ lớn tối thiểu bằng giá trị lớn hơn giữa 0,005 và 4% đóng góp lớn nhất. Đơn không bị cảnh báo được đề xuất theo dõi theo lịch. Với đơn bị cảnh báo, bước kiểm tra dựa trên đặc trưng quan sát được làm tăng điểm nổi bật và giá trị của đơn. Giá trị điền bằng trung vị được ghi riêng theo đơn vị gốc và cần được xác minh khi có ảnh hưởng đáng kể. Trong chế độ CSV, chọn trực tiếp một dòng trong bảng hoặc nhập số dòng để xem giải thích. [Logic nhận xét dự báo](../../../src/streamlit_core/ui_explanation.py)

Lớp trao đổi CSV tự nhận diện tiêu đề tiếng Việt hoặc tiếng Anh, dấu phân cột phẩy, chấm phẩy, tab hoặc gạch đứng, dấu thập phân phẩy hoặc chấm và UTF-8 có hoặc không BOM. Ứng dụng bỏ khoảng trắng thừa trong tiêu đề và bỏ cột phụ chỉ khi cột đó hoàn toàn trống. Thiếu hoặc trùng cột bắt buộc và ô sai kiểu được báo theo trường hoặc theo dòng. Nếu dấu phẩy vừa phân cột vừa là dấu thập phân, trường số dùng dấu phẩy thập phân cần đặt trong dấu ngoặc kép theo quy tắc CSV.

Mỗi đơn phải có ngày và giờ đặt hàng, kể cả từng dòng CSV. Từ ngày, ứng dụng suy ra cờ cuối tuần rồi đưa đúng bảy đặc trưng vào pipeline. Cho phép thiếu tối đa hai trong năm đặc trưng còn lại. Các ô được phép thiếu đi qua Median Imputation đã fit trên Effective Train. Kết quả hiển thị trường thiếu và số đặc trưng đã cung cấp, theo từng dòng nếu có nhiều đơn. Nếu thiếu từ ba đặc trưng trở lên hoặc có dữ liệu sai, ứng dụng yêu cầu sửa trước khi dự báo. Kết quả và giải thích cũ được xóa khi sửa đầu vào hoặc thay tệp.

Hai nút tải mẫu cung cấp cùng **20 đơn** từ Effective Train và dùng ngày, giờ đặt thực tế tương ứng. Ngày và giờ trong mẫu mới tái tạo đúng bảy đặc trưng của mẫu trước. Tệp cũ chỉ có cờ cuối tuần cần thêm cột ngày đặt hàng. Mẫu tiếng Việt và CSV kết quả dùng **UTF-8 BOM**, dấu chấm phẩy phân cột và dấu phẩy thập phân. Mẫu tiếng Anh dùng dấu phẩy phân cột và dấu chấm thập phân. Ngày dùng `DD/MM/YYYY`, giờ dùng `HH:MM` theo hệ 24 giờ. [CSV mẫu tiếng Việt](../../../examples/du_bao_mau_vi.csv) · [CSV mẫu tiếng Anh](../../../examples/prediction_sample_en.csv)

## 2. Nguồn dữ liệu

- Tổng quan và sáu nội dung mô hình dùng các bảng tổng hợp đã lưu và đối chiếu SHA-256 với manifest gốc. Các biểu đồ so sánh dùng ngưỡng chính thức. Mục Sensitivity trình bày ngưỡng kịch bản trên Effective Validation và giữ nguyên ngưỡng chính thức.
- Dự báo theo nhóm tái sử dụng kết quả EXP-02 của **LR-B-before** trên **12.541 đơn Effective Validation**. Đối chiếu SHA-256, membership, nhãn và cờ tại ngưỡng `0.07923154557075505`. Tổng cộng **537 đơn trễ thực tế**, **1.722 đơn được cảnh báo** và **176 cảnh báo đúng**, khớp bảng ngưỡng chính thức đã lưu. Chỉ công bố bảng tổng hợp, không đưa dự báo cấp đơn lên giao diện. [Manifest dữ liệu](../../../results/streamlit_ui/data_manifest.json)
- **28 tổ hợp** gồm 7 đặc trưng đơn và 21 cặp tạo **687 nhóm quan sát được**. Các nhóm dùng đặc trưng đã điền giá trị thiếu bằng bộ tiền xử lý đã fit trên Effective Train. Đặc trưng giữ đơn vị gốc như km, BRL, g và cm³. Ví dụ, 125 đơn thiếu khoảng cách được phân vào khoảng chứa giá trị điền. [Bảng nhóm Validation](../../../results/streamlit_ui/validation_model_groups.csv)
- Random lấy một dòng từ **63.632 bộ đặc trưng đầy đủ** thuộc Effective Train. Pool chỉ chứa bảy đặc trưng và lưu local. Ngày demo chọn thứ Hai hoặc thứ Bảy trong cùng tuần với ngày chạy để khớp cờ cuối tuần. Giờ giữ đúng giá trị đã quan sát. Chức năng chọn mẫu không đọc nhãn. [Manifest dữ liệu](../../../results/streamlit_ui/data_manifest.json)

### Kết luận động trên Trang 2

Trang 2 dùng các mốc tròn sau để phân lại từng đơn Effective Validation và tính lại tỷ lệ. Mốc thể tích làm tròn các tứ phân vị 3.024, 7.744 và 20.020 cm³ đến hàng trăm gần nhất. Giờ đặt, cờ cuối tuần và số dòng mặt hàng giữ nguyên mốc. Đơn đúng mốc thuộc nhóm có mốc đó làm cận trên.

| Đặc trưng | Mốc phân nhóm | Số đơn trong bốn khoảng, từ thấp đến cao |
| --- | --- | --- |
| Khoảng cách | 200 · 450 · 800 km | 3.757 · 3.391 · 2.798 · 2.595 |
| Phí vận chuyển | 14 · 17 · 24 BRL | 4.111 · 1.684 · 3.803 · 2.943 |
| Trọng lượng | 300 · 800 · 2.100 g | 3.172 · 3.474 · 2.749 · 3.146 |
| Thể tích | 3.000 · 7.700 · 20.000 cm³ | 3.498 · 3.204 · 2.925 · 2.914 |

Đối chiếu cả 28 tổ hợp cho cùng **12.541 đơn**, **1.722 cảnh báo** và **537 đơn trễ thực tế**. Mốc tròn chỉ áp dụng cho dữ liệu trình bày trên Trang 2. [Manifest dữ liệu](../../../results/streamlit_ui/data_manifest.json)

Trang 2 dùng một biểu đồ chính và một vùng kết luận gồm **Phát hiện**, **Diễn giải** và **Đề xuất giải pháp**. Cột và đường đứt đều dùng tỷ lệ dự báo giao trễ, tính bằng số đơn được cảnh báo chia tổng số đơn. Đường đứt toàn tập là **13,73%**. Khi chưa chọn cột, các thanh ngang đối chiếu những nhóm từ 30 đơn có tỷ lệ cảnh báo trên trung bình với những nhóm bằng hoặc dưới trung bình. Nhóm tô viền có số cảnh báo vượt mức tham chiếu nhiều nhất trong các nhóm đủ mẫu. [Biểu đồ cột nhóm](../../../results/streamlit_ui/screenshots/04b_phan_tich_ket_hop.png)

Khi chọn cột, phần kết luận hiển thị một thanh tỷ lệ dự báo cho mỗi mốc so sánh. Một đặc trưng có ba mốc gồm nhóm được chọn, các nhóm còn lại và toàn tập. Hai đặc trưng có bốn mốc gồm nhóm được chọn, hai lát cắt lần lượt giữ nguyên một đặc trưng và toàn tập. Hai lát cắt đều loại nhóm đã chọn. Lát cắt trống hiển thị **Không có đơn** và nhóm dưới 30 đơn có cảnh báo. Kết luận diễn giải chênh lệch tỷ lệ cảnh báo tại ngưỡng chính thức và đề xuất bước rà soát vận hành theo nhóm. [Bốn mức đối chiếu khi chọn nhóm](../../../results/streamlit_ui/screenshots/04c_phan_tich_ket_hop_da_chon.png)

### Phân tích mô hình chính

Mỗi nội dung dùng một biểu đồ và một vùng kết luận với **Phát hiện**, **Diễn giải** và **Đề xuất giải pháp**. Chọn ô, cột hoặc điểm để xem nhận xét tương ứng. Các phép tính trình bày lấy từ bảng tổng hợp đã xác minh.

| Nội dung | Biểu đồ và nguồn |
| --- | --- |
| Kết quả phân loại | Ma trận nhầm lẫn ở ngưỡng chính thức trên tập kiểm thử. Hàng là thực tế, cột là dự báo. TN 11.665, FP 2.186, FN 524 và TP 96, tổng cộng 14.471 đơn. |
| Hiệu suất theo thời gian | Hai đường AP và tỷ lệ phát hiện đơn trễ theo tháng trên tập kiểm thử. Tháng đầu và tháng cuối chỉ gồm các ngày thuộc tập kiểm thử. |
| Tầm quan trọng của đặc trưng | Thanh ngang Permutation Importance hiển thị mức giảm AP trung bình và đoạn ±1 độ lệch chuẩn trên tập xác thực đủ điều kiện. |
| Loại bỏ nhóm đặc trưng | Chênh lệch AP so với tập B đầy đủ theo Ablation Study trên tập xác thực đủ điều kiện. |
| Thay đổi đầu vào | Trung vị và phân vị 10–90 của mức thay đổi điểm trong What-if Analysis, với các đơn tham chiếu thuộc tập xác thực đủ điều kiện và giá trị đối chiếu lấy từ tập huấn luyện. |
| Độ nhạy theo ngưỡng phân loại | Hai đường F1 và tỷ lệ phát hiện theo các ngưỡng đã thử trên tập xác thực đủ điều kiện. Trục ngang xếp đều các kịch bản theo thứ tự ngưỡng. Ngưỡng chính thức có nhãn riêng. |

[Ma trận nhầm lẫn](../../../results/streamlit_ui/screenshots/05_phan_tich_mo_hinh.png) · [Hiệu suất theo tháng](../../../results/streamlit_ui/screenshots/05b_hieu_suat_theo_thang.png) · [Tầm quan trọng](../../../results/streamlit_ui/screenshots/05c_tam_quan_trong.png) · [Ablation](../../../results/streamlit_ui/screenshots/05d_ablation.png) · [What-if](../../../results/streamlit_ui/screenshots/05e_what_if.png) · [Độ nhạy theo ngưỡng](../../../results/streamlit_ui/screenshots/05f_do_nhay_nguong.png)

## 3. Kiểm thử

**34/34 kiểm thử Python đạt**, gồm 21 kiểm thử giao diện và 13 kiểm thử Streamlit Core. Kiểm thử giải thích xác minh các nhánh của bảy đặc trưng, đơn một hoặc nhiều dòng mặt hàng, giá trị trung vị, trường hợp thiếu yếu tố làm tăng nổi bật và kết luận ở phía trên, phía dưới và đúng ngưỡng. Kiểm thử đầu vào CSV xác minh ngày và giờ bắt buộc, giới hạn hai ô thiếu theo từng dòng và điểm số trùng khớp với pipeline điền trung vị đã khóa. [Kiểm thử Python](../../../tests/test_streamlit_ui.py) · [Kiểm thử Edge](../../../tests/smoke_streamlit_ui_browser.py)

Đã kiểm tra biểu tượng điều hướng và trạng thái mục hiện tại trên cả ba trang. Trên Edge desktop 1440 × 1000, biểu đồ mở rộng khi thu gọn sidebar và trở về chiều rộng ban đầu khi mở lại. Trên trang dự báo, Edge xác minh kết luận màu xanh và đỏ cho hai lần dự báo một đơn và đối chiếu kết luận tiếng Việt trong hai tệp CSV xuất. [Không giao trễ](../../../results/streamlit_ui/screenshots/07_du_bao_mot_don.png) · [Có nguy cơ giao trễ](../../../results/streamlit_ui/screenshots/07c_du_bao_co_nguy_co.png) · [Dự báo nhiều đơn](../../../results/streamlit_ui/screenshots/08_du_bao_csv.png)

Trong lượt thiết kế cuối, đối chiếu cả hai mẫu CSV trên giao diện Edge cho cùng 20 dòng dự báo, cùng cờ phân loại và chênh lệch điểm quan sát bằng 0. Kiểm tra SHA-256 xác nhận mô hình, bộ tiền xử lý, ngưỡng và các hiện vật nghiên cứu đã khóa khớp manifest. [Kết quả kiểm thử](../../../results/streamlit_ui/verification.json)

Trên Edge **1440 × 1000**, kiểm tra Trang 2 gồm một dãy cột dự báo, đường tham chiếu theo tỷ lệ dự báo, nhãn đơn vị gốc, thao tác chọn và bỏ chọn và tải CSV. Phần mô hình được kiểm tra cả bốn ô ma trận và tương tác theo đối tượng của năm biểu đồ còn lại. [Kết quả kiểm thử](../../../results/streamlit_ui/verification.json)

## 4. Chạy giao diện local

Từ thư mục gốc dự án, dùng Python 3.12.10 x64 và môi trường Streamlit đã khóa ở TASK 15. Cần các artifact mô hình đã khóa, các bảng kết quả đã lưu và pool development local. Nếu pool chưa có, chạy lệnh tạo dữ liệu giao diện từ nguồn development đã được xác minh.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-streamlit.txt
.venv\Scripts\python.exe -B -m src.experimental_design.build_streamlit_ui_data
.venv\Scripts\python.exe -m streamlit run streamlit_ui.py --server.address=127.0.0.1 --server.headless=true
```

Mở `http://127.0.0.1:8501`. TASK 16 đã được nghiệm thu và đóng local. [CSV mẫu tiếng Việt](../../../examples/du_bao_mau_vi.csv) · [CSV mẫu tiếng Anh](../../../examples/prediction_sample_en.csv)

## 5. Nghiệm thu và đóng local

Ngày 11/12/2026, sinh viên duyệt giao diện cuối cùng của cả ba trang. DEC-071 chốt sidebar màu xanh rừng, mặc định mở và có thể thu gọn, phần Tổng quan với 96.470 đơn, 4 thuật toán và 7 đặc trưng, phân tích tương tác theo tỷ lệ cảnh báo của LR-B-before trên Effective Validation, sáu nội dung chuyên sâu từ kết quả đã lưu và hai luồng dự báo. Quy tắc nhập ngày, giờ và giới hạn hai đặc trưng thiếu áp dụng theo từng đơn. Giao diện gắn cờ giá trị được điền bằng trung vị, giải thích theo dòng CSV và đề xuất theo dữ liệu thực có.

Đã tái sử dụng bằng chứng **34/34 kiểm thử TASK 16** và đối chiếu toàn bộ **40** tham chiếu. Lượt Edge tổng hợp đã cập nhật 7 ảnh kiểm thử. Đã dọn 10 tệp bytecode có thể tạo lại. Hồ sơ nghiệm thu bảo toàn kết quả nghiên cứu và khóa Test. **TASK 16 — CLOSED_LOCAL.** [Hồ sơ nghiệm thu](approval.json) · [Kiểm kê dọn dẹp](../task_17/cleanup.json)
