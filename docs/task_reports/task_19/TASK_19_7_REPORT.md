# TASK 19.7 — Kiểm thử và nghiệm thu tổng thể

**CLOSED_LOCAL · 11/12/2026.** TASK 19.6 đã CLOSED_LOCAL. Đối chiếu 17 tệp bàn giao và tái sử dụng 47 kết quả đã nghiệm thu. TASK 18 giữ PROVISIONALLY_COMPLETED. Phạm vi TASK 19.1 được đối chiếu theo DEC-072 và hồ sơ quản lý vì chưa thấy báo cáo độc lập trong workspace. [Hồ sơ đóng TASK 19.6](TASK_19_6_REPORT.md)

## Kết quả nghiệm thu

**17 PASS · 0 FAIL · 1 BLOCKED.** Mục BLOCKED là thử nghiệm tắt Docker Desktop toàn máy. Hai container của dự án khác đang chạy. Thử nghiệm thay thế dùng tài khoản bị từ chối quyền truy cập named pipe Docker. [Kết quả từng phép kiểm tra](vietnam_final_qa_test_results.csv)

| Mã | Trạng thái | Bằng chứng |
| --- | --- | --- |
| QA-01 · Tích hợp | PASS | Tổng quan và Phân tích giữ KPI, thao tác chọn biến và số liệu. Brazil dự báo một đơn, đọc hai CSV và xuất 20/20 dòng khớp điểm và cờ. Việt Nam kiểm tra hai tỉnh, cùng tỉnh, nhập tay, thiếu/sai, dưới và trên ngưỡng, đổi thị trường, giải thích VND và tham chiếu logistics. |
| QA-02 · Offline | PASS với thử nghiệm thay thế | Edge dùng proxy không có Internet. Theo dõi 171 URL tài nguyên trên ba trang và ghi nhận 0 yêu cầu ra ngoài. Đã loại việc tải SVG dự phòng từ CDN. Named pipe Docker từ chối tài khoản kiểm thử. |
| QA-03 · Hiệu năng | PASS | Đo lần đầu và lượt ấm, gồm nạp mô hình, dữ liệu, dự báo, tra cứu và RAM. 60 lần chấm xen kẽ ổn định. Kiểm tra CSV 20 và 1.000 dòng. |
| QA-04 · Tái lập | PASS | Python 3.12.10 x64 độc lập, 46 phiên bản khóa đúng và pip check đạt. Bản sao ở đường dẫn khác chạy trên Edge với 48 tệp runtime gồm 9 tệp local. Kiểm tra thông báo khi thiếu từng artifact trong ba nhóm và khôi phục các tệp trong bản sao. |
| QA-05 · Dữ liệu và repository | PASS | Phân loại tệp công khai có điều kiện, tệp ghi nguồn và tệp local. Giữ sáu bảng chứa dòng tuyến dẫn xuất ngoài Git. Rà mẫu token, khóa riêng, mã sinh viên và cột định danh cấp đơn trong các tệp dự kiến công khai. |
| QA-06 · Tài liệu | PASS | README và hướng dẫn runtime có đường dẫn, cách cài cho máy dùng offline, quy tắc sử dụng, nguồn và giới hạn. |
| QA-07 · Dọn dẹp | PASS | Xóa bản sao thử nghiệm và bản chụp mới trùng SHA-256 với ảnh đã nghiệm thu. Giữ tệp phục vụ nghiên cứu và bằng chứng, kể cả lần dựng OSRM thất bại đã lưu. |
| QA-08 · Edge thực tế | PASS | Kiểm tra ba trang ở 1.440 px, phần Việt Nam ở 430 px, ba vòng chuyển thị trường, kết quả cũ và bộ ảnh cuối. Không gặp lỗi hiển thị nghiêm trọng trong phạm vi đã kiểm tra. |

## Lỗi và cách xử lý

