# Hướng dẫn sử dụng (Tiếng Việt)

**ApplyCrew**: bot săn việc gồm 3 "agent" chạy bằng Claude:
- **An**: đọc email thông báo việc làm từ **Duunitori** và **LinkedIn** trong Gmail, ghi vào file Excel và đánh dấu job **có yêu cầu tiếng Phần Lan hay không** (Yes / Nice to have / No / Unknown).
- **Rosie**: viết CV và cover letter riêng cho từng job (chuẩn ATS, 1 trang), chỉ dùng thông tin có trong CV cũ của bạn, không bịa.
- **Steve**: điều phối, kiểm tra lại CV và báo cáo.

Có 2 cách dùng. (cách 2 không tốn phí API)

## Cách A: Chạy trên máy tính (Python) (tốn phí API)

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

## Cách B: Không cần code, chạy trong Claude. (cách này không tốn phí API)

1. Trong Claude, kết nối **Gmail connector** với Gmail nhận thông báo việc làm.
2. Mở `claude-runbook/RUNBOOK.md`, điền phần "Fill in first" (Gmail, thư mục CV, file tracker).
3. Đưa file đó vào một Claude project và đặt lịch: "Follow RUNBOOK.md" mỗi 2 ngày.

## Lưu ý
- Có thể dùng model rẻ hơn cho bước đọc email: `AUTOBOT_SCRAPER_MODEL=claude-haiku-5-5`.
- Bot chỉ có quyền **đọc** Gmail, không gửi/xóa mail.
- File cá nhân (`.env`, `credentials.json`, CV, Excel, `.docx`, `.pdf`) đã nằm trong `.gitignore`, không bị đẩy lên GitHub nếu bạn fork repo.
- Luôn đọc lại CV trước khi nộp; mục "verify" trong `notes.md` liệt kê những gì cần kiểm tra.
