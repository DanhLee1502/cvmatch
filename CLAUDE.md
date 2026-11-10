# CVMatch — tóm tắt dự án

Cập nhật: 10/11/2026 (tối: sửa CV & tải PDF/Word/.txt; hồ sơ tài khoản; phân tích bổ sung; phỏng vấn thử bằng giọng nói).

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
│   └── tests/                   # pytest, không gọi API thật (365 test)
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
- **Luyện phỏng vấn có nhận xét**: mỗi câu hỏi ở `/tools` có ô "Luyện trả lời" → `POST /api/career/interview-feedback` (prompt `interview_feedback.md`), chấm 0–10, làm tốt / cần cải thiện / bản viết lại; số liệu bịa bị cảnh báo bằng code.
- **Tải PDF**: `components/result/PdfReport.tsx` — portal `#print-report` + class `printing-report` trên `<html>` + CSS `@media print` trong globals.css, rồi `window.print()`. Không dùng thư viện PDF.
- **Sửa CV & tải về** (`components/cv/`, `lib/cvDocument.ts`): trạng thái bản nháp nằm ở `SuggestionPanel` (thẻ gợi ý có nút "Áp dụng vào CV", `CvEditor` bên dưới). `parseCv` tách chữ CV thành khối (name/contact/heading/item/bullet/text/gap) — dùng chung cho xem trước, in PDF (`#print-cv` + `html.printing-cv`, giống báo cáo) và Word (frontend gửi khối sẵn tới `POST /api/export/cv-docx`, `services/export/cv_docx.py`). Bố cục theo mẫu một cột, không giữ bố cục file gốc. Đã thử bằng AI giả trên Edge headless (`D:\DevCache\claude-tmp\e2e_cvmatch\cvedit.mjs`), chưa thử với AI thật / điện thoại thật.
- **Hồ sơ tài khoản** (`components/account/ProfileSection.tsx`, `UserAvatar.tsx`, `services/accounts/profile.py`): bảng mới `user_profiles`, `user_avatars`, `email_change_codes` (bảng riêng để không cần ALTER TABLE trên Turso). Ảnh đại diện mã hoá lại bằng PyMuPDF; URL `/api/auth/avatar?v=` (CSP `img-src` đã thêm apiOrigin cho dev). Đổi email: cần mật khẩu, mã gửi về email CŨ (Brevo, `mailer.send_email_change_code`), tối đa 5 lần nhập sai, 3 email/giờ. Bỏ dòng "Tham gia". CV đã lưu bấm vào để xem + tải về. Đã thử với backend giả trên Edge headless (`e2e_cvmatch/account.mjs`), chưa thử email thật qua Brevo.
- **Phân tích bổ sung** (`services/matching/insights.py`, `components/result/Insights.tsx`): chỉ để tham khảo, KHÔNG đổi công thức điểm (để lịch sử còn so sánh được). Trường mới trong `AnalysisResult` đều có mặc định → kết quả cũ vẫn mở được. `match(jd, cv_text, jd_text="")`: xếp hạng nhiều CV không truyền JD gốc nên không có dấu hiệu JD. Ý tưởng lấy từ 2 file skill (resume-ats-optimizer, job-description-analyzer) người dùng đưa, đã bỏ phần trái nguyên tắc (giấu chỗ thiếu, tự thêm số liệu) và phần kiểu Mỹ. Nội dung tư vấn đưa vào cẩm nang chatbot (RAG BM25 sẵn có), không gửi nguyên file vào prompt.
- **Phỏng vấn thử bằng giọng nói** (`components/tools/MockInterviewTool.tsx`, `lib/speech.ts`, `routes/interview.py`, `services/career_tools/mock_interview.py`, prompt `interview_session.md`): tối ưu gói miễn phí — giọng nói → chữ bằng Web Speech API của trình duyệt (không tốn hạn mức); lỗi/không hỗ trợ → ghi âm MediaRecorder gửi Groq Whisper (`whisper_model`); chấm cả phiên 1 lần gọi (`complete_json(prefer=settings.mock_interview_provider)`, JD/CV cắt 3000 ký tự); chỉ số nói đo bằng code. Hạn mức riêng trong bảng usage với khoá `mock:<người dùng>`, `stt:<người dùng>`; chỉ trừ khi thành công. **`Permissions-Policy` phải cho `camera=(self), microphone=(self)`** (trước đây chặn cả hai). Xin quyền micro trước khi tạo câu hỏi để không phí lượt AI. Câu hỏi được đọc bằng `speechSynthesis` của trình duyệt (chọn giọng đúng ngôn ngữ, không có thì chỉ hiện chữ); đồng hồ chuẩn bị đứng yên khi đang đọc; bắt đầu trả lời thì dừng đọc. Đã thử với Edge headless + thiết bị giả + Web Speech giả (`e2e_cvmatch/mock.mjs`); chưa thử giọng nói thật, Safari/iOS, và Groq Whisper thật.
- **Giọng đọc câu hỏi phỏng vấn ở máy chủ** (`services/career_tools/tts.py`, `POST /api/interview/tts`, `synthesizeSpeech` trong `lib/api.ts`): trình duyệt có giọng đúng ngôn ngữ thì đọc bằng giọng đó (miễn phí); không có (Chrome trên Windows không có giọng tiếng Việt) hoặc đọc lỗi → máy chủ đọc: `edge-tts` (miễn phí, KHÔNG chính thức) rồi Gemini TTS (`tts_gemini_models`, trần `tts_gemini_per_day` cho cả máy chủ). Âm thanh nhớ trong bộ nhớ (LRU 16MB, trúng đệm không tính lượt); hạn mức `tts:<người dùng>`. Frontend tải trước mọi câu khi bắt đầu phiên; "Chậm" = `playbackRate`. **Không thêm câu dẫn kiểu "Đọc chậm rãi: …" vào Gemini TTS — model đọc to cả câu dẫn**. Trên Render: `edge-tts` phải giữ **7.2.3** (7.3.x báo "No audio was received" từ IP máy chủ); Gemini TTS cần client riêng `api_version="v1beta"` (google-genai 3.x mặc định v1 → 400 "Unknown name speechConfig") (đã kiểm chứng bằng cách chép lời). CSP cần `media-src 'self' blob:` (trước đây thiếu → âm thanh blob bị chặn).
- **Đăng ký có xác minh email** (`auth.start_registration` / `complete_registration`, bảng `pending_registrations`, `POST /api/auth/register` → 202 `RegisterPending`, `/register/verify`, `/register/resend`, frontend `components/account/RegisterCodeStep.tsx`): tài khoản chỉ được tạo khi nhập đúng mã 6 số (15 phút, sai tối đa 5 lần). Email đã có tài khoản → trả lời y hệt nhưng gửi thư "bạn đã có tài khoản" thay vì mã (không dò được email). Tối đa 3 thư/giờ/địa chỉ. Công tắc `REGISTER_EMAIL_VERIFICATION=false` (Render) để đăng ký thẳng khi Brevo lỗi; máy chủ chưa cấu hình Brevo cũng tự đăng ký thẳng. Test cũ chạy với công tắc tắt (conftest).
- **Giữ chân & thu hút người dùng (10/11/2026)**:
  - *Theo dõi tiến bộ* (`components/result/ProgressCard.tsx`): sau khi sửa CV ở `SuggestionPanel` → "Phân tích lại với CV đã sửa" (cùng JD) → so lần đầu với lần mới bằng `lib/compare.ts` (chạy ở trình duyệt). `SuggestionPanel` có `key={rounds}` để bản nháp bắt đầu lại từ CV mới.
  - *Đơn ứng tuyển* (`/applications`, `components/jobs/ApplicationsBoard.tsx`, `routes/applications.py`, bảng `applications`): người dùng tự ghi; link chỉ http(s); `analysis_id` chỉ trỏ lịch sử của chính mình. *Tìm việc phù hợp* (`components/jobs/JobSearchLinks.tsx`) chỉ tạo link tìm kiếm TopCV/VietnamWorks/ITviec/LinkedIn — KHÔNG scrape (vi phạm điều khoản, hay hỏng).
  - *Tạo CV* (`/cv-builder`, `lib/cvBuilder.ts`): form → chữ CV theo quy ước `lib/cvDocument.ts` để dùng lại xem trước/PDF/Word; nháp ở localStorage; chuyển sang /analyze qua sessionStorage (`takeAnalyzeCv`).
  - *Chia sẻ kết quả* (`/chia-se/[d]` + `opengraph-image.tsx`, `lib/share.ts`): tóm tắt (không CV, không tên) mã hoá base64url trong đường dẫn, không lưu máy chủ; ảnh xem trước dựng bằng `next/og` với font `frontend/assets/fonts/BeVietnamPro-*.ttf` (font mặc định không có dấu tiếng Việt; không dùng ký tự ✓, mọi `<div>` nhiều con phải `display:flex`). `htmlLimitedBots` thêm Zalo/Telegram. Trang có `noindex`.
  - *Cẩm nang SEO* (`/cam-nang`, `src/content/articles.ts`, `sitemap.ts`, `robots.ts`): 6 bài dựng tĩnh; Cache Components không có `dynamicParams=false` → slug lạ trả 200 kèm noindex.
  - Kế hoạch hợp tác trường/CLB: tài liệu Claude Docs https://claude.ai/artifact/M2FkcRVdGMJ6jVnBCicyyT (trước buổi phải nới `REGISTER_PER_HOUR_IP`/`RATE_LIMIT_*` vì cả phòng dùng chung một IP wifi).
