# Báo cáo TASK 01 — Xác định bài toán nghiên cứu

- **Ngày thực hiện** 2026-12-09 (Asia/Saigon)
- **Nghiệm thu** PASS — APPROVED ngày 2026-12-09
- **Trạng thái cuối** CLOSED
- **Phạm vi** Thiết kế nghiên cứu, quản lý rủi ro và đối chiếu yêu cầu. Các bước khảo sát dữ liệu, thực nghiệm và triển khai Streamlit thuộc các TASK đã phân công.

## 1. Kết quả TASK 01.1–01.12

| Mục | Kết quả và nơi kiểm tra |
| --- | --- |
| 01.1 — Trạng thái dự án | Xác nhận TASK 00 CLOSED. Working tree sạch lúc bắt đầu. HEAD local, ref theo dõi và `main` trên GitHub cùng SHA `dc2611e8fdfdfbce04d421cbbfff4482c3f0b8d4`. Python 3.12.10 x64 trong `.venv` độc lập, `pip check` đạt. Đã đọc lại các tài liệu quản lý được chỉ định và hai tệp căn cứ. |
| 01.2 — Đối chiếu đề bài | Đọc trực tiếp bản đăng ký DOCX và hình căn cứ PNG lưu local. Phân loại yêu cầu bắt buộc, gợi ý, tùy chọn và yêu cầu dự án. Ghi rõ ba điều chỉnh đã duyệt gồm Decision Tree, Streamlit và Ablation/What-if/Sensitivity. [Ma trận yêu cầu](../../requirements_traceability.md) |
| 01.3 — Bối cảnh | Làm rõ ảnh hưởng tiềm năng của giao trễ, vai trò của phân tích sau giao và việc xếp hạng nguy cơ lúc tạo đơn. [Đặc tả nghiên cứu](../../research_design.md) |
| 01.4 — Mục tiêu | Một mục tiêu tổng quát và chín mục tiêu cụ thể gắn TASK, câu hỏi/tiêu chí và sản phẩm. [Đặc tả nghiên cứu](../../research_design.md) |
| 01.5 — Câu hỏi | Sinh viên đã duyệt bảy RQ với dữ liệu cần, cách trả lời, chỉ số, TASK và sản phẩm. Câu hỏi về khả năng dự báo và đối chiếu các mô hình dùng chung RQ-04. [Đặc tả nghiên cứu](../../research_design.md) |
| 01.6 — Đối tượng, phạm vi | Xác định đơn Olist ở cấp `order_id`, sáu bảng dự kiến, phân loại giao trễ. Khoảng thời gian, vùng và quần thể đủ điều kiện chờ khảo sát. [Đặc tả nghiên cứu](../../research_design.md) |
| 01.7 — Đặc tả dự báo | Ghi `is_delayed`, cutoff `order_purchase_timestamp`, xác suất và nhãn theo ngưỡng. Bảng đủ bảy đặc trưng dự kiến, provenance, kiểu, availability, leakage và việc cần xác minh tại TASK 02–05. [Đặc tả nghiên cứu](../../research_design.md) |
| 01.8 — Giá trị ứng dụng | Ánh xạ kết quả dự kiến cho vận hành, logistics, CSKH/CX, quản lý và phân tích dữ liệu. Phạm vi Streamlit là minh họa nghiên cứu và inference. [Đặc tả nghiên cứu](../../research_design.md) |
| 01.9 — Tiêu chí thành công | Sinh viên đã duyệt mười nhóm tiêu chí có bằng chứng và TASK chịu trách nhiệm. Giữ AP chính theo DEC-008. TASK 06 chốt tiêu chí định lượng lựa chọn mô hình. [Đặc tả nghiên cứu](../../research_design.md) |
| 01.10 — Rủi ro | Có 17 rủi ro, mỗi mục có tác động, kế hoạch kiểm soát, TASK và trạng thái. Các rủi ro đều còn mở. [Danh mục rủi ro](../../risk_register.md) |
| 01.11 — Truy vết yêu cầu | Có 36 mục truy vết với nguồn, mức độ, TASK, minh chứng dự kiến và trạng thái. Đối chiếu đủ chín nhóm trọng số trong H7. [Ma trận yêu cầu](../../requirements_traceability.md) |
| 01.12 — Kiểm tra nhất quán | Soát mốc dự báo và target trong README/MASTER CONTEXT, quan hệ câu hỏi–mục tiêu–minh chứng, phạm vi 20 TASK và 26 quyết định LOCKED. Xóa hàm ý đã chốt phép so sánh timestamp trong MASTER CONTEXT để khớp DEC-022. |

