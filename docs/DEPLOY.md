# Đưa CVMatch lên mạng (VPS + Docker + Caddy)

```
Trình duyệt ──HTTPS──▶ Caddy :443 ──┬── /api/*, /health ──▶ backend  (FastAPI, :8000) ──▶ Groq / Gemini
                                    └── còn lại ──────────▶ frontend (Next.js, :3000)
                                         volume cvmatch-data: app.db (tài khoản, lịch sử), usage.db (lượt dùng)
```

Frontend và backend dùng **chung một tên miền**, nên không cần CORS hay cookie `SameSite=none`. Caddy tự xin và gia hạn chứng chỉ HTTPS. AI dùng **Groq miễn phí làm nhà cung cấp chính**. **Gemini miễn phí** làm dự phòng và đọc CV dạng ảnh/scan.

## Render + Vercel + Turso (miễn phí, không cần thẻ)

```
Trình duyệt ─HTTPS─▶ Vercel (frontend Next.js, <tên>.vercel.app)
                       └─ /api/* chuyển tiếp phía máy chủ ─▶ Render (backend, cvmatch-api.onrender.com/<PROXY_PATH_SECRET>/api/...)
                                                              └─ Turso (tài khoản, lịch sử, log lượt dùng) · Groq/Gemini
```
- Trình duyệt chỉ thấy tên miền Vercel, nên cookie đăng nhập hoạt động bình thường.
- `PROXY_PATH_SECRET` chỉ có trong cấu hình của Render và Vercel. Gọi thẳng `https://cvmatch-api.onrender.com/api/...` bị chặn 403, nên không lách được giới hạn lượt. IP người dùng lấy từ `X-Forwarded-For` do Vercel ghi.
- Render miễn phí xoá ổ đĩa mỗi lần khởi động lại, nên dữ liệu lưu trên **Turso** (SQLite trên mạng, gói miễn phí).

**Hạn chế của gói miễn phí:**
- Backend Render **ngủ sau 15 phút** không có ai dùng. Lần dùng đầu sau đó chờ khoảng 1 phút; trang web (Vercel) vẫn mở ngay.
- Vercel chờ backend tối đa **120 giây** mỗi request. Xếp hạng nhiều CV một lúc có thể quá thời gian này, nên chia nhỏ (khoảng 5–10 CV mỗi lần).
- Render free: 512 MB RAM, 750 giờ chạy mỗi tháng (đủ cho một dịch vụ).
- Gói Hobby của Vercel chỉ dùng cho mục đích phi thương mại.

