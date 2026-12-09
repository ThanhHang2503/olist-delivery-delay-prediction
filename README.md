# Olist Delivery Delay Prediction

- **Đề tài** Dự báo nguy cơ giao hàng trễ trong thương mại điện tử
- **Sinh viên** Bùi Thị Thanh Hằng · MSSV ghi trong bản đăng ký lưu cục bộ
- **Môn học** Phân tích dữ liệu

Giao hàng trễ ảnh hưởng đến trải nghiệm khách hàng và làm tăng áp lực điều phối logistics. Đồ án phân tích tỷ lệ giao trễ theo thời gian, khu vực và đặc điểm đơn hàng, đồng thời so sánh các mô hình để nhận diện sớm nguy cơ giao trễ.

## Dữ liệu và phạm vi

- Dữ liệu dự kiến là **Brazilian E-Commerce Public Dataset by Olist**. Sáu bảng dự kiến gồm đơn hàng, mặt hàng, sản phẩm, người bán, khách hàng và vị trí địa lý.
- Đơn vị quan sát là một đơn hàng (`order_id`). Bài toán phân loại nhị phân dùng nhãn `is_delayed` dựa trên ngày giao thực tế và ngày dự kiến hợp lệ. Đồ án tập trung vào giao trễ.
- Mốc dự báo là **`order_purchase_timestamp`**, ngay khi tạo đơn. Ở TASK 04, sinh viên sẽ xem xét quy tắc so sánh theo ngày lịch hoặc timestamp. Đặc trưng mô hình phải có sẵn tại mốc dự báo.

## Phương pháp và công nghệ

Dùng Majority Class Baseline, Logistic Regression, Decision Tree, Random Forest và LightGBM. Dữ liệu chia theo thời gian 70/15/15, tuning dùng Time-series Cross-validation trên Train, chỉ số chính là Average Precision. Các thực nghiệm đã duyệt gồm Ablation Study, What-if và Sensitivity Analysis.

Công nghệ dự kiến gồm Python 3.12.x x64, Pandas, NumPy, scikit-learn, LightGBM, Jupyter, Matplotlib, Seaborn, Plotly, Joblib, Streamlit, pytest và Git. SHAP được xem xét ở TASK giải thích mô hình. Giao diện Streamlit thuộc TASK 16 và có yêu cầu thiết kế riêng.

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

PRE-00 và TASK 00 đã đóng. TASK 01 đã được nghiệm thu. Xem [đặc tả nghiên cứu](docs/research_design.md), [danh mục rủi ro](docs/risk_register.md), [ma trận yêu cầu](docs/requirements_traceability.md) và [báo cáo TASK 01](docs/task_reports/task_01/TASK_01_REPORT.md). Video demo là sản phẩm bắt buộc của dự án và được thực hiện tại TASK 19.

[Lộ trình 20 TASK](docs/TASK_ROADMAP.md) · [MASTER CONTEXT](docs/MASTER_CONTEXT.md) · [Decision Log](docs/decisions/DECISION_LOG.md) · [Tài liệu căn cứ](docs/references/README.md)