- Trong TASK 19.6, metadata biểu tượng trang làm Edge yêu cầu SVG dự phòng của biểu tượng giao hàng. TASK 19.7 tách favicon local khỏi biểu tượng Material đóng gói của sidebar. Giữ nguyên bố cục và điều hướng. Kiểm tra Edge ghi nhận **0 yêu cầu công khai** sau sửa.
- Lượt đo đầu trên Windows không dừng được tiến trình con qua công cụ dòng lệnh. Script QA chuyển sang dùng handle của tiến trình con đã tạo. Tiến trình còn sót của lượt đầu và máy chủ dành cho Edge được dừng sau khi xác minh cổng và PID. Lượt đo sau tự dọn thành công. Các tiến trình phục vụ dự án khác được giữ.
- Mô phỏng lỗi trên bản sao cho thông báo rõ khi thiếu mô hình LR-B, manifest dữ liệu hiển thị hoặc ma trận tuyến. Bản sao khởi chạy lại với tất cả tệp đã khôi phục.

## Hiệu năng

Đo trên cùng máy Windows, process Python độc lập và bộ dữ liệu local. Lạnh nghĩa là process mới hoặc lần nạp đầu trong process. Lượt ấm dùng cùng process, hoặc cùng hồ sơ trình duyệt. Các phép đo đơn vị ms trong bảng là trung vị nếu có nhiều mẫu. Kết quả chi tiết có P95, số mẫu, đơn vị và số dòng mỗi lần gọi. [28 dòng đo](vietnam_performance_results.csv)

| Phép đo | Lạnh / đầu tiên | Ấm / lặp |
| --- | ---: | ---: |
| Khởi động Streamlit đến HTTP health | 2,075 giây | 14,54 ms cho health khi server chạy |
| Điều hướng Edge đến kết quả trang Tổng quan | 4,336 giây | 294,94 ms với cache trình duyệt |
| Nạp model và preprocessing đã xác minh | 71,82 ms | 4,67 ms khi nạp lại cùng process |
| Nạp tham chiếu Việt Nam | 33,99 ms | 0,176 ms từ cache trong process |
| Nạp bảng tổng hợp và tập mẫu development | 30,58 ms / 170,59 ms | — |
| Brazil một đơn, gồm giải thích | 26,77 ms | 29,76 ms |
| Việt Nam một đơn, gồm adapter và giải thích | 32,54 ms | 27,02 ms |
| Brazil đọc, chấm và xuất CSV 20 / 1.000 dòng | — | 15,38 ms / 94,08 ms |
| Tra OSRM / GHN / GHTK | — | 0,0003 / 0,0114 / 0,0181 ms |

Streamlit dùng **60,74 MiB** trước khi phục vụ trang đầu. Sau các luồng Edge, working set **243,65 MiB**, đỉnh **247,09 MiB**. Process đo Python riêng có working set **207,30 MiB** sau các phép đo lặp, đỉnh **239,68 MiB**. Thời gian lần nạp đầu và một lần đo Edge không đại diện cho phân phối trên máy khác. Các lượt lặp ổn định, không cần thêm cache hoặc thay đổi mô hình.

## Tính toàn vẹn và phát hành

LR-B-before, hai tệp nhị phân, ngưỡng **0.07923154557075505**, bảy đặc trưng và các khóa nghiên cứu được đối chiếu SHA-256. Selection LOCKED, Test EVALUATED_LOCKED, DEC-066 CLOSED. Đối chiếu EXP11–EXP15 từ tệp lưu và tái sử dụng nghiệm thu các thực nghiệm trước. Không mở dữ liệu Test cấp đơn hoặc chạy lại thực nghiệm.

Bản thử chuyển máy giữ nguyên đường dẫn tương đối và chỉ chép 48 tệp runtime cùng script kiểm tra. Phiên bản Python và 46 phụ thuộc khớp requirements. Tính di động được kiểm tra bằng bản sao và venv độc lập trên cùng máy, chưa đo trên phần cứng thứ hai. [Hướng dẫn runtime](../../vietnam_runtime.md)

