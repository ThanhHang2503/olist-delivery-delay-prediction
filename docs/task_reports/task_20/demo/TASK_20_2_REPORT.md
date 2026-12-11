# TASK 20.2 — Video demo Olist Analytics

**APPROVED · 11/12/2026**

Video trình bày bảy cảnh trong bốn phút. Cảnh mở và kết được thiết kế theo màu của Olist Analytics. Các thao tác Streamlit lấy từ một phiên Edge chạy website local, chỉ ghi vùng nội dung. Phiên quay dùng dữ liệu mẫu hoặc bộ tạo dữ liệu ngẫu nhiên có sẵn trong ứng dụng.

| Cảnh | Khoảng thời gian | Bằng chứng trong video |
|---|---|---|
| Giới thiệu | 00:00–00:15 | Tên đề tài, mục tiêu phát hiện sớm nguy cơ giao trễ và phạm vi minh họa tại Brazil và Việt Nam. |
| Tổng quan | 00:15–00:35 | Dữ liệu Olist, các thuật toán, Logistic Regression và kết quả đánh giá khái quát. |
| Phân tích | 00:35–02:00 | Chọn khoảng cách, phối hợp với phí và thay cột để đọc nhận xét. Cuối cảnh chèn biểu đồ Ablation trên tập xác thực. |
| Brazil một đơn | 02:00–02:30 | Tạo đơn ngẫu nhiên, dự báo, xem phân loại và phần giải thích. |
| Brazil nhiều đơn | 02:30–02:50 | Tải CSV mẫu, dự báo, chọn một dòng và xuất kết quả. |
| Việt Nam | 02:50–03:50 | Điền mẫu, chọn tỉnh nhận, sửa phí VND, dự báo, xem OSRM, mở mục tra cứu hãng và đổi phí để dự báo lại. |
| Kết thúc | 03:50–04:00 | Tóm tắt ba chức năng và lời cảm ơn. |

Chuyên mục đánh giá đã được gỡ khỏi website theo yêu cầu trước. Đoạn Ablation dùng trực tiếp [biểu đồ đã lưu](../../../../results/ablation/figures/delta_ap.png), có chú thích nguồn và tập xác thực. Đoạn tra cứu chèn ảnh biểu phí GHTK từ hồ sơ TASK 19 lưu local để người xem đọc được mức phí và điều kiện. Video phân biệt tỷ lệ đơn được cảnh báo với kết quả giao hàng, và thời gian lái OSRM với thời gian giao hàng toàn trình. Phần Việt Nam trình bày kết quả mô phỏng từ mô hình huấn luyện trên dữ liệu Brazil, chưa có nhãn giao hàng Việt Nam để kiểm chứng.

## Kiểm tra bàn giao

MP4 định dạng H.264, 1920 × 1080, 16:9 và 30 FPS. Video dài 4 phút. Bản bàn giao dùng giọng `vi-VN-NamMinhNeural` của Edge TTS cho cả 19 đoạn, cao độ `+0Hz` và âm lượng `+0%`. Lời mở đầu xưng “em” và giới thiệu mục tiêu đề tài. Luồng hình ảnh được sao chép trực tiếp, gồm cả phụ đề đã có. [Edge TTS](https://github.com/rany2/edge-tts)

Sinh viên đã duyệt bản video dùng giọng Nam Minh và cho phép đồng bộ hồ sơ demo lên GitHub. MP4 và ảnh mở đầu được lưu local. Test vẫn ở trạng thái khóa. Hạng mục slide ở mốc riêng và chưa có tệp PowerPoint trong workspace để xác nhận hoàn tất.

[Kịch bản và mốc thao tác](demo_script.md) · [Phụ đề](demo_subtitles.srt) · [Manifest kiểm tra](demo_manifest.json)

## Tái lập

Để tái lập lời đọc, tổng hợp từng đoạn trong `demo_script.md` bằng `edge-tts==7.4.2` với cấu hình trong manifest. Căn từng đoạn theo mốc bắt đầu tương ứng và chèn khoảng nghỉ để đủ 240 giây. Dùng FFmpeg thay luồng âm thanh và sao chép luồng hình ảnh. Có thể chạy hai lệnh sau với `narration.wav` và video gốc để giữ hình ảnh và phụ đề đã có.

~~~powershell
python -m edge_tts --voice vi-VN-NamMinhNeural --pitch=+0Hz --volume=+0% --rate=+0% --file cue.txt --write-media cue.mp3
ffmpeg -i demo.mp4 -i narration.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 128k -movflags +faststart demo-with-voice.mp4
~~~

Nếu cần quay lại website, chạy ứng dụng local theo README và dùng `capture_demo.py --app-url http://127.0.0.1:8502`, sau đó chạy `render_demo.py` với lời đọc đã tạo.
