# Hướng dẫn sử dụng (Tiếng Việt)

**ApplyCrew**: bot săn việc gồm 3 "agent" chạy bằng Claude:
- **An**: đọc email thông báo việc làm từ **Duunitori** và **LinkedIn** trong Gmail, ghi vào file Excel và đánh dấu job **có yêu cầu tiếng Phần Lan hay không** (Yes / Nice to have / No / Unknown).
- **Rosie**: viết CV và cover letter riêng cho từng job (chuẩn ATS, 1 trang), chỉ dùng thông tin có trong CV cũ của bạn, không bịa.
- **Steve**: điều phối, kiểm tra lại CV và báo cáo.

Có 2 cách dùng. **Phần lớn mọi người nên chọn Cách B** (không cần code, không mất phí API).

## Cách B: Không cần code, không mất phí API (chạy trong Claude)

Claude làm hết: đọc email thông báo việc làm qua Gmail connector, làm theo
`claude-runbook/RUNBOOK.md`, rồi ghi file Excel và viết CV. Không cần cài gì, không cần API key.
Mỗi lần chạy chỉ tính vào giới hạn sử dụng của gói Claude bạn đang dùng, không tốn thêm tiền.

**Cần có:** gói Claude trả phí (Pro trở lên), một tài khoản Gmail, một tài khoản GitHub (miễn phí).

1. **Nhận thông báo việc làm về Gmail.** Trên LinkedIn: tìm công việc bạn muốn, bật *Job alert*. Trên
   Duunitori: lưu tìm kiếm và bật *Hakuvahti* (thông báo qua email). Dùng cùng một Gmail cho cả hai.
2. **Sao chép repo.** Đăng nhập GitHub, mở https://github.com/steveho996/ApplyCrew-Job-Hunt-Assistant-Agent-Team, bấm **Fork** (góc trên bên phải) → **Create fork**.
   Bạn đã có bản riêng của mình.
3. **Kết nối Claude với Gmail và GitHub.** Trên claude.ai vào **Settings → Connectors**, kết nối **Gmail**
   (đúng Gmail nhận thông báo). Sau đó kết nối GitHub tại https://claude.ai/connect-github.
4. **Tạo project.** Vào https://claude.ai/code, tạo project mới và thêm bản fork của bạn làm repository.
5. **Tải CV lên.** Kéo 2–5 CV và cover letter gần nhất (.docx hoặc .pdf) vào phần project files. CV càng
   chi tiết thì CV được viết lại càng tốt. Bot không bao giờ bịa thông tin không có trong CV của bạn.
6. **Để Claude tự cài đặt.** Dán tin nhắn này vào khung chat của project:

   > Set up this job bot for me. Read claude-runbook/RUNBOOK.md. Use my uploaded CVs to create
   > cv/cv_fixed_blocks.md and cv/personal_traits.md (show me both to check), and ask me for anything else
   > you need: my Gmail, which jobs I want (titles, junior or senior, cities) and my Finnish level.
   > Keep my personal files in the project files only, never commit them to GitHub. Then do a first run.

   (Bạn có thể viết bằng tiếng Việt, Claude vẫn hiểu.)
