# Kịch bản demo Olist Analytics

## Trình tự thao tác

| Thời gian | Cảnh | Thao tác |
|---|---|---|
| 00:00–00:15 | Giới thiệu | Tên đề tài, mục tiêu và phạm vi minh họa. |
| 00:15–00:35 | Tổng quan | Giới thiệu Olist, các thuật toán, mô hình chính và kết quả đánh giá khái quát. |
| 00:35–01:46 | Phân tích | Chọn khoảng cách, chọn cột, thêm phí vận chuyển và đổi nhóm để đọc nhận xét. |
| 01:46–02:00 | Kết quả đã lưu | Chèn hình Ablation của TASK 13. Đây là kết quả trên tập xác thực. |
| 02:00–02:30 | Brazil một đơn | Đổi thị trường, tạo dữ liệu ngẫu nhiên, dự báo và đọc giải thích. |
| 02:30–02:50 | Brazil CSV | Tải bảng mẫu, dự báo, chọn dòng và xuất CSV. |
| 02:50–03:50 | Việt Nam | Điền mẫu, chọn tỉnh, đổi phí VND, đọc kết quả và OSRM. Chèn kết quả tra cứu GHTK đã lưu ở 03:28–03:34, rồi quay lại thao tác đổi phí và dự báo lại. |
| 03:50–04:00 | Kết thúc | Tóm tắt ba chức năng và cảm ơn. |

## Lời thuyết minh

**00:01–00:14**  
Em xin trình bày đề tài dự báo nguy cơ giao hàng trễ trong thương mại điện tử. Mục tiêu là nhận biết sớm những đơn có nguy cơ trễ để người bán kịp kiểm tra tiến độ.

**00:16–00:23**  
Nghiên cứu sử dụng dữ liệu Ô-lít tại Bra-xin, với hơn chín mươi sáu nghìn đơn hàng.

**00:23–00:34**  
Nghiên cứu so sánh bốn thuật toán với mô hình cơ sở và chọn hồi quy lô-gít. Kết quả trên tập kiểm thử giảm so với tập xác thực.

**00:36–00:44**  
Ở trang Phân tích, em bắt đầu với khoảng cách từ nơi gửi đến nơi nhận.

**00:45–00:58**  
Khi chọn một cột, phần nhận xét cập nhật theo nhóm đơn tương ứng. Biểu đồ cho biết tỷ lệ đơn được cảnh báo có nguy cơ giao trễ.

**00:59–01:11**  
Em chọn thêm phí vận chuyển. Mỗi cụm cột cho thấy mô hình cảnh báo như thế nào ở những mức phí khác nhau trong cùng nhóm khoảng cách.

**01:12–01:28**  
Với nhóm đang chọn, ứng dụng lần lượt đối chiếu các mức phí trong cùng nhóm khoảng cách, rồi đối chiếu các quãng đường trong cùng nhóm phí.

**01:30–01:45**  
Khi đổi cột, đề xuất cũng đổi theo. Đơn được cảnh báo vẫn có thể giao đúng hạn. Nhân viên có thể kiểm tra trạng thái vận chuyển trước khi xử lý.

**01:47–01:59**  
Đây là biểu đồ thực nghiệm đã lưu. Khi bỏ nhóm thông tin vận chuyển, khả năng xếp các đơn trễ lên đầu giảm nhiều nhất trong các phương án đã thử.

**02:01–02:14**  
Ở thị trường Bra-xin, em tạo một đơn mẫu ngẫu nhiên. Phí vận chuyển nhập theo đơn vị tiền tệ gốc của bộ dữ liệu.

**02:15–02:29**  
Sau khi dự báo, ứng dụng hiển thị điểm nguy cơ và kết quả phân loại. Biểu đồ bên cạnh cho thấy các thông tin làm điểm tăng hoặc giảm.

**02:31–02:40**  
Với nhiều đơn, em tải tệp mẫu lên để mô hình dự báo theo từng dòng.

**02:41–02:49**  
Em chọn một dòng để xem giải thích và xuất toàn bộ kết quả ra tệp.

**02:51–03:04**  
Ở thị trường Việt Nam, em điền dữ liệu mẫu, chọn nơi nhận và kiểm tra khoảng cách địa lý tự động tính theo hai tỉnh.

**03:05–03:19**  
Em nhập phí vận chuyển bằng đồng Việt Nam. Đây là điểm mô phỏng từ mô hình huấn luyện trên dữ liệu Bra-xin, chưa có nhãn giao hàng Việt Nam để kiểm chứng.

**03:20–03:28**  
Ô ét rờ em ước tính thời gian lái xe. Giao hàng còn có khâu lấy hàng, trung chuyển và bàn giao.

**03:28–03:34**  
Đây là ví dụ tra cứu biểu phí của Giao Hàng Tiết Kiệm.

**03:34–03:49**  
Có thể tra cứu thông tin dịch vụ vận chuyển. Khi sửa phí, kết quả cũ biến mất. Em dự báo lại để xem mô hình phản ứng với đầu vào mới.

**03:51–03:59**  
Video đến đây là kết thúc. Em trân trọng cảm ơn thầy và các bạn đã theo dõi.
