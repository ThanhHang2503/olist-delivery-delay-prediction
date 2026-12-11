# Dữ liệu Olist gốc

Thư mục này chứa các CSV nguyên gốc lấy từ Olist trên Kaggle. Giữ nguyên tên tệp và nội dung. Git chỉ theo dõi hướng dẫn trong thư mục này. Xem [Data Card](../../docs/data_card.md) về nguồn, giấy phép, phạm vi và cách lấy dữ liệu. Kiểm tra tính toàn vẹn từng tệp bằng [Data Manifest](../../results/data_profile/dataset_manifest.csv).

Để chạy kiểm kê từ thư mục gốc của repo, dùng Python 3.12 trong môi trường dự án và thay ngày dưới đây bằng ngày thu thập thực tế nếu tải một bản khác:

```powershell
.\.venv\Scripts\python.exe -I -B -X utf8 src/data_processing/profile_raw_data.py --collected-on 2026-12-09 --source-version 2
```

Đối chiếu SHA-256 trước khi tái sử dụng các kết quả đã lưu. Script đọc CSV gốc và ghi báo cáo vào `results/data_profile/` cùng từ điển dữ liệu trong `docs/`.
