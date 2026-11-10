# CVMatch

Website đánh giá mức độ phù hợp giữa CV và JD, gợi ý chỉnh sửa CV, kèm chatbot hỏi đáp về việc làm, CV và JD.

## Cấu trúc thư mục

```
CVMatch/
├── backend/                 # FastAPI (Python)
│   ├── app/
│   │   ├── main.py          # Entry point
│   │   ├── core/            # Cấu hình, bảo mật
│   │   ├── api/routes/      # Endpoints: health, analyze, chat
│   │   ├── schemas/         # Pydantic: CV, JD, Analysis, Chat
│   │   ├── pipeline/        # Điều phối pipeline phân tích
│   │   ├── services/
│   │   │   ├── parsing/     # ① Trích xuất text từ PDF/DOCX/ảnh
│   │   │   ├── structuring/ # ②③ Cấu trúc hoá CV & JD bằng LLM
│   │   │   ├── matching/    # ④ Chuẩn hoá kỹ năng, embedding, rubric
│   │   │   ├── suggestion/  # ⑤ Gap analysis & gợi ý chỉnh sửa
│   │   │   ├── chatbot/     # Intent, RAG, chat service
│   │   │   └── llm/         # Wrapper gọi LLM & embedding
│   │   ├── prompts/         # Prompt templates
│   │   ├── db/              # Models & session
│   │   └── workers/         # Background tasks
│   ├── knowledge_base/      # Tài liệu cho RAG chatbot
│   ├── tests/
│   └── requirements.txt
├── frontend/                # Next.js + Tailwind
│   └── src/
│       ├── app/             # Pages (App Router)
│       ├── components/      # UI components
│       ├── lib/             # API client, utils
│       └── types/           # TypeScript types
├── docs/
│   ├── PIPELINE.md          # Mô tả pipeline chi tiết
│   ├── DEPLOY.md            # Hướng dẫn đưa lên mạng (VPS + Docker + Caddy)
│   ├── rubric.md            # Rubric chấm điểm
│   └── samples/             # Bộ CV–JD mẫu để test
├── docker-compose.yml       # Chạy thật: Caddy (HTTPS) + backend + frontend
├── Caddyfile                # Reverse proxy: /api → backend, còn lại → frontend
├── .env.production.example  # Cấu hình chạy thật (chép thành .env)
└── .env.example             # Cấu hình dev (chép vào backend/.env)
```

Xem chi tiết pipeline tại [docs/PIPELINE.md](docs/PIPELINE.md).

## Chạy backend (dev)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

### API key cho các chức năng AI
Tạo file `backend/.env` (mẫu đầy đủ: [.env.example](.env.example)) với **ít nhất một** dòng:
- **Groq** (miễn phí, không cần thẻ, nhanh): `GROQ_API_KEY=gsk_...`, tạo key ở https://console.groq.com → *API Keys*. Gói miễn phí: 1.000 lượt/ngày và 8.000 token/phút mỗi model; backend tự chờ khi chạm giới hạn mỗi phút. Model Groq không đọc ảnh.
- **Google Gemini** (có gói miễn phí, đọc được ảnh): `GEMINI_API_KEY=...`, tạo key ở https://aistudio.google.com → *Get API key*. Gói Google AI Pro **không** kèm API. Gói miễn phí chỉ 20 lượt/ngày mỗi model.
- **Anthropic Claude** (trả phí): `ANTHROPIC_API_KEY=sk-ant-...`

`LLM_PROVIDER=auto` (mặc định) chọn theo key có sẵn: Claude → Groq → Gemini. Khi dùng Groq mà có thêm `GEMINI_API_KEY`, CV dạng ảnh/scan được đọc bằng Gemini. Đặt `LLM_PROVIDER=groq|gemini|claude` để chọn cố định.

Ở các gói miễn phí, nhà cung cấp có thể dùng nội dung gửi lên để cải thiện sản phẩm: chỉ thử với CV mẫu hoặc CV của chính bạn.

Chạy test: `pytest` (trong thư mục `backend`). Test không bao giờ gọi API thật.

