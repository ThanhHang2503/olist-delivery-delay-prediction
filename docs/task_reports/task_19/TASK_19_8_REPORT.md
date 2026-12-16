# TASK 19.8 — Cập nhật báo cáo khoa học

**READY_FOR_REVIEW · 11/12/2026.** TASK 19.7 giữ CLOSED_LOCAL. TASK 18 giữ PROVISIONALLY_COMPLETED đến khi sinh viên duyệt. Báo cáo độc lập TASK 19.1 không có trong workspace. Phạm vi bước đó được đối chiếu qua DEC-072, MASTER_CONTEXT và TASK_ROADMAP.

## Bản gốc và bản bàn giao

Bản DOCX sinh viên chỉ định được sao lưu nguyên trạng trước khi chỉnh. Bản hiện tại khác manifest TASK 18 về hash, kích thước và cấu trúc. Chưa có chuỗi phiên bản để gán nguyên nhân hoặc tác giả của thay đổi. Tại thời điểm tiếp nhận không có PDF cùng tên. Bản Word đầu vào render thành 59 trang, trong khi hồ sơ TASK 18 ghi 70 trang cho lần bàn giao cũ. Bản cập nhật có **67 trang**. Trang bìa trùng từng pixel khi render hai bản bằng cùng công cụ.

| Tệp | SHA-256 |
| --- | --- |
| DOCX hiện tại trước chỉnh và bản sao lưu | e151d9c2a5bfbe7837b8cbf0692d32978b582344b37f1680aa02002d137cf48e |
| DOCX bàn giao | 0ce2fbd60c077115f8fd969ed2d034193f76982a29eae5cd0738ed50324b9b62 |
| PDF bàn giao | a5526166a56d725f3e23b6b12f017b5b3e3065a1fd1bae10521376841a71d345 |

Tệp nộp và sao lưu nằm trong thư mục local được Git ignore. Manifest TASK 18 giữ hồ sơ hash cũ trong lịch sử và ghi thêm hash của bản hiện hành.

## Nội dung chỉnh

- Tóm tắt tiếng Việt có thêm kết quả mô phỏng. Bổ sung Abstract tiếng Anh cho mục đã có trong mục lục nguồn.
- Chương 1 bổ sung phạm vi, mục tiêu, câu hỏi nghiên cứu và quy trình mô phỏng. Chương 2 bổ sung 34 điểm đại diện, OSM/OSRM, ma trận 1.122 tuyến, QA, tỷ giá và nguồn logistics tham chiếu.
- Chương 5 bổ sung giao thức EXP11–EXP15, mốc kiểm soát, kiểm tra miền huấn luyện và cách dùng pipeline đã huấn luyện. Chương 6 trình bày thiết kế, số liệu và cơ chế diễn giải từng thực nghiệm. Chương 7 thảo luận giới hạn chuyển mô hình từ Brazil.
- Chương 8 thay bốn ảnh giao diện cũ, thêm ba ảnh Việt Nam đã duyệt, mô tả đủ ba trang và ghi kết quả tích hợp, đo hiệu năng và xác minh offline thay thế.
- Chương 9 và phụ lục bổ sung trả lời RQ-08, giới hạn suy rộng, hướng đánh giá có nhãn và hướng tái lập.

## Hình và bảng bổ sung

- Bảng 6.5. Khoảng cách, phí và điểm theo đơn giả định · trang 29
- Hình 6.4. Điểm mô phỏng của tám đơn tại Việt Nam · trang 30
- Hình 6.5. Chênh lệch điểm do các mốc tỷ giá so với mốc triển khai · trang 31
- Hình 6.6. Độ nhạy theo từng biến trên lưới mô phỏng · trang 32
- Hình 6.7. Độ nhạy theo hai tổ hợp biến trên lưới mô phỏng · trang 32
- Hình 6.8. Kiểm tra miền huấn luyện của các đầu vào mô phỏng · trang 33
- Hình 6.9. Đối chiếu hình học và đường bộ trên 1.122 tuyến · trang 33
- Hình 8.5. Dự báo liên tỉnh cho một đơn Việt Nam · trang 47
- Hình 8.6. Cảnh báo đầu vào nằm ngoài miền đối chiếu · trang 47
- Hình 8.7. Tham chiếu tuyến đường và dịch vụ vận chuyển · trang 48

## Nguồn bổ sung

