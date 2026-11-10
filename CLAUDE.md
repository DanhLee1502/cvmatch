# CVMatch — tóm tắt dự án

Cập nhật: 10/11/2026.

## Mục tiêu

Website tiếng Việt chấm độ phù hợp giữa CV và mô tả công việc (JD), chỉ ra kỹ năng còn thiếu, gợi ý sửa CV trung thực (không bịa số liệu), kèm chatbot hỏi đáp, công cụ nghề nghiệp, tài khoản/lịch sử và chức năng xếp hạng CV cho nhà tuyển dụng. Chạy hoàn toàn trên các gói miễn phí.

- Bản đang chạy: https://cvmatchvn.vercel.app
- Backend: https://cvmatch-api-iwqp.onrender.com (Render free, ngủ sau ~15 phút không dùng)

## Công nghệ

| Phần | Công nghệ |
|---|---|
| Frontend | Next.js 16.4 (App Router, Cache Components, `partialPrefetching`), React 19.3, Tailwind CSS 4, TypeScript, lucide-react. Đọc `frontend/AGENTS.md` và `node_modules/next/dist/docs/` trước khi viết code Next — API khác bản cũ |
| Backend | FastAPI (Python 3.13), Pydantic 2, PyMuPDF, python-docx, trafilatura, rapidfuzz, MCP server |
| AI | Groq (chính, miễn phí), Google Gemini (dự phòng + đọc ảnh/OCR), Anthropic Claude (tuỳ chọn) — chọn bằng `LLM_PROVIDER` trong `backend/.env` |
| CSDL | SQLite khi chạy local (`backend/data/`), Turso khi chạy thật (gọi qua HTTP) |
| Email | Brevo HTTPS API (Render chặn cổng SMTP) — gửi mã quên mật khẩu |
| Triển khai | Vercel (frontend, rewrite `/api/*` sang Render qua `BACKEND_URL` + `PROXY_PATH_SECRET`), Render (`render.yaml`), Turso. Phương án khác: VPS + Docker + Caddy (`docker-compose.yml`, `docs/DEPLOY.md`) |

## Cấu trúc thư mục

```
CVMatch/
├── backend/
│   ├── app/
│   │   ├── main.py              # khởi tạo FastAPI, gắn router
│   │   ├── api/routes/          # extract, analyze, suggest, career, rank, chat, auth, history, admin, feedback, health
│   │   ├── core/                # config (Settings), rate_limit, bảo mật
│   │   ├── db/                  # models (CREATE TABLE), connection (SQLite/Turso)
│   │   ├── pipeline/            # điều phối phân tích CV–JD
│   │   ├── prompts/             # prompt .md cho từng chức năng
│   │   ├── schemas/             # Pydantic
│   │   └── services/            # parsing (PDF/DOCX/OCR, ATS), structuring, matching, suggestion,
│   │                            # career_tools, ranking, chatbot (BM25 RAG), llm (groq/gemini/claude), accounts (auth, mailer), usage
│   ├── knowledge_base/          # bài cẩm nang cho chatbot
│   └── tests/                   # pytest, không gọi API thật (291 test)
├── frontend/src/
│   ├── app/                     # trang: / analyze tools recruiter about privacy terms login register
│   │                            #        forgot-password account history admin
│   ├── components/              # home/FeatureScroller, SiteHeader, PageHero, Logo, chat/ChatWidget,
│   │                            # account/(AuthForm, AuthPage, PasswordRecovery), upload/, result/, ui/
│   ├── lib/                     # api.ts, backend.ts (đánh thức Render), auth.tsx, consent.ts, image.ts, chat.ts
│   └── app/globals.css          # design token, keyframes, utility `press`, hiệu ứng menu/stagger/shake
├── design-system/cvmatch/MASTER.md   # quy ước giao diện (Mẫu 5, PageHero, token màu)
├── docs/                        # PIPELINE, DEPLOY, MCP, rubric, samples/
├── render.yaml, docker-compose.yml, Caddyfile, .env.example
└── README.md                    # hướng dẫn chạy dev + danh sách tính năng chi tiết
```

## Đã hoàn thành

