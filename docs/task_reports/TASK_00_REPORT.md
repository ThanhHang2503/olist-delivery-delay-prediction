# Báo cáo TASK 00 — Khởi tạo dự án và thiết lập môi trường

- **Ngày kiểm tra** 2026-12-09 (Asia/Saigon)
- **Kết quả kỹ thuật** PASS — APPROVED ngày 2026-12-09
- **Trạng thái cuối** CLOSED
- **Workspace** `D:\olist-delivery-delay-prediction`

## Mục tiêu và phạm vi

Khởi tạo nền tảng Python độc lập trên Windows, cấu trúc Git tối thiểu và các tài liệu quản lý cho 20 TASK. Phạm vi gồm môi trường, Git, các nhật ký, lộ trình và bản sao tài liệu căn cứ. Công việc dữ liệu, mô hình, giao diện, sản phẩm cuối kỳ và TASK 01 nằm ngoài phạm vi đợt này.

## Kết quả theo công việc

| Mục | Kết quả và bằng chứng |
| --- | --- |
| 00.1 — Workspace độc lập | Repo ban đầu chỉ có `.git`. Workspace và `origin` đúng tên dự án. API GitHub xác nhận đúng chủ sở hữu, Public, nhánh mặc định `main`, dung lượng khai báo bằng 0. `git ls-remote --symref origin HEAD 'refs/heads/*'` trả mã 0 và 0 ref. |
| 00.2 — Python | Xác nhận Python 3.12.0rc3 tồn tại từ trước. Thiết lập bản phát hành ổn định **3.12.10 x64** từ gói NuGet được tài liệu Python chỉ dẫn. Chữ ký Authenticode của `python.exe` hợp lệ, chủ thể Python Software Foundation. Chạy lại 3.12.0rc3 thành công sau thiết lập. |
| 00.3 — Môi trường ảo | Tạo `.venv` bằng `venv` của bản 3.12.10. Kích hoạt bằng PowerShell và xác minh lệnh `python` trỏ đúng interpreter. `sys.prefix` khác `sys.base_prefix`, `include-system-site-packages = false`, user-site tắt. `pip` là 25.0.1 trong `.venv`, `pip check` thành công. Cấu hình VS Code trỏ tới interpreter bằng đường dẫn tương đối. |
| 00.4 — Cấu trúc | Tạo `.vscode/` và các thư mục con có tệp thật trong `docs/`. Hai thư mục runtime do quá trình thiết lập tạo và được Git bỏ qua. |
| 00.5 — README | [README](../../README.md) có thông tin đề tài, sinh viên, Olist, mốc dự báo, mô hình, công nghệ, lộ trình và hướng dẫn PowerShell. |
| 00.6 — Git ignore | Kiểm tra bằng `git check-ignore --no-index`. Runtime, venv, cache, secrets, dữ liệu thô và model nhị phân có quy tắc loại trừ. Kết quả CSV, PNG và notebook thông thường vẫn hiện diện với Git. |
| 00.7 — Decision Log | [Decision Log](../decisions/DECISION_LOG.md) có 26 mã theo đúng thứ tự, trạng thái LOCKED, ngày, lý do, nguồn phê duyệt và TASK liên quan. |
| 00.8 — AI Use Log | [AI Use Log](../ai_use_log.md) có bản ghi PRE-00, TASK 00, công cụ, phép kiểm chứng và trạng thái xác nhận của sinh viên. |
| 00.9 — Contribution Log | [Contribution Log](../contribution_log.md) ghi phần phê duyệt của sinh viên và phần hỗ trợ của Codex. |
| 00.10 — MASTER CONTEXT và lộ trình | [MASTER CONTEXT](../MASTER_CONTEXT.md) đã tích hợp các quyết định và quy trình đóng TASK. [TASK ROADMAP](../TASK_ROADMAP.md) có TASK 00–19 theo thứ tự, trong 7 giai đoạn. TASK 18 có DOCX/PDF. TASK 19 có PPTX, video demo, kịch bản và vấn đáp. |
| 00.11 — Tài liệu căn cứ | Hai bản sao tại `docs/references/` có SHA-256 khớp nguồn. [Danh mục tài liệu](../references/README.md) giải thích chính sách lưu cục bộ. |
| 00.12 — Kiểm tra nghiệm thu | Kiểm tra phiên bản, kích hoạt, tính độc lập, Git, số quyết định, số TASK, tệp, liên kết nội bộ, mẫu thông tin nhạy cảm và hash của hai bản sao. Xem checklist bên dưới. |

## Các quyết định áp dụng