| Phân loại | Tệp và điều kiện |
| --- | --- |
| Công khai dự kiến | Mã nguồn, cấu hình công khai, script kiểm tra và tệp tổng hợp đã rà. |
| Công khai kèm ghi nguồn | Báo cáo và hình mô phỏng, số liệu tổng hợp OSM/LPI/WDI, ghi rõ nguồn và điều kiện áp dụng. |
| Chỉ local | Dataset và đầu ra cấp đơn Olist, PBF/graph/ma trận OSRM, sáu bảng kết quả chứa dòng tuyến, bản chụp tỷ giá và hãng, model/preprocessing, tập Train dùng tạo mẫu, hồ sơ nộp và cấu hình môi trường. |

Giấy phép theo Data Card và hồ sơ TASK 19.2–19.3. Bảng kiểm kê liệt kê đường dẫn, kích thước, tình trạng Git, phân loại và hash cho tệp runtime. Tệp dự kiến công khai lớn nhất là bảng PR tuning khoảng **5,19 MB**. Kiểm kê và manifest tự tham chiếu được kiểm tra riêng. [Kiểm kê phát hành](vietnam_release_inventory.csv) · [Data Card](../../data_card.md) · [OSRM và nguồn ODbL](TASK_19_3_REPORT.md)

## Tệp thay đổi và dọn dẹp

- [streamlit_ui.py](../../../streamlit_ui.py) và [olist_favicon.svg](../../../assets/olist_favicon.svg) sửa đường nạp biểu tượng tab. Không sửa hai luồng dự báo, adapter, pipeline hoặc các trang nghiên cứu.
- [verify_vietnam_release.py](../../../tests/verify_vietnam_release.py), [smoke_vietnam_final_qa.py](../../../tests/smoke_vietnam_final_qa.py) và [audit_vietnam_release.py](../../../tests/audit_vietnam_release.py) tái lập kiểm tra runtime, Edge và kiểm kê.
- [README](../../../README.md), [hướng dẫn runtime](../../vietnam_runtime.md), MASTER_CONTEXT, TASK_ROADMAP và các log được cập nhật. `.gitignore` giữ bảng cấp tuyến và bản sao QA ở local. Hồ sơ TASK 19.6 được đóng theo chỉ thị.
- Dọn **53 tệp, 3.878.989 byte** trong bản sao tạm và ảnh mới trùng byte. Giữ ảnh gốc TASK 19.6, graph/pipeline, dữ liệu, kết quả và cả log lỗi có giá trị nghiên cứu. [Nhật ký dọn dẹp](vietnam_cleanup_log.csv)

## Hình minh chứng và bàn giao

- Trang 1 và 2 [Tổng quan](vietnam_final_screenshots/01_tong_quan.png) · [Phân tích](vietnam_final_screenshots/02_phan_tich.png)
- Brazil [Dự báo một đơn](vietnam_final_screenshots/03_brazil_mot_don.png) · [Kết quả CSV](vietnam_final_screenshots/04_brazil_hang_loat.png)
- Việt Nam [Liên tỉnh, ảnh tái chụp trùng byte với bản đã duyệt](vietnam_ui_screenshots/vn_01_du_bao_lien_tinh.png) · [Cảnh báo ngoài miền](vietnam_final_screenshots/06_viet_nam_ngoai_mien.png) · [Tham chiếu hãng](vietnam_final_screenshots/07_viet_nam_tham_chieu.png)

Ứng dụng sẵn sàng để dùng làm bằng chứng giao diện và số liệu mô phỏng sau khi nghiệm thu. TASK 19.8 còn đối chiếu DOCX lệch hash và PDF chưa có ở thư mục nộp. Thử tắt daemon toàn máy tiếp tục phụ thuộc vào việc giải phóng dịch vụ dùng chung. Báo cáo chính giữ nguyên. Sinh viên đã nghiệm thu TASK 19.7 và yêu cầu chạy ứng dụng local. TASK 19.8 chờ chỉ thị riêng. [Manifest nghiệm thu](vietnam_final_qa_manifest.json)