- [5] Quốc hội. (2025). Nghị quyết số 202/2025/QH15 về việc sắp xếp đơn vị hành chính cấp tỉnh. [Nguồn](https://chinhphu.vn/?classid=1&docid=213930&orggroupid=1&pageid=27160)
- [6] Thủ tướng Chính phủ. (2025). Quyết định số 19/2025/QĐ-TTg ban hành Bảng danh mục và mã số các đơn vị hành chính Việt Nam. [Nguồn](https://chinhphu.vn/?classid=0&docid=214409&pageid=27160)
- [7] Thủ tướng Chính phủ. (2025). Quyết định số 759/QĐ-TTg phê duyệt Đề án sắp xếp, tổ chức lại đơn vị hành chính các cấp và xây dựng mô hình tổ chức chính quyền địa phương 02 cấp. [Nguồn](https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2025/4/44743/56078-1-2025669-670759-qd-ttg.pdf)
- [8] Geofabrik. (2026). Vietnam: OpenStreetMap data extract, snapshot 01/12/2026. [Nguồn](https://download.geofabrik.de/asia/vietnam/)
- [9] OpenStreetMap contributors. (không ngày). Copyright and license: Open Database License 1.0. [Nguồn](https://www.openstreetmap.org/copyright)
- [10] GeoNames. (không ngày). GeoNames geographical database. [Nguồn](https://www.geonames.org/)
- [11] VietinBank. (2026). Tỷ giá khách hàng cá nhân, tỷ giá trung tâm ngày 11/12/2026. [Nguồn](https://www.vietinbank.vn/ty-gia-khcn)
- [12] Banco Central do Brasil. (2026). PTAX, cotações de fechamento de 10/12/2026. [Nguồn](https://ptax.bcb.gov.br/ptax_internet/consultarTodasAsMoedas.do?method=consultaTodasMoedas)
- [13] World Bank. (không ngày). Official exchange rate (LCU per US$, period average), PA.NUS.FCRF. World Development Indicators. [Nguồn](https://data.worldbank.org/indicator/PA.NUS.FCRF)
- [14] Giao Hàng Nhanh. (không ngày). Dịch vụ giao hàng và bảng giá. [Nguồn](https://ghn.vn/pages/dich-vu-giao-hang)
- [15] Giao Hàng Tiết Kiệm. (2025). Bảng giá dịch vụ Express áp dụng từ 01/12/2025. [Nguồn](https://ghtk.vn/dich-vu-giao-hang/giao-hang-tan-noi-express/bang-gia-dich-vu-express-ap-dung-tu-01-12-2025/)
- [16] Arvis, J.-F., Ojala, L., Shepherd, B., Ulybina, D., & Wiederer, C. (2023). Connecting to Compete 2023: Trade Logistics in an Uncertain Global Economy. World Bank, Phụ lục 1. [Nguồn](https://documents1.worldbank.org/curated/en/099042123145531599/pdf/P17146804a6a570ac0a4f80895e320dda1e.pdf#page=47)
- [17] Project OSRM. (không ngày). OSRM Backend, bản 6.0.0 và tài liệu Table Service. [Nguồn](https://github.com/Project-OSRM/osrm-backend)

## Xác minh

- Đối chiếu 24/24 artifact EXP11–EXP15, 5 hash khóa nghiên cứu và 3 artifact của LR-B-before. Ngưỡng là 0.07923154557075505. Dữ liệu đối chiếu là CSV, PNG, manifest và kết quả QA đã lưu.
- Rà trực quan đủ 67 trang PDF. Kiểm tra trang bìa, vị trí chú thích, phân trang bảng, công thức, ảnh và URL tham khảo. Chuẩn A4, Times New Roman 13 pt và giãn dòng 1,5 cho thân bài. Bảng dùng 11–12 pt, giãn dòng 1,15 để giữ khả năng đọc. Mục lục và danh mục dùng kiểu chữ riêng. Kiểm tra 139 mục với số trang in và đích liên kết PDF.
- Phương án ngoại tuyến đã duyệt ghi nhận 0 yêu cầu ngoài loopback và tiến trình kiểm thử bị từ chối truy cập Docker API. Chưa có phiên tắt daemon Docker toàn máy.
- Chưa tìm thấy nội dung Lời cam đoan trong DOCX đầu vào. Mục không có đích đã bỏ khỏi mục lục. Nếu mẫu nộp yêu cầu, sinh viên tự bổ sung và xác nhận cam đoan ở lần nghiệm thu.
- PDF được xuất bằng LibreOffice Writer và là bản đã đối chiếu phân trang. Kiểm tra DOCX dựa trên cấu trúc tệp và các trường tham chiếu đã lưu. Chưa có lượt render bằng Microsoft Word trên máy này.
- Git HEAD và Git index giữ như lúc bắt đầu. Kiểm tra diff toàn repo ghi nhận cảnh báo khoảng trắng ở các thay đổi Streamlit đã có từ trước TASK 19.8.

[Kết quả QA](vietnam_report_qa_results.csv) · [Manifest](vietnam_report_manifest.json)