- Ghi DEC-001 đến DEC-026 từ chỉ thị TASK 00 do sinh viên duyệt. Mốc dự báo là `order_purchase_timestamp`. TASK 04 khảo sát cách so sánh ngày lịch hoặc timestamp trước khi đóng quy tắc gán nhãn.
- Áp dụng cấu trúc tối thiểu và Python 3.12.x x64 bản ổn định. Dùng bản phân phối riêng trong workspace để tránh thay đổi PATH, launcher hoặc môi trường các dự án khác. Cả `.python-runtime/` và `.venv/` đều nằm ngoài nội dung dự kiến commit.
- Cấu hình dự án dùng Majority Class và bốn mô hình đã chốt, AP là chỉ số chính, chia theo thời gian 70/15/15 và Time-series CV. Các quyết định về giao thức chi tiết chờ TASK liên quan.
- Decision Log dùng định danh của dự án mới. Nội dung được tạo từ MASTER CONTEXT, chỉ thị TASK 00 và hai tài liệu căn cứ. Không có mã nguồn, dữ liệu, mô hình, metrics hay quyết định từ repo cũ trong tập tệp khởi tạo.

## Môi trường và tính tương thích

| Thành phần | Giá trị quan sát |
| --- | --- |
| Hệ điều hành | Windows x64, build 26300 |
| Python gốc | CPython 3.12.10, release level `final`, 64-bit |
| Interpreter gốc | `D:\olist-delivery-delay-prediction\.python-runtime\python.3.12.10\tools\python.exe` |
| Interpreter venv | `D:\olist-delivery-delay-prediction\.venv\Scripts\python.exe` |
| pip | 25.0.1. `pip list --format=freeze` chỉ liệt kê pip. |
| Kiểm tra phụ thuộc hiện có | `pip check` trả `No broken requirements found.` |
| Nguồn gói runtime | [NuGet Python 3.12.10](https://www.nuget.org/packages/python/3.12.10) · [Hướng dẫn chính thức](https://docs.python.org/3.12/using/windows.html#the-nuget-org-packages) |
| SHA-256 gói đã tải | `0EB85C2DFCCCCF1B17352DE4C397F69194035B7D37149EACC16F1147D93DE3B8` |

Đã đối chiếu metadata phát hành của các thư viện lõi. NumPy, Pandas và scikit-learn có wheel cho CPython 3.12 Windows x64. LightGBM cung cấp wheel Windows x64 và ghi hỗ trợ Python 3.12. Streamlit ghi hỗ trợ Python 3.12. Đây là kiểm tra khả năng hỗ trợ theo metadata. Việc cài đồng thời, import và chạy pipeline sẽ được kiểm thử tại các TASK sử dụng thư viện. [NumPy](https://pypi.org/project/numpy/#files) · [Pandas](https://pypi.org/project/pandas/#files) · [scikit-learn](https://pypi.org/project/scikit-learn/#files) · [LightGBM](https://pypi.org/project/lightgbm/#files) · [Streamlit](https://pypi.org/project/streamlit/)

## Cấu trúc thực tế và danh sách tệp mới

```text
olist-delivery-delay-prediction/
├── .git/                              (có từ trước)
├── .gitignore
├── .python-runtime/                   (Git bỏ qua)
├── .venv/                             (Git bỏ qua)
├── .vscode/
│   └── settings.json
├── README.md
└── docs/
    ├── MASTER_CONTEXT.md
    ├── TASK_ROADMAP.md
    ├── ai_use_log.md
    ├── contribution_log.md
    ├── decisions/
    │   └── DECISION_LOG.md
    ├── references/
    │   ├── README.md
    │   ├── DangKyDeTai.docx            (Git bỏ qua)
    │   └── Vietnamese Data Analysis Project.png  (Git bỏ qua)
    └── task_reports/
        └── TASK_00_REPORT.md
```

Tạo 10 tệp dự kiến quản lý bằng Git, hai bản sao tài liệu lưu cục bộ và các tệp do Python sinh trong runtime/venv. Repo ban đầu chỉ có `.git` và không có tệp dự án cần sửa.

## Bằng chứng tài liệu căn cứ

| Bản sao | SHA-256 khớp bản nguồn | Rà soát trước công khai |
| --- | --- | --- |
| `DangKyDeTai.docx` | `01992CA6264C3B3CE46076C624280037705FA26D5C4783D15D5AB1EF563EE1B7` | Có MSSV đầy đủ. Bản sao được giữ cục bộ. Các tài liệu dự kiến commit ghi tên sinh viên và dẫn về bản đăng ký cho MSSV. |
| `Vietnamese Data Analysis Project.png` | `0F5FD494F4A1694FE0DA7E5BBDAE88142505586DDF13E29041F015929C12D32F` | Khối metadata `caBX` chứa C2PA, định danh OpenAI và giá trị `trainedAlgorithmicMedia`. Sinh viên xác nhận giữ bản sao cục bộ. |

## Checklist nghiệm thu kỹ thuật

| Tiêu chí | Kết quả |
| --- | --- |
| Workspace, nhánh local và remote | Đúng workspace và `origin`. `HEAD` trỏ tới `main`. GitHub xác nhận Public và `default_branch = main`. Chưa có commit ở hai phía. |
| Python 3.12 bản ổn định, 64-bit | PASS. `sys.version_info.releaselevel = final`, độ rộng con trỏ 64 bit. Chữ ký runtime hợp lệ. |
| `.venv` và PowerShell | PASS. Kích hoạt đúng interpreter, prefix tách khỏi runtime, không dùng system site-packages hoặc user site. |
| Python và pip | PASS. Python 3.12.10, pip 25.0.1, `pip check` mã 0. |
| `.gitignore` | PASS. `git check-ignore` xác nhận 19 đường dẫn cần bỏ qua và 8 đường dẫn cần giữ, gồm CSV/PNG/IPYNB nghiên cứu. |
| README, AI Use Log, Contribution Log, MASTER CONTEXT | PASS. Các tệp tồn tại và phép kiểm tra toàn bộ tài liệu xác nhận 26 liên kết tệp nội bộ hợp lệ. |
| Decision Log | PASS. Đúng 26 dòng DEC-001–DEC-026 theo thứ tự, cả 26 dòng LOCKED. |
| TASK ROADMAP | PASS. Đúng 20 TASK 00–19 theo thứ tự, 7 giai đoạn. |
| Tài liệu căn cứ | PASS. Hai bản sao giữ nguyên và SHA-256 khớp với nguồn. |
| Tập tệp dự kiến commit | PASS. Tập tệp đúng danh mục, không có MSSV đầy đủ hay mẫu bí mật phổ biến được phát hiện khi rà soát. |
| Tệp rác, kế thừa dự án cũ | PASS. Phạm vi Git chỉ có các tệp khởi tạo liệt kê ở trên. Dữ liệu, mô hình và kết quả cũ nằm ngoài dự án mới. |

## Dọn dẹp sau nghiệm thu

Sinh viên nghiệm thu `PASS — APPROVED` và cho phép thực hiện DEC-016 đến DEC-019. Đã quét toàn bộ workspace, phân biệt tài liệu, cấu hình và nhật ký dự kiến commit với runtime, môi trường ảo, cache và bản sao tài liệu cục bộ.

- Xóa **411** tệp bytecode của pip khớp `.venv/Lib/site-packages/pip/**/__pycache__/*.pyc`, tổng cộng **5.326.436 byte** theo kích thước tệp, và **51** thư mục `__pycache__` rỗng tương ứng.
- Giữ 10 tệp dự án trong danh mục dưới đây, bản phân phối Python, `.venv`, mã nguồn pip và cả hai tài liệu căn cứ. Không phát hiện tệp dự án dư thừa cần xóa.
- Kiểm thử lại **PASS**. Python 3.12.10 x64 hoạt động trong `.venv` độc lập, `pip check` không báo lỗi. Kiểm tra 19 đường dẫn bị Git bỏ qua và 8 đường dẫn được giữ, hai hash tham chiếu, 26 mã LOCKED, 20 TASK, 7 giai đoạn, hai nhật ký, liên kết nội bộ và các mẫu bí mật trong tệp dự kiến công khai.

### Danh mục tệp của commit khởi tạo

1. `.gitignore`
2. `.vscode/settings.json`
3. `README.md`
4. `docs/MASTER_CONTEXT.md`
5. `docs/TASK_ROADMAP.md`
6. `docs/ai_use_log.md`
7. `docs/contribution_log.md`
8. `docs/decisions/DECISION_LOG.md`
9. `docs/references/README.md`
10. `docs/task_reports/TASK_00_REPORT.md`

## Commit, push và đóng TASK 00

| Hạng mục | Kết quả |
| --- | --- |
| Nhánh và remote | `main` theo dõi `origin/main`. Remote `origin` trỏ tới `https://github.com/ThanhHang2503/olist-delivery-delay-prediction.git`. |
| Commit khởi tạo | `chore(task-00): initialize project environment and documentation` |
| SHA commit khởi tạo | `e775f0a95c1bea21b3983b6c307602750b9e936b` |
| Xác minh push | Lệnh push tạo nhánh `main` trên GitHub. `git rev-parse HEAD` và `git ls-remote origin refs/heads/main` trả cùng SHA của commit khởi tạo. |
| Working tree sau push commit khởi tạo | `git status --short --branch` chỉ trả `## main...origin/main`, working tree sạch. |
| Commit đóng TASK | `docs(task-00): record closure verification` cập nhật riêng báo cáo này. SHA của commit đóng xuất hiện trong lịch sử Git và bản bàn giao cuối. |

Đối chiếu lại đầu nhánh và trạng thái repo sau khi đồng bộ báo cáo:

```powershell
git rev-parse HEAD
git ls-remote origin refs/heads/main
git status --short --branch
```

TASK 00 đã được nghiệm thu, dọn dẹp, kiểm thử lại và đồng bộ lên GitHub. TASK 01 chờ chỉ thị riêng.