Kiểm tra chất lượng với AI thật (cần API key; với Gemini miễn phí có thể gặp giới hạn số lượt/phút):
- `python scripts/run_samples.py`: chạy 6 cặp CV–JD mẫu trong [docs/samples](docs/samples/cases.json) (phân tích, gợi ý, xếp hạng), so với kết quả kỳ vọng và ghi báo cáo vào `docs/samples/results/`.
- `python scripts/mcp_eval.py`: chạy 10 câu đánh giá MCP server (xem [docs/MCP.md](docs/MCP.md#đánh-giá-evaluation)).

## Chạy frontend (dev)

```bash
cd frontend
npm install
npm run dev
```

Mở http://localhost:3000/analyze

## Tiến độ
- [x] Mục 1 — Nhập dữ liệu: upload PDF/DOCX/ảnh, dán CV, dán JD, lấy JD từ link, xem trước & sửa
- [x] Mục 2 — Phân tích & chấm điểm (2.1–2.6, 2.8). LLM phân loại từng yêu cầu + trích bằng chứng; code xác minh trích dẫn và tính điểm
- [x] 2.7 — Kiểm tra bố cục ATS: khi đọc file phát hiện nhiều cột, bảng, ảnh, text box, liên hệ ở header/footer, scan, lỗi font, quá dài (`ats_issues`, hiện ở bước xem trước CV); khi chấm điểm kiểm tra thiếu email/SĐT/mục chuẩn (`ats_warnings`)
- [x] Kỹ năng mềm trong JD (giao tiếp, cẩn thận, tư duy logic…) tách riêng, không tính vào điểm kỹ năng bắt buộc
- [x] Mục 3 — Gợi ý chỉnh sửa (backend: `POST /api/suggest`). Số liệu AI tự nghĩ ra bị thay bằng `[?]` và hỏi lại người dùng
- [x] Mục 5 — Công cụ bổ trợ (backend: `/api/career/*`): cover letter, câu hỏi phỏng vấn, so sánh 2–5 JD, dịch CV Việt ↔ Anh
- [x] Mục 7 — Nhà tuyển dụng (backend: `/api/rank`): xếp hạng tối đa 30 CV cho một JD, ẩn thông tin cá nhân (cả họ tên), xuất báo cáo Markdown
- [x] Chặn prompt injection bằng code: dòng CV ra lệnh cho AI chấm điểm bị loại trước khi chấm, có cảnh báo trên giao diện
- [x] Hỗ trợ 3 nhà cung cấp AI: Groq (miễn phí, chuẩn OpenAI — dùng được cả Ollama), Google Gemini và Anthropic Claude, chọn trong `backend/.env`. Tự thử lại, chờ theo giới hạn, chuyển model dự phòng khi quá tải
- [x] Bộ mẫu CV–JD và script kiểm tra với AI thật — chạy với Groq: 33/33 kiểm tra đạt
- [x] Giao diện web mục 3 (gợi ý chỉnh sửa: điền số liệu thật mới sao chép được) và cảnh báo ATS 2.7; hệ thống thiết kế ở [design-system/cvmatch/MASTER.md](design-system/cvmatch/MASTER.md)
- [x] Giao diện web mục 5 — trang `/tools`: thư xin việc, câu hỏi phỏng vấn, so sánh 2–5 JD, dịch CV (nhập CV một lần; mở thẳng từ trang kết quả qua mục "Bước tiếp theo")
- [x] Giao diện web mục 7 — trang `/recruiter`: kéo thả tối đa 30 CV, bảng xếp hạng, tải báo cáo Markdown
- [x] Đánh giá MCP với Groq: **10/10 câu đúng** (kết quả MCP mặc định ở chế độ rút gọn `detail: "concise"`)
- [x] Mục 8 — giới hạn lượt dùng AI (theo IP với khách, theo tài khoản khi đăng nhập; trả 429 + Retry-After), log token/model mỗi lần gọi AI (`backend/data/usage.db`, IP chỉ lưu dạng băm), nút phản hồi "Kết quả có hữu ích không?", trang `/admin` (email trong `ADMIN_EMAILS`) và API thống kê (`ADMIN_TOKEN`)
- [x] Mục 6 — tài khoản email + mật khẩu (băm scrypt, cookie phiên httpOnly, khoá tạm khi đăng nhập sai nhiều lần), lịch sử phân tích tự lưu khi đăng nhập (`/history`, xem lại, xoá từng mục/tất cả), xoá tài khoản (`/account`). Khách vẫn phân tích được. CSDL SQLite `backend/data/app.db`
- [x] Mục 4 — Chatbot "Trợ lý CVMatch": nút nổi ở mọi trang, trả lời dạng chữ chạy dần (SSE, Groq/Gemini/Claude), biết CV/JD/kết quả phân tích đang xem (gỡ được), tra cứu cẩm nang trong `backend/knowledge_base/*.md` bằng BM25 (không cần embedding; sửa/thêm bài là dùng được), từ chối câu hỏi ngoài phạm vi, không lưu hội thoại
- [x] Luyện phỏng vấn có nhận xét (`POST /api/career/interview-feedback`): người dùng viết câu trả lời cho từng câu hỏi, AI chấm 0–10, nêu điểm làm tốt / cần cải thiện và viết lại câu trả lời chỉ từ thông tin thật (thiếu thì để `[chỗ trống]`); số liệu không có trong câu trả lời/CV bị cảnh báo bằng code
- [x] Tải kết quả phân tích ra PDF: nút "Tải PDF" ở trang kết quả và trang xem lại lịch sử dựng bản báo cáo A4 riêng rồi mở hộp thoại in của trình duyệt (Lưu dưới dạng PDF) — tiếng Việt đúng font, không cần thư viện tạo PDF
- [x] Sửa CV & tải về (dưới phần gợi ý ở trang kết quả và trang lịch sử): nút "Áp dụng vào CV" thay câu gốc hoặc chèn vào cuối mục tương ứng; ô sửa trực tiếp kèm xem trước theo mẫu một cột, hoàn tác, khôi phục CV gốc, nhắc chỗ trống `[..]` chưa điền; tải PDF (in từ trình duyệt), Word (`POST /api/export/cv-docx`, dựng trong bộ nhớ, không gọi AI, không lưu), .txt; lưu bản đã sửa vào "CV đã lưu"
- [x] Trang Tài khoản: ảnh đại diện (cắt vuông, máy chủ mã hoá lại JPEG 512px, `PUT/GET/DELETE /api/auth/avatar`), đổi tên, giới thiệu bản thân / mục tiêu / định hướng nghề nghiệp (`GET/PUT /api/auth/profile`), đổi email bằng mã 6 số gửi về email cũ (`POST /api/auth/email/request` → `/email/confirm`, đổi xong đăng xuất thiết bị khác), bấm vào CV đã lưu để xem theo mẫu / chữ gốc và tải PDF, Word, .txt
- [x] Phân tích bổ sung theo quy tắc, không tính điểm (`services/matching/insights.py`): từ khoá chi tiết (JD nhắc mấy lần, CV có ở mục nào, cảnh báo nhồi từ khoá), chỗ thiếu theo mức nghiêm trọng / đáng kể / nhỏ, lời khuyên "Có nên nộp hồ sơ?", điểm mạnh nên làm nổi bật (AI, trường `strengths`), dấu hiệu cần cân nhắc trong JD (lương không rõ, áp lực, văn hoá, thu tiền ứng viên, JD sơ sài), ngày tháng không thống nhất, tên mục khó nhận diện, tên file CV chưa chuyên nghiệp. Cẩm nang chatbot thêm 2 bài: `toi-uu-tu-khoa-ats.md`, `co-nen-ung-tuyen.md`
- [x] Phỏng vấn thử bằng giọng nói (tab "Phỏng vấn thử" ở `/tools`): 5/8/10 câu, 30 giây chuẩn bị, giới hạn 1–3 phút mỗi câu, nói (trình duyệt tự chuyển chữ; dự phòng Groq Whisper qua `POST /api/interview/transcribe`) hoặc gõ, camera tuỳ chọn (video chỉ lưu trên máy). Chấm cả phiên một lần gọi AI (`POST /api/interview/grade`, ưu tiên Gemini), tốc độ nói / từ đệm / độ dài đo bằng code. Hạn mức riêng: khách 2 phiên, đăng nhập 6 phiên mỗi 24 giờ (`GET /api/interview/quota`)
- [x] So sánh hai lần phân tích (`/history/compare?a=&b=`): tick chọn 2 mục trong Lịch sử, xem chênh lệch điểm tổng, 6 tiêu chí, yêu cầu đã cải thiện / vẫn thiếu, từ khoá mới có; cảnh báo khi hai lần dùng JD khác nhau
- [x] Lưu CV vào tài khoản (`/api/cvs`, tối đa 10 CV, chỉ lưu chữ, tên trùng thì ghi đè): nút "Lưu CV vào tài khoản" khi nhập CV, tab "CV đã lưu" để chọn lại, quản lý/xoá ở `/account`
- [x] Thống kê truy cập ẩn danh trên `/admin` (`POST /api/track`, `GET /api/admin/traffic`): lượt xem/khách theo ngày và giờ (giờ VN) có biểu đồ, trang xem nhiều, nguồn truy cập, thiết bị, quốc gia, tỉ lệ khách vào trang Phân tích bấm phân tích. Không cookie, không lưu IP: mã khách = băm(IP + trình duyệt + muối ngẫu nhiên của ngày, muối bị xoá khi sang ngày mới); bỏ bot, tôn trọng Do Not Track; tự xoá sau 90 ngày
- [x] Sẵn sàng đưa lên mạng (chưa triển khai thật): VPS + Docker + Caddy (HTTPS tự động, chung một tên miền), AI miễn phí Groq (chính) + Gemini (dự phòng, đọc ảnh), trang `/privacy`, log lượt dùng tự xoá (2 ngày / 90 ngày). Hướng dẫn: [docs/DEPLOY.md](docs/DEPLOY.md). Chạy ngay trên máy cá nhân qua Cloudflare Tunnel: `deploy\local\start.ps1`. Miễn phí không cần thẻ: Render (backend) + Vercel (frontend) + Turso (CSDL), cấu hình `render.yaml`
- MCP server cho Claude Desktop / Claude Code: xem [docs/MCP.md](docs/MCP.md)
