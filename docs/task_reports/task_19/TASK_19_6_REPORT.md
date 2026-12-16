# TASK 19.6 — Dự báo một đơn Việt Nam trên Streamlit

**CLOSED_LOCAL · 11/12/2026.** TASK 19.5 đã CLOSED_LOCAL sau khi đối chiếu hash với manifest và dùng lại chín kết quả kiểm thử. TASK 18 giữ PROVISIONALLY_COMPLETED. Quyết định DEC-071–DEC-073 tiếp tục áp dụng. Phạm vi TASK 19.1 được kiểm tra qua DEC-072 và tài liệu quản lý dự án vì không tìm thấy báo cáo riêng. [Hồ sơ EXP11–EXP15](TASK_19_5_REPORT.md)

## Kết quả theo yêu cầu

| Mã | Thành phần và hành vi |
| --- | --- |
| VN-UI-01 | Bộ chọn **Brazil / Việt Nam** trên Trang 3. Việt Nam chỉ có dự báo một đơn. Có ngày và giờ đặt, phí VND, số dòng, tổng trọng lượng và thể tích. Hai phương thức khoảng cách tách riêng. Chọn cùng tỉnh yêu cầu điền km. Đổi cách nhập, đổi điểm gửi/nhận hoặc sửa đầu vào xóa kết quả cũ. |
| VN-UI-02 | LR-B-before trả điểm mô phỏng và cờ từ ngưỡng khóa. Nhãn dưới ngưỡng là **Không được gắn cờ nguy cơ giao trễ**. Lưu ý về giới hạn kiểm chứng tại Việt Nam hiển thị cùng kết quả. |
| VN-UI-03 | Dùng chung biểu đồ đóng góp với Brazil. Cam cho tăng điểm, xanh cho giảm điểm. Tooltip hiển thị giá trị gốc, nguồn giá trị và phí theo VND. Nhận xét lấy tối đa hai đóng góp nổi bật mỗi chiều theo cùng tiêu chí hiển thị của Brazil. Cờ điền trung vị tách rõ khỏi đầu vào. |
| VN-UI-04 | Dữ liệu ngoài khoảng thường gặp có thông báo nhẹ. Vượt Min–Max có cảnh báo rõ hơn. Thiếu hợp lệ hiển thị tên biến và số đã cung cấp. Đơn sai hoặc thiếu quá hai biến bị chặn bởi adapter. |
| VN-UI-05 | Chỉ khi có hai tỉnh khác nhau mới hiện Haversine, đường bộ, số giờ lái ước tính và hệ số vòng. Dùng đúng chiều gửi–nhận. Đồng tỉnh và nhập tay không hiển thị dữ liệu tuyến. |
| VN-UI-06 | Tra cứu hãng trong một mục mở rộng. Người dùng xác nhận dịch vụ và các nhóm nguồn, dùng trọng lượng đã nhập để kiểm tra điều kiện. Mức cơ sở, phần cộng theo cân, VAT, mốc tính thời gian và ghi chú lấy từ dữ liệu local. Giữ nguyên phí nhập khi đổi tham chiếu. |

Ba khu vực là nhập liệu, kết quả kèm giải thích, và logistics tham chiếu. Giao diện dùng chung màu, kiểu chữ và điều hướng ba trang. Phí VND chấp nhận số liền và dấu chấm phân nhóm theo cách viết tiếng Việt, ví dụ **45000** hoặc **45.000**. Các giá trị được chuẩn hóa trước khi chuyển cho adapter; tỷ giá và số BRL giữ ở lớp nội bộ.

## Tệp thay đổi

- [streamlit_ui.py](../../../streamlit_ui.py) thêm bộ chọn thị trường tại điểm vào Trang 3 và tái sử dụng biểu đồ đóng góp. Hai hàm dự báo Brazil, Tổng quan, Phân tích và điều hướng giữ nguyên nội dung.
- [ui_vietnam.py](../../../src/streamlit_core/ui_vietnam.py) kết nối widget với adapter, trình bày kết quả, cảnh báo và tham chiếu. [olist_vietnam.html](../../../assets/olist_vietnam.html) định dạng riêng khu vực Việt Nam.
- [test_vietnam_ui.py](../../../tests/test_vietnam_ui.py) kiểm tra widget và dữ liệu hiển thị. [smoke_vietnam_ui_browser.py](../../../tests/smoke_vietnam_ui_browser.py) chạy Edge trên Streamlit local và lưu ảnh.
- Cập nhật MASTER_CONTEXT, TASK_ROADMAP, nhật ký, hồ sơ nghiệm thu TASK 19.5 và hồ sơ kiểm thử của TASK 19.6.