## 2. Mục tiêu, câu hỏi, phạm vi và đặc tả

**Mục tiêu cụ thể M01–M09.** Mô tả thực trạng, khảo sát yếu tố liên quan, đánh giá tín hiệu dự báo lúc tạo đơn, so sánh mô hình và tuning, phân tích lỗi/độ nhạy, giải thích kết quả, thí nghiệm tự thiết kế, minh họa Streamlit và bảo đảm tái lập. [Bảng mục tiêu và sản phẩm](../../research_design.md#2-mục-tiêu-và-sản-phẩm)

| Câu hỏi đã duyệt | Trọng tâm |
| --- | --- |
| RQ-01 | Tỷ lệ và phân bố giao trễ theo giai đoạn, khu vực |
| RQ-02 | Liên hệ giữa giờ/ngày tạo đơn và giao trễ |
| RQ-03 | Liên hệ giữa đặc điểm vận chuyển, hàng hóa và giao trễ |
| RQ-04 | Mức dự báo lúc tạo đơn và so sánh bốn mô hình với Majority Class |
| RQ-05 | So sánh tuning, class weight và sự đánh đổi theo threshold |
| RQ-06 | Đóng góp nhóm đặc trưng qua Ablation và phản ứng của mô hình với kịch bản What-if |
| RQ-07 | Cảnh báo nhầm, bỏ sót, giải thích và giới hạn dự báo |

**Phạm vi.** Olist, một dòng phân tích cho mỗi `order_id`, sáu bảng dự kiến. Dữ liệu quan sát dùng cho mô tả và dự báo giao trễ. Khả năng đại diện cho nền tảng và thời kỳ khác chưa được kiểm chứng.

**Đặc tả.** Phân loại nhị phân `is_delayed` tại `order_purchase_timestamp`, đầu ra xác suất và nhãn theo ngưỡng. So sánh theo ngày lịch hoặc timestamp phải khảo sát tại TASK 04. Dùng thông tin đủ điều kiện ở cutoff. Giao thức đã duyệt gồm split thời gian 70/15/15, Time-series CV trên Train và AP chính. Chọn mô hình/ngưỡng trên Validation, giữ Test khóa đến khi chốt. [Đặc tả đầy đủ](../../research_design.md)

## 3. Rủi ro và mức đáp ứng yêu cầu

- **RISK-001–005.** Leakage, thời điểm nhãn sẵn có, thời điểm feature sẵn có, mất cân bằng và sai lệch chọn mẫu do điều kiện nhãn.
- **RISK-006–010.** Missing, outlier, cardinality ghép bảng, sai số tọa độ/khoảng cách và đơn nhiều người bán.
- **RISK-011–017.** Biến động theo thời gian, giới hạn tổng quát, giới hạn nhân quả, tài nguyên máy cá nhân, tái lập, quy định AI và độ nhạy của quy tắc gán nhãn. [Danh mục rủi ro và kiểm soát](../../risk_register.md)

Ma trận phân biệt 36 yêu cầu và minh chứng đã có ở mức đặc tả với công việc cần thực hiện về sau. Cấu hình phân loại là gợi ý trong hình và đã thành quyết định dự án. Ứng dụng là tùy chọn trong hình và bắt buộc theo phạm vi Streamlit đã duyệt. Ít nhất một thí nghiệm do sinh viên thiết kế, hai nhật ký và hai câu hỏi vấn đáp cá nhân là yêu cầu của hình. Hình xếp video demo là tùy chọn trong đề bài. Video demo là sản phẩm bắt buộc của dự án theo DEC-029, thực hiện tại TASK 19. [Ma trận yêu cầu và trọng số](../../requirements_traceability.md)

## 4. Tệp tạo mới hoặc chỉnh sửa

| Thay đổi | Tệp |
| --- | --- |
| Tạo mới | [research_design.md](../../research_design.md), [risk_register.md](../../risk_register.md), [requirements_traceability.md](../../requirements_traceability.md), báo cáo này (di chuyển bản hiện có vào `task_01/`). |
| Cập nhật tiến độ, quyết định và quy định video demo | [README.md](../../../README.md), [MASTER_CONTEXT.md](../../MASTER_CONTEXT.md), [TASK_ROADMAP.md](../../TASK_ROADMAP.md), [DECISION_LOG.md](../../decisions/DECISION_LOG.md) |
| Cập nhật nhật ký | [ai_use_log.md](../../ai_use_log.md), [contribution_log.md](../../contribution_log.md) |
| Xóa | 0 tệp. Bản báo cáo đã được di chuyển từ `docs/task_reports/TASK_01_REPORT.md` sang thư mục TASK, không tạo bản trùng lặp. |

## 5. Bằng chứng kiểm tra và trạng thái Git

| Kiểm tra | Kết quả |
| --- | --- |
| Git lúc bắt đầu | `git rev-parse HEAD`, ref theo dõi và `git ls-remote origin refs/heads/main` cùng SHA đóng TASK 00. Không có thay đổi chưa commit trước TASK 01. |
| Môi trường | Python 3.12.10 x64. `sys.prefix` khác `sys.base_prefix`, user-site tắt. `pip check` báo `No broken requirements found.` |
| Nguồn | Đọc nội dung DOCX trực tiếp và đọc hình PNG ngay trong workspace. SHA-256 của hai tệp khớp giá trị đã ghi tại TASK 00, cả hai tiếp tục được Git bỏ qua. |
| Kiểm tra tài liệu | Đủ M01–M09, RQ-01–07, S01–S10, 7 đặc trưng, RISK-001–017, REQ-001–036 và 9 trọng số với tổng 100%. Đã xác thực 61 liên kết Markdown cục bộ trong các tệp thêm/sửa, kể cả liên kết đến đề mục. Trạng thái yêu cầu tương lai, thuật ngữ và phạm vi đã được đối chiếu. |
| Nội dung thay đổi | Hồ sơ trước nghiệm thu có 4 tệp Markdown mới và 4 tệp cập nhật. Khi đóng TASK, đồng bộ thêm Decision Log và TASK ROADMAP theo phê duyệt, tổng cộng 10 tệp Markdown chuẩn bị commit. |
| Git trước đồng bộ | Nhánh `main` ở commit đóng TASK 00. Xác minh độc lập GitHub `main` vẫn cùng SHA trước khi đóng TASK 01. |

## 6. Hạn chế và vấn đề còn mở

- Chưa khảo sát Olist nên thời gian, khu vực, cỡ mẫu, tỷ lệ trễ và độ phủ nhãn chưa có giá trị chính thức. TASK 02–04 cung cấp số liệu và dữ liệu làm căn cứ.
- Bản đăng ký diễn đạt phép so sánh hai mốc trực tiếp. Để nhất quán với DEC-022, đặc tả chỉ ghi ý nghĩa lớp và giữ cách xử lý đơn giao cùng ngày ở trạng thái chờ TASK 04.
- Bản đăng ký mô tả tuning trên Validation. Dự án áp dụng Time-series CV trên Train theo DEC-007. TASK 06 cụ thể hóa đánh giá, lựa chọn mô hình và thứ tự thực hiện các phân tích có thể ảnh hưởng đến quyết định trước khi mở Test.
- Thông tin thời điểm phí vận chuyển, dữ liệu địa lý và thuộc tính danh mục có sẵn cần được chứng minh. Nghiên cứu hiện tại chưa có bằng chứng hiệu quả thực tế ngoài Olist.

## 7. Nghiệm thu và quyết định đã cập nhật

| Mã | Trạng thái | Nội dung |
| --- | --- | --- |
| DEC-027 | LOCKED | Phê duyệt RQ-01–RQ-07 và M01–M09, giữ ánh xạ trong đặc tả đã nghiệm thu. |
| DEC-028 | LOCKED | Phê duyệt S01–S10. AP là chỉ số chính. Báo tổng số đơn, số đơn trễ, mẫu số, độ phủ nhãn và chênh lệch AP so với Baseline. Ghi cả kết quả không cải thiện. Tiêu chí định lượng chốt tại TASK 06. |
| DEC-029 | LOCKED | W17. Video demo là sản phẩm bắt buộc của dự án tại TASK 19 cùng slide PowerPoint, kịch bản thuyết trình và chuẩn bị vấn đáp cá nhân. Thời lượng, kịch bản chi tiết và phương pháp quay chờ TASK 19. |

Tổng cộng **29 quyết định LOCKED**. Quyết định mới bắt đầu từ DEC-030. [Decision Log](../../decisions/DECISION_LOG.md)

| Mã | Nội dung | TASK xử lý | Trạng thái |
| --- | --- | --- | --- |
| W09 | Gán nhãn theo ngày lịch hoặc timestamp | TASK 04 | DEFERRED |
| W10 | Feature Set chính thức | TASK 05 | DEFERRED |
| W11 | Khoảng cách và đơn hàng nhiều người bán | TASK 02–05 | DEFERRED |
| W12 | Label Availability | TASK 06 | DEFERRED |
| W13 | Tiêu chí lựa chọn mô hình | TASK 06 | DEFERRED |
| W14 | Thứ tự thực nghiệm và khóa Test | TASK 06 | DEFERRED |
| W15 | Thiết kế thí nghiệm tự thiết kế | TASK 13, theo giao thức TASK 06 | DEFERRED |
| W16 | Thiết kế giao diện Streamlit | TASK 16 | DEFERRED |

Các thực nghiệm có thể ảnh hưởng đến lựa chọn mô hình phải hoàn thành trên dữ liệu phát triển trước khi mở Test. TASK 06 quy định thứ tự thực hiện.

## 8. Dọn dẹp và kiểm thử trước staging

Đã quét workspace, gồm các khu vực Python runtime, `.venv`, Git, cấu hình, tài liệu và bản sao tài liệu căn cứ. Phát hiện **0 tệp rác cần xóa** và **0 byte cần giải phóng**. Runtime, môi trường, cấu hình, nhật ký và hai tài liệu căn cứ được bảo vệ. Báo cáo hiện có được chuyển vào `docs/task_reports/task_01/` theo quy ước đóng TASK và các liên kết đã được cập nhật.

**Kiểm thử sau cleanup: PASS.** Python 3.12.10 x64 chạy trong môi trường độc lập và `pip check` báo không có phụ thuộc lỗi. Xác minh đủ 29 quyết định LOCKED, 8 mục W09–W16 DEFERRED, 20 TASK/7 giai đoạn, 7 RQ, 9 mục tiêu, 10 tiêu chí, 17 rủi ro và 36 yêu cầu. Đã kiểm tra 71 liên kết Markdown cục bộ, quy định video demo bắt buộc và SHA-256 của hai tài liệu căn cứ. Cả hai tài liệu được Git bỏ qua. Danh mục công khai chỉ gồm 10 tệp Markdown đã soát nội dung, bao gồm rà mẫu thông tin nhạy cảm và kiểm tra phạm vi dữ liệu, mô hình, kết quả thực nghiệm.

## 9. Đồng bộ GitHub và đóng TASK 01

| Hạng mục | Kết quả |
| --- | --- |
| Nhánh và remote | `main` theo dõi `origin/main`. Remote `origin` trỏ đến `https://github.com/ThanhHang2503/olist-delivery-delay-prediction.git`. |
| Commit tài liệu | `docs(task-01): finalize research design and requirements` |
| SHA commit tài liệu | `de35b4668d43aff50b3d42646c9f554e23842d64` |
| Kết quả push commit tài liệu | Push thành công lên `origin/main`. HEAD local, ref theo dõi và GitHub `refs/heads/main` đều trả cùng SHA. |
| Working tree sau push commit tài liệu | Sạch. `git status --short --branch` chỉ trả `## main...origin/main`. |
| Commit báo cáo đóng | `docs(task-01): record closure verification`, cập nhật riêng báo cáo này. SHA cuối được xác minh sau khi push và ghi trong bản bàn giao. |

Đối chiếu SHA đầu nhánh và working tree bằng `git rev-parse HEAD`, `git ls-remote origin refs/heads/main` và `git status --short --branch`. TASK 02 chờ chỉ thị riêng.
