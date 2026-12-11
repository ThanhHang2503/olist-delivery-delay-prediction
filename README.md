# Olist Delivery Delay Prediction

- **Đề tài** Dự báo nguy cơ giao hàng trễ trong thương mại điện tử
- **Sinh viên** Bùi Thị Thanh Hằng · MSSV ghi trong bản đăng ký lưu cục bộ
- **Môn học** Phân tích dữ liệu

Giao hàng trễ ảnh hưởng đến trải nghiệm khách hàng và làm tăng áp lực điều phối logistics. Đồ án phân tích tỷ lệ giao trễ theo thời gian, khu vực và đặc điểm đơn hàng, đồng thời so sánh các mô hình để nhận diện sớm nguy cơ giao trễ.

## Chạy Olist Analytics

Olist Analytics có ba trang Tổng quan, Phân tích và Dự báo. Giao diện đã được nghiệm thu ở TASK 16 và bộ kiểm thử toàn hệ thống đã được duyệt ở TASK 17. [Báo cáo đóng TASK 17](docs/task_reports/task_17/TASK_17_REPORT.md)

Từ thư mục gốc trên Windows, dùng Python **3.12.10 x64** theo hướng dẫn thiết lập bên dưới. Khi đã có `.venv`, cài bộ phụ thuộc đã khóa và khởi động ứng dụng.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-streamlit.txt
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m streamlit run streamlit_ui.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true
```

Mở [Olist Analytics trên máy local](http://127.0.0.1:8501). Ứng dụng đọc kết quả tổng hợp trong `results/` và cần những tệp local đã duyệt sau:

- `models/before_tuning/LR-B/model.joblib` và `preprocessing.joblib` trong cùng thư mục để dự báo. Ứng dụng đối chiếu hai tệp này và `threshold.json` với [Final Selection Manifest](model_selection_manifest.json).
- `results/streamlit_ui/private/effective_train_features.csv` cho chức năng tạo dữ liệu ngẫu nhiên. Nếu đã có dữ liệu và dự báo development đúng manifest, có thể tạo lại bảng giao diện và tập mẫu bằng `.venv\Scripts\python.exe -B -m src.experimental_design.build_streamlit_ui_data`.

Các tệp local này bị Git bỏ qua. Bản clone công khai cần được cấp bản sao local đã đối chiếu từ workspace nghiên cứu để chạy đầy đủ. Hướng dẫn này dùng pipeline đã khóa, kết quả đã lưu và dữ liệu development cho chức năng tạo mẫu.

### Kiểm thử và đối chiếu

```powershell
.venv\Scripts\python.exe -X utf8 -B -m unittest discover -s tests -p "test_*.py"
.venv\Scripts\python.exe -X utf8 -B tests/smoke_streamlit_ui_browser.py --app-url http://127.0.0.1:8501
.venv\Scripts\python.exe -X utf8 -B tests/verify_system.py
```

Giữ ứng dụng chạy khi kiểm thử trên Edge. Kiểm thử trình duyệt ghi ảnh vào `results/streamlit_ui/screenshots/`. Chạy bước này trong bản sao của workspace nếu cần giữ nguyên bộ ảnh đã chốt. Audit toàn hệ thống cần bộ dữ liệu, split, artifact và dự báo development local đã duyệt. Kiểm tra trên bản clone thiếu các tệp đó sẽ dừng tại kiểm tra tính toàn vẹn.

| Thư mục | Nội dung |
| --- | --- |
| `src/`, `tests/` | Xử lý dữ liệu, nghiên cứu, logic ứng dụng và kiểm thử |
| `streamlit_ui.py`, `.streamlit/`, `assets/`, `examples/` | Điểm chạy ứng dụng, cấu hình giao diện, tài nguyên và CSV mẫu |
| `data/`, `configs/`, `models/` | Dữ liệu, cấu hình giao thức và artifact mô hình |
| `results/`, `docs/` | Kết quả thực nghiệm, manifest, quy trình và báo cáo nghiệm thu |

## Dữ liệu và phạm vi

- Dữ liệu nghiên cứu là **Brazilian E-Commerce Public Dataset by Olist**, Kaggle Version 2. Phạm vi gồm sáu bảng đơn hàng, mặt hàng, sản phẩm, người bán, khách hàng và vị trí địa lý. Ba bảng còn lại chỉ được kiểm kê. [Nguồn Olist trên Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [Data Card](docs/data_card.md) · [Data Manifest](results/data_profile/dataset_manifest.csv)
- Đơn vị quan sát là một đơn hàng (`order_id`). Bài toán phân loại nhị phân dùng nhãn `is_delayed` dựa trên ngày giao thực tế và ngày dự kiến hợp lệ. Đồ án tập trung vào giao trễ.
- Mốc dự báo là **`order_purchase_timestamp`**, ngay khi tạo đơn. DEC-035 chốt nhãn giao trễ theo ngày lịch và giữ timestamp để đối chiếu. Đặc trưng mô hình phải có sẵn tại mốc dự báo.

## Phương pháp và công nghệ

Dùng Majority Class Baseline, Logistic Regression, Decision Tree, Random Forest và LightGBM. Dữ liệu chia theo thời gian 70/15/15, tuning dùng Time-series Cross-validation trên Train, chỉ số chính là Average Precision. Các thực nghiệm đã duyệt gồm Ablation Study, What-if và Sensitivity Analysis.

Môi trường đã kiểm chứng dùng Python 3.12.10 x64, pandas, NumPy, scikit-learn, LightGBM, Matplotlib, Plotly, Joblib và Streamlit. Giải thích từng dự báo dùng hệ số Logistic Regression và đóng góp trên log-odds. Bộ kiểm thử chạy bằng `unittest`.

## Thiết lập môi trường trên Windows

TASK 00 dùng **Python 3.12.10 x64** từ [gói Python chính thức trên NuGet](https://www.nuget.org/packages/python/3.12.10), đặt trong `.python-runtime/` của workspace. Có thể dùng bản Python 3.12.x x64 ổn định đã cài sẵn trên máy khác. [Hướng dẫn Python trên Windows](https://docs.python.org/3.12/using/windows.html#the-nuget-org-packages)

Để lấy bộ chạy cục bộ trên bản clone mới, dùng [NuGet CLI](https://learn.microsoft.com/nuget/install-nuget-client-tools) và chạy từ thư mục gốc:

```powershell
nuget.exe install python -Version 3.12.10 -OutputDirectory .python-runtime -Source https://api.nuget.org/v3/index.json -NonInteractive
```

Nếu workspace đã có bộ chạy cục bộ nhưng chưa có `.venv`, từ thư mục gốc chạy:

```powershell
& .\.python-runtime\python.3.12.10\tools\python.exe -m venv .venv
```

Nếu dùng Python ổn định đã cài sẵn, thay đường dẫn trên bằng đường dẫn tuyệt đối đến `python.exe` đã xác minh. Sau đó kích hoạt và kiểm tra:

```powershell
. .\.venv\Scripts\Activate.ps1
python --version
python -m pip --version
python -m pip check
```

Nếu PowerShell chặn script kích hoạt, dùng trực tiếp `.\.venv\Scripts\python.exe` với cùng các tham số. VS Code có cấu hình interpreter tương đối trong `.vscode/settings.json`. Môi trường ở TASK 00 dùng pip để kiểm tra khởi tạo. Các thư viện nghiên cứu được cài ở TASK cần sử dụng.

## Tiến độ

| Giai đoạn | TASK |
| --- | --- |
| Khởi tạo và xác định bài toán | 00–01 |
| Thu thập và phân tích dữ liệu | 02–05 |
| Thiết kế và xây dựng mô hình | 06–10 |
| Đánh giá, phân tích và giải thích | 11–14 |
| Phát triển Streamlit | 15–16 |
| Kiểm thử và tái lập | 17 |
| Hoàn thiện và bảo vệ đồ án | 18–19 |

PRE-00, TASK 00 và TASK 01 đã đóng. Xem [đặc tả nghiên cứu](docs/research_design.md), [danh mục rủi ro](docs/risk_register.md), [ma trận yêu cầu](docs/requirements_traceability.md) và [báo cáo TASK 01](docs/task_reports/task_01/TASK_01_REPORT.md). Video demo là sản phẩm bắt buộc của dự án và được thực hiện tại TASK 19.

TASK 02 đã đóng local (`CLOSED_LOCAL`). Bảy đặc trưng ứng viên được giữ để xác minh tại TASK 05. [Data Card](docs/data_card.md) · [Data Dictionary](docs/data_dictionary.md) · [Hướng dẫn tái lập kiểm kê](data/raw_data/README.md) · [Báo cáo TASK 02](docs/task_reports/task_02/TASK_02_REPORT.md)

TASK 02–17 áp dụng `PASS → APPROVED → CLEANED → VERIFIED → CLOSED_LOCAL` theo DEC-030–DEC-032. Dùng Git để kiểm tra trạng thái và diff, bảo vệ thay đổi chưa commit của các TASK trước. Chỉ sau khi sinh viên nghiệm thu TASK 17 mới kiểm thử và dọn dẹp tổng thể, commit tổng hợp, push `origin/main` một lần, đối chiếu SHA và xác nhận working tree sạch. TASK 18–19 có quy trình đồng bộ riêng.

Từ TASK 08, DEC-062–DEC-064 cho phép gộp đóng TASK trước và triển khai TASK tiếp theo trong một chỉ thị khi TASK trước đã được nghiệm thu và đủ điều kiện đóng. Tận dụng bằng chứng hiện có, kiểm thử các thay đổi và tích hợp liên quan, xác minh thêm khi có sai lệch. Dùng MASTER_CONTEXT, Decision Log và Experimental Protocol làm căn cứ chung của từng TASK.

[Lộ trình 20 TASK](docs/TASK_ROADMAP.md) · [MASTER CONTEXT](docs/MASTER_CONTEXT.md) · [Decision Log](docs/decisions/DECISION_LOG.md) · [Tài liệu căn cứ](docs/references/README.md)

## Kết quả EDA của TASK 03

TASK 03 đã được nghiệm thu và đóng `CLOSED_LOCAL`. DEC-034 khóa ngày lịch làm tham chiếu cho EDA mô tả và giữ timestamp để đối chiếu trên cùng tập đơn. Bảy đặc trưng ứng viên được giữ đến TASK 05. TASK 04 đã khóa quy tắc nhãn chính thức theo DEC-035.

EDA đã quan sát toàn kỳ Olist để mô tả và hình thành giả thuyết. Kiểm chứng các giả thuyết ảnh hưởng đến mô hình trên dữ liệu phát triển theo TASK 06, học tham số tiền xử lý từ Train tương ứng và dành nhãn Test cho đánh giá cuối.

- [Báo cáo TASK 03](docs/task_reports/task_03/TASK_03_REPORT.md)
- [Giao thức và phát hiện EDA](docs/eda_findings.md)
- [Đề xuất tiền xử lý](docs/preprocessing_proposals.md)

Chạy từ thư mục gốc sau khi chuẩn bị `.venv` theo hướng dẫn trên.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -X utf8 -m src.eda.run_eda
```