## Ca kiểm thử và ảnh

| Ca | Kết quả đối chiếu |
| --- | --- |
| Hà Nội → TP.HCM, phí 45.000 VND | Điểm **5,927%**, dưới ngưỡng. Haversine **1.143,23 km**, OSRM **1.617,75 km**. Điểm hiển thị khớp adapter. |
| Cùng tỉnh và nhập tay | Cùng tỉnh thiếu km bị chặn. Nhập tay **4.000 km**, phí **150.000 VND** là ca kiểm thử biên, cho **15,111%** và cảnh báo vượt miền. Cả hai cách đều không hiện đường bộ tham chiếu. |
| Thiếu phí và trọng lượng, 300 km | Đủ **5/7** đặc trưng, điểm **4,619%**, thông báo điền trung vị. Khi bỏ thêm thể tích hoặc nhập phí âm, phần dự báo cũ biến mất và đầu vào bị chặn. |
| GHN và GHTK | Dò theo nhóm xác nhận. Ví dụ GHN hiển thị mức cơ sở **21.000 VND** và mức cộng **2.500 VND**. GHTK Express giao đến xã hiển thị **30.000 VND** đã gồm VAT, khung thời gian từ lúc lấy hàng và điều kiện cộng thêm theo nguồn. |

Ảnh từ phiên Microsoft Edge trên localhost. [Liên tỉnh và OSRM](vietnam_ui_screenshots/vn_01_du_bao_lien_tinh.png) · [Dự báo ngoài miền](vietnam_ui_screenshots/vn_02_du_bao_ngoai_mien.png) · [Tham chiếu hãng](vietnam_ui_screenshots/vn_03_tham_chieu_hang_van_chuyen.png)

## Kiểm thử và tính toàn vẹn

**47 PASS, 0 FAIL, 0 BLOCKED** trong lượt cuối, gồm 5 kiểm thử widget Việt Nam, 34 kiểm thử hồi quy Streamlit và 8 kiểm tra Edge. Trên Edge, hai CSV Brazil cho cùng điểm và cờ phân loại ở 20/20 dòng, sai khác điểm lớn nhất bằng 0. Hai trang còn lại giữ KPI, biểu đồ và điều khiển hiện có. Bố cục Việt Nam được kiểm tra ở 1.440 px và 430 px. [Kết quả kiểm thử](vietnam_ui_test_results.csv) · [Manifest và SHA-256](vietnam_ui_manifest.json)

Edge trong sandbox gặp lỗi tiến trình GPU. Lượt cuối dùng hồ sơ Edge tạm ngoài sandbox, Streamlit chỉ lắng nghe trên loopback và trình duyệt được cấu hình chặn đường ra Internet. Một yêu cầu tải SVG dự phòng của biểu tượng giao hàng có sẵn trong sidebar bị chặn, nhận 0 byte. Dự báo, biểu đồ, OSRM và tra cứu hãng đều hoạt động trong điều kiện này. Không có cuộc gọi API bên ngoài từ trang dự báo.

Selection LOCKED, Test EVALUATED_LOCKED, quyền hậu kiểm DEC-066 CLOSED. Mô hình, preprocessing và ngưỡng 0.07923154557075505 được kiểm tra theo SHA-256 khóa. Xác minh các tệp EXP11–EXP15 từ manifest, không chạy lại thực nghiệm. Kết quả ở giao diện phục vụ mô phỏng, cần dữ liệu giao hàng có nhãn để đánh giá trên thị trường Việt Nam.

TASK 19.7 vẫn tiếp nhận kiểm tra tắt hẳn Docker daemon nếu điều kiện cho phép. Sai lệch DOCX và thiếu PDF tiếp tục được ghi nhận cho TASK 19.8. Sinh viên đã duyệt đóng local và giao phạm vi TASK 19.7.
