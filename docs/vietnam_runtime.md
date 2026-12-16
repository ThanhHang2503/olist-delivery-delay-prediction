# Chạy và chuyển Olist Analytics sang máy khác

Dùng Windows và Python **3.12.10 x64**. Bản chạy đầy đủ gồm mã nguồn, tài nguyên giao diện, kết quả tổng hợp và tệp local đã kiểm tra. Bản sao kiểm thử của TASK 19.7 được chạy ở đường dẫn khác với workspace nghiên cứu, bằng môi trường Python độc lập. [README](../README.md) · [Kiểm kê tệp](task_reports/task_19/vietnam_release_inventory.csv)

## Tệp cần chuẩn bị

| Nhóm | Đường dẫn bắt buộc |
| --- | --- |
| Điểm chạy, import và giao diện | `streamlit_ui.py`, các module có `runtime_required=True` trong bảng kiểm kê, `.streamlit/config.toml`, ba tệp `assets/olist_dashboard.html`, `assets/olist_vietnam.html`, `assets/olist_favicon.svg` |
| Môi trường và mẫu CSV | `requirements-streamlit.txt`, `requirements.txt`, `examples/du_bao_mau_vi.csv`, `examples/prediction_sample_en.csv` |
| Mô hình và ngưỡng | `model_selection_manifest.json`, `models/before_tuning/LR-B/threshold.json` và hai tệp local `model.joblib`, `preprocessing.joblib` trong cùng thư mục |
| Tổng quan, Phân tích và tạo mẫu | `results/streamlit_ui/data_manifest.json`, `validation_model_groups.csv` trong cùng thư mục, các bảng tổng hợp được đánh dấu runtime trong kiểm kê và `results/streamlit_ui/private/effective_train_features.csv` (local) |
| Tham chiếu Việt Nam | `docs/task_reports/task_19/data_sources_manifest.json`, `routing_manifest.json` trong cùng thư mục. Sáu tệp local dưới `data/processed/vietnam/` gồm `vietnam_provinces.csv`, `vietnam_route_matrix.csv`, `vietnam_carrier_reference.csv`, `exchange_rate.json`, `exchange_rate_history.csv` và `training_feature_ranges.csv`. |

Tổng cộng **9 tệp local** gồm hai tệp nhị phân mô hình, tập mẫu Effective Train và sáu tệp Việt Nam. Nhận bản đã nghiệm thu từ workspace nghiên cứu hoặc người quản lý dữ liệu, đặt đúng vị trí và so SHA-256 theo bảng kiểm kê. Tệp mô hình, bảng hiển thị và dữ liệu Việt Nam còn được đối chiếu tại lúc đọc. Nếu báo thiếu hoặc sai hash, khôi phục đúng bản đã xác minh. Giữ nguyên nội dung và tên tệp của cả bộ.

## Cài phụ thuộc và khởi chạy

Từ gốc bản sao, dùng trình thông dịch Python x64 đã xác minh. Lần cài đặt có Internet có thể chọn thư mục wheel bằng `pip download`. Dùng wheel đúng Python/Windows cho máy đích ngoại tuyến.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-streamlit.txt
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -B -m streamlit run streamlit_ui.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true
```

Để cài ngoại tuyến, từ máy có Internet tạo bộ wheel với `python -m pip download -r requirements-streamlit.txt -d <thư_mục_wheel>`. Chuyển wheel đã chuẩn bị riêng sang máy đích và chạy `.venv\Scripts\python.exe -m pip install --no-index --find-links <thư_mục_wheel> -r requirements-streamlit.txt`. Mở [giao diện localhost](http://127.0.0.1:8501).

Browser dùng tài nguyên Streamlit đóng gói local và biểu tượng tab SVG của dự án. Suy luận dùng LR-B-before và pipeline đã khóa. Luồng Việt Nam đọc Haversine, tham chiếu đường bộ, tỷ giá và biểu phí đã xác minh từ tệp. Các nguồn liên kết để người đọc tự mở khi cần. Ứng dụng runtime chỉ cần bảng tổng hợp đã lưu và tập mẫu Effective Train cho phần nghiên cứu. Dữ liệu gốc, dự báo cấp đơn Final Test, PBF và graph OSRM phục vụ tái lập nghiên cứu, ngoài bộ chạy.

## Tái lập kiểm tra runtime

Tạo bản sao vào thư mục mới trong workspace. Chỉ chạy bước đo trong bản sao vì phép kiểm thử lỗi tạm đổi tên ba artifact và khôi phục qua khối dọn dẹp. Chỉ chép bộ runtime đã có quyền sử dụng khi chuyển máy.

```powershell
.venv\Scripts\python.exe -I -B -X utf8 tests/verify_vietnam_release.py --prepare .qa19_7-runtime
& <python_venv_độc_lập> -I -B -X utf8 .qa19_7-runtime/tests/verify_vietnam_release.py --measure docs/task_reports/task_19/vietnam_performance_results.csv
```

Khởi chạy Streamlit từ gốc bản sao bằng Python của môi trường độc lập. Sau đó, từ repo gốc, chạy `.venv\Scripts\python.exe -B -X utf8 tests/smoke_vietnam_final_qa.py --app-url http://127.0.0.1:8501 --screenshots <thư_mục_ảnh_mới>`. Dùng thư mục ảnh mới nếu cần bảo toàn ảnh đã nghiệm thu.

## Nguồn, giấy phép và giới hạn

- **Olist.** Dataset trên Kaggle được ghi nhận theo CC BY-NC-SA 4.0 trong hồ sơ dữ liệu. Giữ dataset và bản ghi cấp đơn local, dẫn người tái lập tới nguồn chính thức. [Kaggle Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [Data Card](data_card.md)
- **OpenStreetMap và Geofabrik.** Ghi công OpenStreetMap contributors và Geofabrik. Giữ PBF, graph, ma trận và các bảng chứa dòng tuyến dẫn xuất local cho đến khi rà điều kiện phân phối ODbL. Bảng tổng hợp và hình sử dụng kèm nguồn. [OpenStreetMap và ODbL](https://www.openstreetmap.org/copyright) · [Geofabrik Việt Nam](https://download.geofabrik.de/asia/vietnam.html)
- **World Bank, BCB, VietinBank và hãng vận chuyển.** Giữ bản chụp nguồn và biểu phí GHN/GHTK local. Khi trình bày số liệu WDI/LPI, dẫn nguồn và điều khoản ghi công áp dụng. Số liệu từ hãng chỉ tham chiếu dịch vụ và điều kiện công bố. [Nguồn và quyền sử dụng đã ghi nhận](task_reports/task_19/TASK_19_2_REPORT.md) · [FX-01 và OSRM](task_reports/task_19/TASK_19_3_REPORT.md)

Tại Việt Nam, đây là mô phỏng bằng mô hình huấn luyện trên Olist Brazil. Chưa có nhãn thực tế để đánh giá độ chính xác hoặc căn chỉnh điểm. Giao diện dùng Haversine cho mô hình, giữ đường bộ và số giờ OSRM ở mục tham chiếu, và không thay phí của người dùng bằng kết quả tra hãng.