## Dữ liệu sạch đã nghiệm thu của TASK 04

TASK 04 đã đóng `CLOSED_LOCAL`. `data/processed/clean_orders.csv` có 96.470 đơn và 18 cột, gồm 6.534 đơn giao trễ (6,77%) theo ngày lịch. Tệp cấp đơn và hai bảng item, ZIP lưu cục bộ. Chạy kiểm chứng ở thư mục riêng để giữ manifest có trạng thái `APPROVED`.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -X utf8 -m src.data_processing.run_data_preparation --output-root .\.task04-check-repro
```

[Giao thức TASK 04](docs/data_cleaning_protocol.md) · [Manifest dữ liệu sạch](results/data_preparation/tables/clean_dataset_manifest.csv) · [Báo cáo TASK 04](docs/task_reports/task_04/TASK_04_REPORT.md)

## Feature Dataset đã nghiệm thu của TASK 05

TASK 05 đã đóng `CLOSED_LOCAL`. Tệp `data/processed/feature_dataset.csv` được duyệt với 96.470 đơn, bảy đặc trưng và bốn trường ngoài X. Set A — Confirmed gồm giờ đặt và cuối tuần, làm đối chứng. Set B — Extended dùng bảy đặc trưng làm phạm vi nghiên cứu chính có điều kiện. TASK 06 sẽ trình giao thức so sánh. Khi chưa xác minh đủ đầu vào tại cutoff, diễn giải B trên snapshot. Tệp cấp đơn bị Git bỏ qua. [Đặc tả](docs/feature_specification.md) · [Tính khả dụng tại cutoff](docs/feature_availability.md) · [Báo cáo TASK 05](docs/task_reports/task_05/TASK_05_REPORT.md)

## Giao thức thực nghiệm đã nghiệm thu TASK 06

Split 70/15/15 theo thời gian với 67.529 Train, 14.470 Validation và 14.471 Test. Sau Label Availability Purging còn 64.429 Train và 12.541 Validation, dùng chung cho A/B. Bốn expanding fold đã khóa chỉ dựa trên Effective Train. DEC-057 yêu cầu mô hình chính thuộc Set B và vượt AP của cả Baseline lẫn đối chứng tốt nhất Set A trên Effective Validation. DEC-059 khóa một phiên Final Test chung cho tám cấu hình ML và Baseline, với điều kiện mở khóa tại TASK 11. Giữ nguyên model, preprocessing và threshold, không refit. Test vẫn LOCKED. [Giao thức và cách chạy](docs/experimental_protocol.md) · [Báo cáo TASK 06](docs/task_reports/task_06/TASK_06_REPORT.md)

## Majority Class Baseline — TASK 07

TASK 07 **CLOSED_LOCAL**, EXP-01 **APPROVED**. DummyClassifier prior dùng chung cho A/B đạt AP **0,042820** và ROC-AUC **0,50** trên Effective Validation. Ở ngưỡng chính **0,5**, Accuracy đạt **95,72%** và Recall bằng **0%**. Ngưỡng đối chứng tối đa F1 **0,06809045616104549** cho Recall **100%**, Precision **4,28%** và F1 **8,21%**. Model artifact và benchmark đã được nghiệm thu. Các phép so sánh dùng AP đầy đủ từ bảng kết quả. Test vẫn LOCKED. [Báo cáo TASK 07](docs/task_reports/task_07/TASK_07_REPORT.md) · [Bảng kết quả](results/baseline/tables/baseline_metrics.csv)

## So sánh mô hình mặc định — TASK 08

EXP-02 **APPROVED**, TASK 08 **CLOSED_LOCAL**. LR-A dẫn Set A với AP **0,046211** và LR-B dẫn Set B với AP **0,075349** trên Effective Validation. Đây là thứ hạng mô tả phục vụ đối chiếu sau tuning. Test vẫn LOCKED. [Báo cáo TASK 08](docs/task_reports/task_08/TASK_08_REPORT.md) · [Bảng so sánh](results/default_models/tables/baseline_comparison.csv)

## Tuning trên development — TASK 09

EXP-03–05 **APPROVED**, TASK 09 **CLOSED_LOCAL**. Có 188/192 trial CV hoàn thành và 16/16 ứng viên After Tuning. [Báo cáo TASK 09](docs/task_reports/task_09/TASK_09_REPORT.md) · [Kết quả](results/tuning/tables/after_tuning_metrics.csv)

TASK 10 **CLOSED_LOCAL**. DEC-065 và Selection đã **LOCKED**, với LR-A-before làm đối chứng và LR-B-before làm mô hình chính. [Báo cáo TASK 10](docs/task_reports/task_10/TASK_10_REPORT.md) · [Final Selection Manifest](model_selection_manifest.json)

## Final Test — TASK 11

EXP-10 đã đánh giá 9 cấu hình trên 14.471 đơn trong một phiên và khóa truy cập lại. AP mô hình chính **0,038755**, Baseline **0,042844** và đối chứng Set A **0,049302**. TASK 11 **CLOSED_LOCAL**. [Báo cáo TASK 11](docs/task_reports/task_11/TASK_11_REPORT.md)

TASK 12 **CLOSED_LOCAL**. Snapshot hậu kiểm DEC-066 chỉ lưu local và quyền hậu kiểm đã đóng. Test giữ EVALUATED_LOCKED. [Báo cáo TASK 12](docs/task_reports/task_12/TASK_12_REPORT.md)

## Ablation và What-if — TASK 13

TASK 13 **CLOSED_LOCAL**. Năm cấu hình ablation dùng cùng Effective Train và Effective Validation. Bỏ nhóm vận chuyển làm AP giảm từ 0,07535 xuống 0,04500. What-if dùng LR-B-before và 3.256 cặp đầu vào có hỗ trợ từ development. [Báo cáo TASK 13](docs/task_reports/task_13/TASK_13_REPORT.md)

## Giải thích mô hình — TASK 14

TASK 14 **CLOSED_LOCAL**. Khoảng cách đứng đầu theo độ lớn hệ số, đóng góp log-odds tuyệt đối trung bình và mức giảm AP khi hoán vị. Hàm giải thích theo từng đơn dùng preprocessing đã khóa và tái tạo score của LR-B-before. [Báo cáo TASK 14](docs/task_reports/task_14/TASK_14_REPORT.md)

## Streamlit local — TASK 15–17

TASK 15 và TASK 16 **CLOSED_LOCAL**. Dự báo hàng loạt tự nhận diện CSV tiếng Việt hoặc tiếng Anh. Hai mẫu chứa cùng 20 đơn. Tệp kết quả dùng tiêu đề tiếng Việt và UTF-8 BOM. [Báo cáo TASK 16](docs/task_reports/task_16/TASK_16_REPORT.md) · [CSV mẫu tiếng Việt](examples/du_bao_mau_vi.csv) · [CSV mẫu tiếng Anh](examples/prediction_sample_en.csv)

Trên Effective Validation, 537/12.541 đơn giao trễ thực tế và 1.722/12.541 đơn được gắn cờ theo ngưỡng khóa. Điểm rủi ro trung bình 6,66/100 là điểm mô hình chưa hiệu chỉnh. Khi chưa xác minh đủ thông tin tại lúc đặt hàng, diễn giải kết quả của tập B trên snapshot có điều kiện. [Giao thức thực nghiệm](docs/experimental_protocol.md) · [Báo cáo TASK 17](docs/task_reports/task_17/TASK_17_REPORT.md)