- **Rà soát bảo mật toàn diện (10/11/2026, 3 agent độc lập + sửa)** — giữ các điểm sau khi sửa code:
  - Đổi email: mã gửi tới **email MỚI** (chứng minh sở hữu), email cũ chỉ nhận thư báo; email mới đã có tài khoản → trả lời y hệt, không gửi mã. Quản trị xác định bằng email nên tuyệt đối không được tạo/đổi sang email chưa xác minh (đăng ký thẳng khi tắt xác minh bị chặn với `ADMIN_EMAILS`).
  - Xác nhận mã đăng ký phải kèm mật khẩu bước 1 (chống chiếm tài khoản trước khi tạo); tối đa 3 mã/giờ/email (`register_codes_per_hour_email`).
  - Kiểm mật khẩu (đăng nhập, đổi mật khẩu, đổi email, xoá tài khoản `POST /api/auth/me/delete` cần mật khẩu) chạy tuần tự theo khoá (`_serial`) + đếm sai theo IP **và** tài khoản.
  - Hạn mức: `store.reserve()` kiểm tra + ghi nguyên tử (không dùng `used_since` rồi `record_request` cho hạn mức nữa); giữ chỗ TRƯỚC khi gọi AI, `store.release()` khi lỗi. Phí xếp hạng = 1 + ⌈n/3⌉ (file: ⌈n/2⌉), so sánh JD = số JD. Trần chung `llm_calls_per_day` (3000).
  - IPv6 gộp /64 (`store.limit_subject`). Regex email possessive (tránh ReDoS). DOCX kiểm tra zip trước khi mở; ảnh đại diện đọc kích thước từ header (`services/image_guard.py`) trước khi giải mã. Kết quả phân tích do trình duyệt gửi lại bị cắt (`schemas/limits.clamp_model`). Báo cáo Markdown thoát ký tự (`ranking/report._md`).
  - Uvicorn chạy `--no-access-log` (access log từng ghi `/<PROXY_PATH_SECRET>/...`), `redirect_slashes=False`. Chatbot: link ra ngoài bỏ tham số + hiện tên miền.
  - Phiên bản thư viện backend khoá trong `backend/constraints.txt` (Dockerfile cài `-c constraints.txt`); CI GitHub Actions `.github/workflows/ci.yml`.
  - Còn lại (chưa làm): Turso không có giao dịch nhiều câu lệnh (đã sắp thứ tự câu lệnh an toàn nhất có thể); CSP `'unsafe-inline'`; một người có cả dải IPv6 /48 vẫn có nhiều bộ đếm khách (đã có trần chung + giới hạn theo tài khoản/email).