7. **Xem lần chạy đầu.** Claude sẽ báo các job tìm được, job nào cần tiếng Phần Lan, và mỗi job một thư mục
   gồm CV, cover letter và notes.md. Tải về từ project files. Muốn sửa gì thì nói bình thường ("summary
   ngắn hơn", "chỉ lấy job ở Helsinki").
8. **Đặt lịch tự chạy.** Gửi: *"Run RUNBOOK.md every 2 days at 8:00 and report here."* Từ đó job mới và CV
   mới sẽ tự xuất hiện.
9. **Nộp đơn.** Đọc lại CV một lần (notes.md ghi những gì cần kiểm tra), mở link nộp đơn trong file Excel
   và tự nộp.

Mẹo: nếu dùng app Claude trên máy tính, bạn có thể cho Claude lưu file Excel và thư mục CV thẳng vào một
thư mục trên máy.

## Cách A: Chạy trên máy tính (Python, cần API key, trả phí theo lượng dùng) (tốn phí API)

**1. Tải code**
```bash
git clone https://github.com/steveho996/ApplyCrew-Job-Hunt-Assistant-Agent-Team.git
cd ApplyCrew-Job-Hunt-Assistant-Agent-Team
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```
(Cần Python 3.10 trở lên.)

**2. Claude API key**: tạo key tại https://platform.claude.com/ (Settings → API keys). Copy file `.env.example` thành `.env`, dán key vào sau `ANTHROPIC_API_KEY=`.

**3. Cho bot đọc Gmail (chỉ đọc)**
1. Vào https://console.cloud.google.com/, tạo một project.
2. *APIs & Services → Library*: bật **Gmail API**.
3. *OAuth consent screen*: chọn **External**, thêm Gmail của bạn vào **Test users**.
4. *Credentials → Create credentials → OAuth client ID*, loại **Desktop app**. Tải file JSON, đổi tên thành `credentials.json`, để cạnh `main.py`.
5. Lần chạy đầu, trình duyệt mở ra: chọn đúng Gmail và bấm cho phép (nếu Google cảnh báo "app chưa xác minh" thì bấm *Continue*, vì đó là app của chính bạn).

**4. Điền thông tin của bạn vào `.env`**
- `AUTOBOT_GMAIL_ACCOUNT`: Gmail nhận thông báo việc làm
- `AUTOBOT_CV_LIBRARY`: thư mục chứa CV/cover letter cũ, chia theo thư mục con (vd: `Data`, `Marketing`, `Other`). Tên file nên có chữ "CV" hoặc "cover letter".
- `AUTOBOT_APPLICATIONS_DIR`: nơi bot tạo thư mục cho từng job
- `AUTOBOT_CANDIDATE_NAME`: tên bạn (dùng cho tên file)
- `AUTOBOT_CONTACT_LINES`: số điện thoại, email, LinkedIn (cách nhau bằng ` ; `)

**5. Thư mục `cv/`**
- Copy `cv_fixed_blocks.example.md` → `cv_fixed_blocks.md`: điền header, học vấn, chứng chỉ (những phần giữ nguyên trong mọi CV).
- Copy `personal_traits.example.md` → `personal_traits.md`: điền tính cách kèm bằng chứng (bot dùng 1 câu trong phần Summary).
- Sửa `tailor_instructions.md` nếu muốn đổi cách viết CV.

**6. Kiểm tra và chạy**
```bash
python -m pytest -q tests        # kiểm tra, không tốn phí API
python main.py run               # chạy cả quy trình
python main.py list --no-finnish --open    # xem job không cần tiếng Phần Lan
python main.py tailor <Job ID>   # viết CV cho 1 job
python main.py status <Job ID> --apply Applied
```
Kết quả: file `data/jobs.xlsx` và mỗi job một thư mục gồm CV, cover letter và `notes.md` (độ phù hợp, điểm thiếu, câu hỏi phỏng vấn).

Muốn chạy tự động mỗi sáng: dùng Task Scheduler (Windows) hoặc cron (macOS/Linux), xem README.

## Lưu ý
- (Cách A) Có thể dùng model rẻ hơn cho bước đọc email: `AUTOBOT_SCRAPER_MODEL=claude-haiku-5-5`.
- Bot chỉ có quyền **đọc** Gmail, không gửi/xóa mail.
- File cá nhân (`.env`, `credentials.json`, CV, Excel, `.docx`, `.pdf`) đã nằm trong `.gitignore`, không bị đẩy lên GitHub nếu bạn fork repo.
- Luôn đọc lại CV trước khi nộp; mục "verify" trong `notes.md` liệt kê những gì cần kiểm tra.