- **Nhập dữ liệu**: upload PDF/DOCX/ảnh (OCR bằng Gemini), dán text, lấy JD từ link, xem trước và sửa; kiểm tra bố cục ATS.
- **Phân tích**: điểm 0–100, 6 tiêu chí có trọng số, từng yêu cầu JD được đánh dấu kèm trích dẫn từ CV (code xác minh trích dẫn), tách kỹ năng mềm, chặn prompt injection.
- **Gợi ý sửa CV**: số liệu AI tự nghĩ bị thay bằng chỗ trống để người dùng điền.
- **Công cụ**: thư xin việc, câu hỏi phỏng vấn (kèm "vì sao hỏi", gợi ý trả lời), so sánh 2–5 JD, dịch CV.
- **Nhà tuyển dụng**: xếp hạng tối đa 30 CV, ẩn thông tin cá nhân, xuất báo cáo Markdown.
- **Chatbot** nổi ở mọi trang, trả lời dạng stream, tra cứu cẩm nang bằng BM25.
- **Tài khoản**: đăng ký/đăng nhập, lịch sử, đổi mật khẩu, xoá tài khoản, **quên mật khẩu bằng mã 6 số** qua email (3 bước: email → nhập mã → mật khẩu mới).
- **Vận hành**: giới hạn lượt dùng, log token, trang `/admin`, đồng ý xử lý dữ liệu, CSP, xử lý Render ngủ (`lib/backend.ts` chờ `/health` trước khi gọi API, thông báo "đang khởi động").
- **Giao diện**: thiết kế lại theo Mẫu 5 (gradient xanh da trời), phần chức năng trang chủ cuộn có minh hoạ dính, hiệu ứng chạy lại khi cuộn lên/xuống; menu điện thoại có hiệu ứng và tự đóng khi rời trang; trên điện thoại header chỉ có nút Đăng nhập; thanh 3 bước ở `/analyze` bấm được; hiệu ứng trang đăng nhập/đăng ký.
- **Ảnh chụp từ điện thoại**: ảnh được thu nhỏ trong trình duyệt (cạnh dài 2000px, JPEG) trước khi gửi, vì ảnh 3–8MB trên mạng di động bị proxy Vercel cắt (502 `ROUTER_EXTERNAL_TARGET_ERROR`).

## Đang làm dở / chưa xác nhận

- Sửa lỗi chụp ảnh CV trên điện thoại đã lên bản chạy thật nhưng **chưa thử bằng điện thoại thật**. Lỗi "không đọc được nội dung CV" chưa tái hiện được; đã nới prompt OCR cho ảnh chụp nghiêng/có nền — chưa kiểm chứng, và chưa kiểm tra Render đã triển khai bản backend mới.
- Các hiệu ứng (menu, cuộn trang chủ, đăng nhập) mới đo trên Edge headless, chưa xác nhận độ mượt trên điện thoại thật.
- Email mã quên mật khẩu qua Brevo: bản gửi link đã tới hộp thư; bản gửi **mã** chưa được người dùng xác nhận đã nhận.
- Thời gian Render "thức dậy" thật chưa đo được; con số "khoảng 1 phút" trong thông báo là ước lượng.

## Bước tiếp theo (đề xuất, chưa ai yêu cầu làm)

1. **Chấm câu trả lời phỏng vấn**: trang chủ đang ghi "luyện câu hỏi phỏng vấn có nhận xét" nhưng công cụ chỉ tạo câu hỏi — hoặc làm chức năng nhận xét câu trả lời, hoặc sửa lại câu chữ trên trang chủ.
2. Tải kết quả phân tích ra PDF.
3. So sánh hai lần phân tích của cùng một CV (dữ liệu đã có trong lịch sử).
4. Lưu CV vào tài khoản để dùng lại (cần cập nhật trang quyền riêng tư).
5. UptimeRobot ping `https://cvmatch-api-iwqp.onrender.com/health` mỗi 5 phút để Render không ngủ (người dùng tự làm).

Việc người dùng tự làm: đổi `PROXY_PATH_SECRET` trên Render và Vercel; cập nhật key Groq/Gemini trong `backend/.env` để chạy local (key local hiện lỗi); dùng thử quên mật khẩu khoảng 2 tháng/lần để key Brevo không hết hạn, tạo key mới trước 11/2027.

## Lưu ý khi làm việc

- Lưu file tạm, cache, công cụ ở ổ D (`D:\DevCache\...`) — ổ C gần đầy.
- Giao diện: dùng skill ui-ux-pro-max, theo `design-system/cvmatch/MASTER.md`; giữ tương phản chữ ≥ 4.5:1, vùng bấm ≥ 44px, tôn trọng `prefers-reduced-motion`.
- Không đưa API key/token vào chat hay commit; key Brevo nhập thẳng trên Render.
- Commit với `git -c user.name="danhle152" -c user.email="ledanh740@gmail.com"`; chỉ stage file đã sửa, **không commit `frontend/AGENTS.md`** (do `next dev` tự sinh). Đẩy lên `main` là Vercel và Render tự triển khai.
- Kiểm tra: `npm run lint` + `npx tsc --noEmit` + `npm run build` (frontend), `.venv/Scripts/python.exe -m pytest -q` (backend).
- Tailwind 4: `translate`/`scale`/`rotate` là thuộc tính CSS riêng, không nằm trong `transform` — khi viết `transition-[...]` phải liệt kê chúng, nếu không chuyển động sẽ giật. Hiệu ứng nên chỉ dùng opacity/translate/scale.
- Next giữ trang đã rời ở dạng ẩn (Activity, `display:none`) và **giữ nguyên state**: menu/popup phải tự đóng khi trang bị ẩn; không dùng CSS dò phần tử của trang khác trong DOM; id gradient SVG phải duy nhất (`useId`).
- `overflow-hidden` làm hỏng `sticky` — dùng `overflow-x-clip`.
- Backend: không `raise` bên trong `with db()` khi cần giữ lại dữ liệu đã ghi (sẽ bị rollback).
- Khung trình duyệt trong app thường bị ẩn nên IntersectionObserver/hiệu ứng không chạy — đo bằng Edge headless qua CDP (script mẫu trong `D:\DevCache\claude-tmp\*.mjs`).