- **Chống lạm dụng (11/2026)**: `core/rate_limit.py` có `enforce()` / `window_limit()` dùng chung (tắt theo `RATE_LIMIT_ENABLED`). Đăng ký 5 lần/giờ/IP (tính cả lần trùng email; thông báo trùng email không khẳng định "đã đăng ký" — vẫn là 409 nên chưa chống dò hoàn toàn, muốn triệt để cần xác minh email); đăng nhập sai khoá cả theo IP (10) lẫn theo tài khoản (20/15 phút, chủ tài khoản vẫn dùng Quên mật khẩu); xuất Word 30/giờ, JD từ link 30/giờ, đọc câu hỏi 30/phút. SSRF: `url_fetcher._PublicOnlyBackend` kiểm tra IP trong bước mở kết nối của httpcore rồi kết nối đúng IP đó (gắn qua `transport._pool._network_backend` — kiểm tra lại nếu nâng httpx/httpcore).
- **So sánh 2 lần phân tích**: tick 2 mục ở `/history` → `/history/compare?a=&b=` (`lib/compare.ts`, chạy ở trình duyệt, ghép yêu cầu theo chữ đã chuẩn hoá).
- **CV đã lưu**: bảng `saved_cvs`, `/api/cvs` (tối đa 10, tên trùng ghi đè), tab "CV đã lưu" trong `CvInput`, nút lưu (`components/upload/SavedCvs.tsx`), quản lý ở `/account`; trang quyền riêng tư đã cập nhật.
- **Thống kê truy cập ẩn danh** (`services/usage/traffic.py`, `components/PageViewTracker.tsx`, `components/admin/TrafficPanel.tsx`): bảng `page_events` + `traffic_salts` trong CSDL usage. Vercel KHÔNG chuyển `x-vercel-ip-country` sang backend khi rewrite → `frontend/src/proxy.ts` chép sang `x-cvmatch-country` (đã xác nhận chạy thật 10/11/2026 qua `/api/admin/client-ip`); thiếu thì đoán theo múi giờ + ngôn ngữ.
- **Góp ý**: chọn "Hữu ích" cũng mở ô góp ý (trước đây chỉ "Chưa đúng").
- **Ảnh chụp từ điện thoại**: ảnh được thu nhỏ trong trình duyệt (cạnh dài 2000px, JPEG) trước khi gửi, vì ảnh 3–8MB trên mạng di động bị proxy Vercel cắt (502 `ROUTER_EXTERNAL_TARGET_ERROR`).