**Các bước:**
1. **Turso** (https://turso.tech, đăng nhập bằng GitHub):
   - Tạo database, chọn vùng gần Singapore.
   - Lấy **Database URL** (dạng `libsql://...turso.io`).
   - Tạo **token** (*Create Token*, quyền đọc/ghi).
2. **GitHub:** đưa code lên một repo (nên để private). `.gitignore` đã loại `backend/.env`, dữ liệu và `.local/`.
3. **Render** (https://render.com, đăng nhập bằng GitHub):
   - Chọn *New → Blueprint*, rồi chọn repo. Render đọc `render.yaml`.
   - Điền các giá trị được hỏi: `PROXY_PATH_SECRET` (chuỗi ngẫu nhiên, chỉ gồm chữ và số), `USAGE_IP_SALT`, `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `ADMIN_EMAILS`.
   - Chờ deploy xong, mở `https://<tên>.onrender.com/health`, phải thấy `{"status":"ok"}`.
4. **Vercel** (https://vercel.com, đăng nhập bằng GitHub):
   - Chọn *Add New → Project*, chọn repo, đặt **Root Directory** là `frontend`.
   - Thêm *Environment Variable* `BACKEND_URL = https://<tên>.onrender.com/<PROXY_PATH_SECRET>`, không có `/` ở cuối.
   - Bấm *Deploy*. Đổi `BACKEND_URL` thì phải **Redeploy**, vì biến này được đọc lúc build.
5. **Kiểm tra:**
   - Mở link Vercel và đăng ký bằng email trong `ADMIN_EMAILS`.
   - Mở `https://<link-vercel>/api/admin/client-ip`. Kết quả phải có `client_ip` đúng IP của bạn và `via_frontend_proxy: true`.

Sửa code và đẩy lên GitHub thì Render và Vercel tự deploy lại.

**Đổi `PROXY_PATH_SECRET`** (khi nghi bị lộ, ví dụ đã dán vào chat hay ảnh chụp màn hình). Web gián đoạn khoảng 2–5 phút giữa bước 2 và bước 3:
1. Tạo chuỗi mới, chỉ gồm chữ và số: `python -c "import secrets; print(secrets.token_hex(24))"`.
2. **Render**: vào dịch vụ *cvmatch-api* → *Environment*, sửa `PROXY_PATH_SECRET` thành chuỗi mới, bấm *Save Changes* rồi chờ deploy xong (*Live*).
3. **Vercel**: vào project → *Settings* → *Environment Variables*, sửa `BACKEND_URL` thành `https://<tên>.onrender.com/<chuỗi-mới>` (không có `/` ở cuối). Sau đó vào *Deployments*, bấm ⋯ ở bản mới nhất → **Redeploy**, vì `BACKEND_URL` chỉ được đọc lúc build.
4. Kiểm tra: `https://<link-vercel>/health` trả `{"status":"ok"}`, còn `https://<tên>.onrender.com/<chuỗi-cũ>/api/auth/me` phải trả 403.

**Email liên hệ** trên trang `/privacy` và `/terms`: trên Vercel, thêm biến `NEXT_PUBLIC_CONTACT_EMAIL` rồi Redeploy. Nếu không đặt, hai trang hướng người dùng gửi yêu cầu qua mục góp ý.

**Bật "Quên mật khẩu"** (Render miễn phí chặn cổng SMTP nên email gửi qua API HTTPS của Brevo, gói miễn phí 300 email/ngày):
1. Tạo tài khoản ở brevo.com. Vào *Senders, Domains & Dedicated IPs* → *Senders*, thêm địa chỉ gửi (vd `cvmatch.contact@gmail.com`) và bấm xác nhận trong thư Brevo gửi tới.
2. Vào *SMTP & API* → *API Keys*, tạo key mới (bắt đầu bằng `xkeysib-`, không phải SMTP key).
3. **Render** → *cvmatch-api* → *Environment*: thêm `BREVO_API_KEY`, `EMAIL_FROM` (địa chỉ ở bước 1), `PUBLIC_APP_URL=https://cvmatchvn.vercel.app`, rồi *Save Changes*.
4. Thử "Quên mật khẩu" bằng tài khoản của bạn. Thư gửi từ địa chỉ @gmail.com qua dịch vụ khác dễ vào mục Thư rác; muốn chắc hơn thì dùng tên miền riêng và xác minh DKIM trong Brevo.

Chưa đặt các biến này thì trang quên mật khẩu báo chức năng chưa hoạt động, phần còn lại của web không ảnh hưởng.

**Đổi nội dung Điều khoản hoặc Chính sách quyền riêng tư**: sửa ngày cập nhật trong hai trang, rồi đổi cùng lúc `CONSENT_VERSION` ở `frontend/src/lib/consent.ts` và `consent_version` ở `backend/app/core/config.py`. Người dùng sẽ được hỏi đồng ý lại.

## Máy cá nhân + Cloudflare Tunnel (miễn phí, không cần thẻ, không cần Docker)

```
Người dùng ─HTTPS─▶ Cloudflare ──tunnel──▶ cloudflared ─▶ Caddy 127.0.0.1:8180 ─┬─ /api/*, /health ─▶ backend  :8100
                                                                                └─ còn lại ─────────▶ frontend :3100
```
Mọi dịch vụ chỉ lắng nghe trên `127.0.0.1`, không cần mở cổng router. Cloudflare cấp sẵn link HTTPS `https://<tên-ngẫu-nhiên>.trycloudflare.com`.

**Lần đầu:**
1. Tải `cloudflared.exe` (https://github.com/cloudflare/cloudflared/releases) và `caddy.exe` (https://caddyserver.com/download) vào `.local\bin\`.
2. Điền `GROQ_API_KEY`, `GEMINI_API_KEY` vào `backend\.env`, như khi chạy dev.
3. Đã cài thư viện backend (`backend\.venv`) và frontend (`npm install`).

**Chạy / dừng** (trong thư mục `cvmatch`):
```powershell
powershell -ExecutionPolicy Bypass -File deploy\local\start.ps1          # in ra link công khai
powershell -ExecutionPolicy Bypass -File deploy\local\start.ps1 -Build   # sau khi sửa code frontend
powershell -ExecutionPolicy Bypass -File deploy\local\stop.ps1
```
Script làm các việc sau:
- Bật chế độ production: tắt `/docs`, dùng cookie `Secure`, lấy IP thật từ header của Cloudflare với `PROXY_HOPS=2`.
- Tự tạo salt băm IP, lưu trong `.local\usage-ip-salt.txt`.
- Lưu dữ liệu riêng ở `.local\data\`, tách khỏi dữ liệu dev trong `backend\data\`.
- Ghi log vào `.local\logs\` và link công khai vào `.local\url.txt`.

**Hạn chế:**
- **Máy phải luôn bật và có mạng.** Tắt Sleep trong *Settings → System → Power*. Khởi động lại máy thì phải chạy lại `start.ps1`.
- **Link đổi mỗi lần chạy lại.** Muốn có link cố định thì cần một tên miền đã thêm vào Cloudflare và tạo *named tunnel* (`cloudflared tunnel login` → `create` → `route dns`).
- Quick tunnel Cloudflare dành cho thử nghiệm: giới hạn 200 request đồng thời và không có cam kết về độ ổn định.

## Oracle Cloud Always Free (miễn phí vĩnh viễn)

Máy **Ampere A1** (chip ARM, tối đa 4 OCPU / 24 GB RAM) chạy được nguyên bộ Docker này. Mọi image đều có bản ARM64.

**1. Đăng ký** tại https://signup.cloud.oracle.com
- Cần thẻ Visa/Mastercard để xác minh. Oracle giữ tạm khoảng 1 USD rồi hoàn lại. Tài khoản ở gói *Always Free* không bị trừ tiền.
- **Home Region chọn một lần, không đổi được.** Gần Việt Nam nhất là *Singapore*. Nếu Singapore hay báo hết máy, chọn *Japan East (Tokyo)*.

**2. Tạo máy:** vào *Compute → Instances → Create instance*.
- *Image*: **Canonical Ubuntu 24.04**.
- *Shape*: **Ampere → VM.Standard.A1.Flex**, chọn 2 OCPU và 12 GB RAM (vẫn trong mức miễn phí).
- *Networking*: để mặc định (tạo VCN mới), nhớ bật **Assign a public IPv4 address**.
- *SSH keys*: chọn *Generate a key pair for me* và **tải cả hai file key về**, vì mất key là không vào được máy.
- Nếu báo `Out of capacity`, đổi *Availability Domain* hoặc thử lại sau vài giờ, thường là sáng sớm.

**3. Mở cổng trong Oracle Console** (lớp tường lửa thứ nhất): vào *Instance → Subnet → Security List → Add Ingress Rules*:

| Source CIDR | IP Protocol | Destination Port |
|---|---|---|
| `0.0.0.0/0` | TCP | `80` |
| `0.0.0.0/0` | TCP | `443` |
| `0.0.0.0/0` | UDP | `443` |

**4. Tên miền.** Caddy cần một tên miền để xin chứng chỉ HTTPS. Nếu không muốn mua, dùng tên miền con miễn phí của **DuckDNS**:
1. Vào https://www.duckdns.org và đăng nhập bằng Google/GitHub.
2. Tạo tên, ví dụ `cvmatch-ban`, rồi điền **public IP** của máy Oracle vào ô *current ip*.
3. Trong `.env`, đặt `DOMAIN=cvmatch-ban.duckdns.org`.
4. Xoá khối `www.{$DOMAIN}` ở cuối `Caddyfile`, vì DuckDNS không có `www`.

**5. Cài đặt và chạy.** Từ Windows, SSH vào máy (người dùng mặc định là `ubuntu`):
```bash
ssh -i duong-dan\ssh-key.key ubuntu@<public-ip>
git clone <repo> cvmatch && cd cvmatch
bash deploy/oracle-setup.sh     # cài Docker, mở cổng 80/443 trong iptables (lớp tường lửa thứ hai)
exit                            # đăng nhập lại để dùng lệnh docker không cần sudo
```
Đăng nhập lại rồi làm tiếp từ [mục 2](#2-cấu-hình-và-chạy).

**Lưu ý về gói Always Free:**
- Oracle có thể **thu hồi máy để không** (CPU dưới 20% trong 7 ngày) ở tài khoản miễn phí. Nâng tài khoản lên *Pay As You Go* thì tránh được việc này, và vẫn không mất tiền nếu chỉ dùng tài nguyên Always Free.
- Định kỳ sao lưu `app.db` (xem [mục 4](#4-sao-lưu)).

## 1. Chuẩn bị
- **VPS** Ubuntu 24.04, từ 1 vCPU / 2 GB RAM (lúc build image frontend cần khoảng 1,5 GB; máy 1 GB thì nên thêm swap). Mở cổng 80 và 443.
- **Tên miền** có bản ghi `A` (và `AAAA` nếu có IPv6) trỏ về IP của VPS. Nếu dùng Cloudflare, để **DNS only (mây xám)**: xem [mục Cloudflare](#cloudflare).
- **API key**: Groq ở https://console.groq.com, Gemini ở https://aistudio.google.com.
- Cài Docker:
  ```bash
  curl -fsSL https://get.docker.com | sh
  ```

## 2. Cấu hình và chạy
```bash
git clone <repo> cvmatch && cd cvmatch
cp .env.production.example .env
python3 -c "import secrets; print(secrets.token_hex(32))"   # dán vào USAGE_IP_SALT
nano .env                                                   # DOMAIN, GROQ_API_KEY, GEMINI_API_KEY, ADMIN_EMAILS…
docker compose up -d --build
docker compose ps            # backend phải là "healthy"
docker compose logs -f caddy # xem Caddy xin chứng chỉ
```
Mở `https://<DOMAIN>`, đăng ký tài khoản bằng email đã ghi trong `ADMIN_EMAILS`, rồi vào `/admin` để xem lượt dùng và token.

Backend **không khởi động** nếu `USAGE_IP_SALT` trống hoặc ngắn hơn 16 ký tự. Khi đó, xem `docker compose logs backend`.

## 3. Cập nhật phiên bản mới
```bash
git pull && docker compose up -d --build
```
Dữ liệu nằm trong volume `cvmatch-data`, không mất khi build lại.

Lưu ý: đổi `CONTACT_EMAIL` thì phải **build lại frontend**, vì biến `NEXT_PUBLIC_*` được gắn cứng lúc build.

## 4. Sao lưu
SQLite chạy ở chế độ WAL, nên dùng lệnh `.backup` của SQLite thay vì chép file trực tiếp:
```bash
docker compose exec backend python -c "
import sqlite3
for n in ('app', 'usage'):
    src = sqlite3.connect(f'/app/data/{n}.db'); src.backup(sqlite3.connect(f'/app/data/{n}.bak.db'))"
docker compose cp backend:/app/data/app.bak.db ./backup-app-$(date +%F).db
```
`app.db` chứa CV trong lịch sử của người dùng, nên lưu bản sao ở nơi an toàn và mã hoá nếu đưa lên đám mây.

## 5. Hạn mức gói miễn phí
| Nhà cung cấp | Hạn mức (tham khảo) | Ghi chú |
|---|---|---|
| Groq | 1.000 lượt/ngày, 8.000 token/phút mỗi model | Một lần phân tích tốn vài lượt gọi. Backend xếp hàng từng yêu cầu và tự chờ khi chạm giới hạn mỗi phút, nên lúc đông người dùng phải chờ lâu hơn |
| Gemini | khoảng 20 lượt/ngày mỗi model | Chỉ dùng khi Groq lỗi và cho CV dạng ảnh. Có nhiều model dự phòng |

Giới hạn mỗi người dùng trong `.env.production.example` đặt thấp (khách 20, đã đăng nhập 40 đơn vị/24 giờ), để một người không dùng hết hạn mức chung. Theo dõi ở `/admin`.

Khi người dùng tăng, chuyển sang AI trả phí bằng cách thêm `ANTHROPIC_API_KEY` và đặt `LLM_PROVIDER=claude`, `LLM_FALLBACK_PROVIDERS=["groq","gemini"]`. Sau đó cập nhật trang `/privacy`, vì nội dung trang này đang viết theo Groq/Gemini miễn phí.

## 6. Quyền riêng tư
Trang `/privacy` mô tả đúng cách hệ thống đang chạy. **Sửa code liên quan thì sửa cả trang** `frontend/src/app/privacy/page.tsx`:
- Khách: CV/JD chỉ xử lý trong bộ nhớ, không lưu. Đã đăng nhập: lưu lịch sử, tối đa 200 mục, người dùng tự xoá được.
- IP chỉ lưu dạng băm (`USAGE_IP_SALT`). Bảng `requests` tự xoá sau 2 ngày, `llm_calls` sau `USAGE_RETENTION_DAYS` (mặc định 90) ngày.
- Caddy **không bật access log**, và uvicorn chỉ thấy IP của Caddy, nên IP gốc không bị ghi vào đâu. Đừng bật `log` trong `Caddyfile` nếu không cập nhật chính sách.
- Gói miễn phí của Groq/Google có thể dùng nội dung gửi lên để cải thiện sản phẩm. Trang `/privacy` và trang phân tích đã cảnh báo người dùng.

## Cloudflare
Mặc định nên để DNS only. Nếu bật proxy (mây cam), cần ba thay đổi:
1. Trong Cloudflare, đặt SSL/TLS ở chế độ **Full (strict)**.
2. Trong `docker-compose.yml`, đặt `PROXY_HOPS: "2"`.
3. Thêm vào đầu `Caddyfile` để Caddy tin `X-Forwarded-For` do Cloudflare gửi (danh sách IP: https://www.cloudflare.com/ips/):
   ```
   {
   	servers {
   		trusted_proxies static 173.245.48.0/20 103.21.244.0/22 ... (đủ danh sách IPv4 + IPv6)
   	}
   }
   ```
Nếu thiếu bước 3, Caddy ghi đè `X-Forwarded-For` bằng IP của Cloudflare. Khi đó mọi người dùng chung vài IP và giới hạn lượt dùng sẽ tính sai.

## Xử lý sự cố
- **Caddy không lấy được chứng chỉ:** kiểm tra DNS đã trỏ đúng IP và cổng 80/443 đã mở (`ufw allow 80,443/tcp`).
- **Chatbot hiện cả đoạn một lúc thay vì chạy dần chữ:** có proxy khác (vd Cloudflare) đang gom bộ đệm. Caddy đã đặt `flush_interval -1`.
- **Báo "hết lượt" sớm cho mọi người:** IP thật không đến được backend. Xem lại `TRUST_PROXY_HEADERS` / `PROXY_HOPS` và mục Cloudflare.
- **Chạy dev trên máy:** không dùng `docker-compose.yml`. Xem README.