## Đang làm dở / chưa xác nhận

- Sửa lỗi chụp ảnh CV trên điện thoại đã lên bản chạy thật nhưng **chưa thử bằng điện thoại thật**. Lỗi "không đọc được nội dung CV" chưa tái hiện được; đã nới prompt OCR cho ảnh chụp nghiêng/có nền — chưa kiểm chứng, và chưa kiểm tra Render đã triển khai bản backend mới.
- Các hiệu ứng (menu, cuộn trang chủ, đăng nhập) mới đo trên Edge headless, chưa xác nhận độ mượt trên điện thoại thật.
- Email mã quên mật khẩu qua Brevo: bản gửi link đã tới hộp thư; bản gửi **mã** chưa được người dùng xác nhận đã nhận.
- Thời gian Render "thức dậy" thật chưa đo được; con số "khoảng 1 phút" trong thông báo là ước lượng.

## Bước tiếp theo (đề xuất, chưa ai yêu cầu làm)

1. Thử 4 chức năng mới với AI thật (mới thử bằng AI giả trên Edge headless: `D:\DevCache\claude-tmp\e2e_cvmatch\`) và trên điện thoại thật (hộp thoại in/PDF trên iOS/Android).
2. UptimeRobot ping `https://cvmatch-api-iwqp.onrender.com/health` mỗi 5 phút để Render không ngủ (người dùng tự làm).

Việc người dùng tự làm: đổi `PROXY_PATH_SECRET` trên Render và Vercel; cập nhật key Groq/Gemini trong `backend/.env` để chạy local (key local hiện lỗi); dùng thử quên mật khẩu khoảng 2 tháng/lần để key Brevo không hết hạn, tạo key mới trước 11/2027.

## Lưu ý khi làm việc

- Lưu file tạm, cache, công cụ ở ổ D (`D:\DevCache\...`) — ổ C gần đầy.
- Giao diện: dùng skill ui-ux-pro-max, theo `design-system/cvmatch/MASTER.md`; giữ tương phản chữ ≥ 4.5:1, vùng bấm ≥ 44px, tôn trọng `prefers-reduced-motion`.
- Không đưa API key/token vào chat hay commit; key Brevo nhập thẳng trên Render.
- Commit với `git -c user.name="danhle152" -c user.email="ledanh740@gmail.com"`; chỉ stage file đã sửa, **không commit `frontend/AGENTS.md`** (do `next dev` tự sinh). Đẩy lên `main` là Vercel và Render tự triển khai.
- Kiểm tra: `npm run lint` + `npx tsc --noEmit` + `npm run build` (frontend), `.venv/Scripts/python.exe -m pytest -q` (backend).
- Tailwind 4: `translate`/`scale`/`rotate` là thuộc tính CSS riêng, không nằm trong `transform` — khi viết `transition-[...]` phải liệt kê chúng, nếu không chuyển động sẽ giật. Hiệu ứng nên chỉ dùng opacity/translate/scale.
- Next giữ trang đã rời ở dạng ẩn (Activity, `display:none`) và **giữ nguyên state**: menu/popup phải tự đóng khi trang bị ẩn; không dùng CSS dò phần tử của trang khác trong DOM; id gradient SVG phải duy nhất (`useId`).
- Cỡ chữ gốc để mặc định 100% trên mọi màn hình (đã bỏ phóng to 112,5–125% trên máy tính và zoom 1.1–1.2 ở phần chức năng trang chủ, 11/2026 — người dùng từng xem web khi trình duyệt đang phóng to nên tưởng web nhỏ). Kích thước mới vẫn nên dùng rem; chỉ bản in (PdfReport) giữ px. Header: menu đầy đủ từ `lg`, dưới `lg` dùng menu thu gọn; 1024–1279px ẩn biểu tượng menu và tên người dùng cho vừa.
- Trang chủ hướng doanh nghiệp: phần chức năng (`FeatureScroller.tsx`) và mục "Dành cho nhà tuyển dụng" cùng kiểu — phần chức năng gồm các dải nền xen kẽ `bg-brand-100` / `bg-brand-800` (mục nhà tuyển dụng nền `bg-brand-800`), hai cột (chữ + danh sách có biểu tượng | minh hoạ; cột minh hoạ rộng 1.2fr, nội dung `lg:[zoom:1.12]`), đổi bên xen kẽ, hiệu ứng trượt vào khi cuộn (hook chung `components/home/usePlace.ts`; mục nhà tuyển dụng là client component `RecruiterSection.tsx`). 2 ảnh Unsplash (Vitaly Gariev, giấy phép Unsplash, ghi công ở /about) trong `public/images/`, để màu tự nhiên (sáng hơn 6%). Trợ lý AI tên **"Cú trợ lý"** (logo cú `components/chat/AssistantMark.tsx`, bản gốc `design-system/cvmatch/brand/cvmatch-assistant-owl.svg`; prompt `chat_system.md` tự xưng đúng tên; có bản PNG 512px `cvmatch-assistant-owl.png`).
- `overflow-hidden` làm hỏng `sticky` — dùng `overflow-x-clip`.
- Backend: không `raise` bên trong `with db()` khi cần giữ lại dữ liệu đã ghi (sẽ bị rollback).
- Thử giao diện không cần key AI: `D:\DevCache\claude-tmp\e2e_cvmatch\fake_backend.py` (backend thật + LLM giả, CSDL tạm) + `next dev`, rồi `node e2e.mjs`.
- Khung trình duyệt trong app thường bị ẩn nên IntersectionObserver/hiệu ứng không chạy — đo bằng Edge headless qua CDP (script mẫu trong `D:\DevCache\claude-tmp\*.mjs`).
