import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    # LLM — nhà cung cấp: "auto" | "claude" | "gemini" | "groq".
    # auto: có ANTHROPIC_API_KEY → claude; không thì GROQ_API_KEY → groq; không thì GEMINI_API_KEY → gemini
    llm_provider: str = "auto"
    # Nhà cung cấp dự phòng khi nhà cung cấp chính hết lượt/quá tải, thử lần lượt (chỉ cái có key), vd ["groq"]
    llm_fallback_providers: list[str] = []
    llm_fallback_cooldown_s: int = 120          # nhà cung cấp lỗi tạm thời: bỏ qua bấy nhiêu giây
    llm_fallback_cooldown_daily_s: int = 1800   # hết hạn mức ngày: bỏ qua lâu hơn (thử lại sau 30 phút)

    # Gemini (Google AI Studio — key lấy ở aistudio.google.com; gói Google AI Pro KHÔNG kèm API)
    gemini_api_key: str = ""
    gemini_model_main: str = "gemini-3.8-flash"        # có trong gói miễn phí
    gemini_model_fast: str = "gemini-3.5-flash-lite"
    gemini_model_ocr: str = "gemini-3.8-flash"
    # Model dự phòng khi model chính quá tải (503) hoặc hết lượt (429) — thử lần lượt
    gemini_fallback_models: list[str] = ["gemini-3.6-flash", "gemini-3.5-flash-lite"]
    gemini_retries: int = 1          # số lần thử lại mỗi model với lỗi tạm thời (rồi chuyển model dự phòng)
    gemini_timeout_s: int = 120      # thời gian chờ tối đa mỗi request (SDK mặc định không giới hạn)

    # Nhà cung cấp "tương thích OpenAI" (LLM_PROVIDER=groq) — mặc định Groq (console.groq.com, gói miễn phí
    # không cần thẻ). Đổi COMPAT_BASE_URL/COMPAT_MODEL_* để dùng dịch vụ cùng chuẩn khác (vd Ollama trên máy:
    # http://localhost:11434/v1).
    groq_api_key: str = ""
    compat_base_url: str = "https://api.groq.com/openai/v1"
    compat_model_main: str = "openai/gpt-oss-120b"
    compat_model_fast: str = "openai/gpt-oss-20b"
    compat_model_ocr: str = ""                 # model Groq không đọc ảnh → OCR dùng Gemini nếu có GEMINI_API_KEY
    compat_fallback_models: list[str] = ["qwen/qwen3.8-27b", "openai/gpt-oss-20b"]
    compat_json_mode: str = "json_schema"      # json_schema (không strict) | json_object
    compat_retries: int = 1
    compat_timeout_s: int = 120
    compat_max_concurrency: int = 1    # Groq miễn phí: 8.000 token/phút mỗi model → gửi lần lượt từng yêu cầu
    compat_rate_limit_waits: int = 4   # chạm giới hạn mỗi phút: chờ theo retry-after tối đa bấy nhiêu lần/model
    compat_max_tokens: int = 6000      # giới hạn độ dài trả lời (kết quả JSON thường ~2.000 token)

    # Claude
    anthropic_api_key: str = ""
    llm_model_main: str = "claude-opus-5-5"     # chấm điểm, gợi ý (đổi sang claude-sonnet-5-5 để rẻ hơn)
    llm_model_fast: str = "claude-haiku-5-5"    # phân loại ý định, chat nhanh
    llm_model_ocr: str = "claude-opus-5-5"      # đọc CV ảnh/scan (có thể đổi sang sonnet để rẻ hơn)

    # Môi trường: "development" | "production". production: tắt /docs, bắt buộc USAGE_IP_SALT riêng,
    # cảnh báo nếu cookie chưa Secure (xem check_production()).
    app_env: str = "development"
    max_upload_mb: int = 10

    # Frontend gọi API từ tên miền khác thì liệt kê ở đây (JSON). Chạy chung tên miền qua Caddy thì không cần.
    cors_origins: list[str] = ["http://localhost:3000"]

    # Mục 8 — giới hạn lượt dùng & log chi phí (SQLite, không cần máy chủ CSDL)
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 6     # "đơn vị" mỗi phút cho mỗi người dùng (IP) — chặn bấm liên tục
    rate_limit_per_day: int = 40       # "đơn vị" mỗi 24 giờ; phân tích = 1, xếp hạng nhiều CV = 5
    trust_proxy_headers: bool = False  # chỉ bật khi chạy sau reverse proxy tin cậy (đọc X-Forwarded-For)
    proxy_hops: int = 1                # số reverse proxy tin cậy phía trước (Caddy = 1; Cloudflare + Caddy = 2)
    usage_db_path: str = str(BACKEND_DIR / "data" / "usage.db")
    usage_ip_salt: str = "cvmatch-dev"  # đổi thành chuỗi ngẫu nhiên khi chạy thật — IP chỉ lưu dạng băm
    admin_token: str = ""               # bật /api/admin/usage khi có giá trị
    traffic_enabled: bool = True         # thống kê lượt xem ẩn danh (không cookie, không lưu IP) cho trang quản trị
    usage_retention_days: int = 90      # log token/model (llm_calls) tự xoá sau bấy nhiêu ngày

    # CSDL trên mạng Turso (SQLite, gói miễn phí) — dùng khi nền tảng chạy không giữ file (Render miễn phí).
    # Để trống = dùng file SQLite ở APP_DB_PATH / USAGE_DB_PATH.
    turso_database_url: str = ""        # libsql://<tên-db>-<tài-khoản>.turso.io
    turso_auth_token: str = ""

    # Frontend chạy trên nền tảng khác (Vercel) chuyển tiếp /api sang backend qua đường dẫn bí mật
    # https://backend/<PROXY_PATH_SECRET>/api/... → chỉ request đi qua frontend mới được tin IP trong X-Forwarded-For.
    # Khi đặt, mọi request /api/* không qua đường dẫn này bị từ chối (403), trừ /health.
    proxy_path_secret: str = ""

    # Đồng ý xử lý dữ liệu: phiên bản Điều khoản + Chính sách quyền riêng tư hiện hành. Đổi khi sửa nội dung
    # hai trang đó (cùng lúc với CONSENT_VERSION trong frontend/src/lib/consent.ts) → người dùng được hỏi lại.
    consent_version: str = "2026-11-09"
    require_consent: bool = True   # gửi CV/câu hỏi tới AI và đăng ký phải kèm đồng ý

    # Mục 6 — tài khoản & lịch sử (SQLite)
    app_db_path: str = str(BACKEND_DIR / "data" / "app.db")
    rate_limit_per_day_user: int = 100  # hạn mức 24 giờ cho người đã đăng nhập (khách: rate_limit_per_day)
    session_days: int = 30
    session_cookie_secure: bool = False   # bật khi chạy HTTPS
    session_cookie_samesite: str = "lax"  # "none" nếu frontend và backend khác tên miền (cần HTTPS)
    login_max_failures: int = 10          # số lần đăng nhập sai / 15 phút / IP trước khi tạm khoá
    # ... / 15 phút / TÀI KHOẢN (chặn dò mật khẩu từ nhiều IP). Cao hơn mức theo IP để người khác khó cố tình khoá
    # tài khoản của bạn; chủ tài khoản vẫn dùng "Quên mật khẩu" được trong lúc bị khoá.
    login_max_failures_per_account: int = 20
    # Giới hạn các API không gọi AI nhưng tốn tài nguyên / dễ bị lạm dụng (theo tài khoản hoặc IP đã băm)
    register_per_hour_ip: int = 5         # số lần thử đăng ký / giờ / IP (gồm cả lần trùng email)
    export_per_hour: int = 30             # xuất CV ra Word / giờ
    jd_url_per_hour: int = 30             # lấy JD từ link / giờ (máy chủ tải trang web hộ người dùng)
    tts_per_minute: int = 30              # đọc câu hỏi / phút (tải trước tối đa 10 câu + đọc lại)
    history_max_per_user: int = 200       # giữ tối đa bấy nhiêu lần phân tích gần nhất
    saved_cvs_max_per_user: int = 10      # số CV tối đa người dùng lưu vào tài khoản để dùng lại
    applications_max_per_user: int = 300  # số đơn ứng tuyển tối đa mỗi tài khoản

    # Quên mật khẩu — email gửi qua API HTTPS của Brevo (Render miễn phí chặn cổng SMTP).
    # email_from phải là địa chỉ đã xác minh trong Brevo; public_app_url để lấy ảnh logo trong email.
    brevo_api_key: str = ""
    email_from: str = ""
    email_from_name: str = "CVMatch"
    public_app_url: str = "http://localhost:3000"
    # Đăng ký phải nhập mã gửi tới email. Công tắc tắt (REGISTER_EMAIL_VERIFICATION=false) khi Brevo lỗi; máy chủ
    # chưa cấu hình Brevo cũng tự đăng ký thẳng như trước để không ai bị kẹt.
    register_email_verification: bool = True
    register_code_ttl_min: int = 15
    register_mail_per_hour_email: int = 3    # số email đăng ký gửi tới một địa chỉ / giờ (chống spam hộp thư người khác)
    register_resend_per_hour_ip: int = 10    # số lần bấm "Gửi lại mã" / giờ / IP
    register_codes_per_hour_email: int = 3   # số mã đăng ký được tạo cho MỘT email / giờ (chặn dò mã qua nhiều IP)
    avatar_per_hour: int = 20                # số lần đổi ảnh đại diện / giờ
    # Trần số lần gọi AI / 24 giờ cho CẢ máy chủ: một người đổi IP liên tục cũng không làm cạn hạn mức miễn phí của
    # mọi người quá mức này. 0 = không giới hạn.
    llm_calls_per_day: int = 3000
    password_reset_ttl_min: int = 10
    password_reset_max_attempts: int = 5     # nhập sai bấy nhiêu lần thì mã bị huỷ
    password_reset_per_hour_ip: int = 10     # số lần yêu cầu mỗi giờ / IP
    password_reset_per_hour_email: int = 3   # số email tối đa mỗi giờ / địa chỉ (chống dùng web để spam hộp thư người khác)

    # Mục 8 — quản trị: tài khoản có email trong danh sách này được vào /admin (ngoài ADMIN_TOKEN cho script)
    admin_emails: list[str] = []
    feedback_per_hour: int = 20           # số phản hồi tối đa mỗi giờ / người gửi

    # Phỏng vấn thử bằng giọng nói: chấm cả phiên trong MỘT lần gọi AI (ưu tiên Gemini — hạn mức token/phút rộng
    # hơn Groq gói miễn phí). Giọng nói → chữ: mặc định do trình duyệt làm; máy chủ (Groq Whisper) chỉ dùng cho
    # trình duyệt không hỗ trợ, nên giới hạn riêng.
    mock_interview_provider: str = "gemini"
    mock_sessions_per_day: int = 2          # số phiên được chấm / 24 giờ cho khách
    mock_sessions_per_day_user: int = 6     # ... cho người đã đăng nhập
    transcribe_per_day: int = 25            # số đoạn ghi âm máy chủ chuyển thành chữ / 24 giờ cho khách
    transcribe_per_day_user: int = 80
    transcribe_max_mb: float = 4.0          # ~2-3 phút âm thanh nén; dưới giới hạn 4,5MB của proxy Vercel
    whisper_model: str = "whisper-large-v3-turbo"
    # Đọc câu hỏi thành tiếng ở máy chủ khi trình duyệt không có giọng đúng ngôn ngữ (Chrome trên Windows không có
    # giọng tiếng Việt). Thử lần lượt: edge (edge-tts, miễn phí, không chính thức) → gemini (chính thức, ít lượt).
    tts_providers: list[str] = ["edge", "gemini"]
    tts_gemini_models: list[str] = ["gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts"]
    tts_gemini_per_day: int = 40            # trần lượt Gemini TTS / 24 giờ cho CẢ máy chủ (giữ hạn mức cho chấm điểm)
    tts_per_day: int = 40                   # số câu đọc bằng máy chủ / 24 giờ cho khách (lấy từ bộ nhớ đệm không tính)
    tts_per_day_user: int = 120
    tts_max_chars: int = 600


settings = Settings()


def is_production() -> bool:
    return settings.app_env.strip().lower() == "production"


def check_production() -> list[str]:
    """Kiểm tra cấu hình khi APP_ENV=production. Trả về danh sách cảnh báo; lỗi nghiêm trọng → RuntimeError."""
    if not is_production():
        return []
    if settings.usage_ip_salt in ("", "cvmatch-dev") or len(settings.usage_ip_salt) < 16:
        raise RuntimeError("APP_ENV=production cần USAGE_IP_SALT là chuỗi ngẫu nhiên ≥ 16 ký tự "
                           "(tạo bằng: python -c \"import secrets; print(secrets.token_hex(32))\").")
    # Render: frontend Vercel gọi qua đường dẫn bí mật. Thiếu khoá thì /api mở cho mọi người gọi thẳng (bỏ qua frontend,
    # và mọi người dùng chung một bộ đếm lượt) → không cho chạy. Khoá ngắn: chỉ cảnh báo (không làm sập bản đang chạy).
    secret = settings.proxy_path_secret.strip().strip("/")
    if os.environ.get("RENDER") and not secret:
        raise RuntimeError("Chạy trên Render cần PROXY_PATH_SECRET (chuỗi ngẫu nhiên ≥ 32 ký tự, tạo bằng: "
                           "python -c \"import secrets; print(secrets.token_urlsafe(32))\").")
    warnings = []
    if os.environ.get("RENDER") and len(secret) < 32:
        warnings.append("PROXY_PATH_SECRET ngắn hơn 32 ký tự — nên đổi sang chuỗi ngẫu nhiên dài hơn (Render + Vercel).")
    if not settings.session_cookie_secure:
        warnings.append("SESSION_COOKIE_SECURE=false — khi chạy HTTPS nên đặt true.")
    if not settings.rate_limit_enabled:
        warnings.append("RATE_LIMIT_ENABLED=false — ai cũng có thể dùng hết hạn mức AI.")
    if not settings.trust_proxy_headers:
        warnings.append("TRUST_PROXY_HEADERS=false — sau reverse proxy, mọi người dùng chung một IP (giới hạn lượt sai).")
    if not (settings.gemini_api_key or settings.groq_api_key or settings.anthropic_api_key):
        warnings.append("Chưa có API key AI nào — các chức năng AI sẽ báo lỗi.")
    if not (settings.brevo_api_key and settings.email_from):
        warnings.append("Chưa có BREVO_API_KEY / EMAIL_FROM — chức năng quên mật khẩu sẽ báo chưa bật.")
    elif "localhost" in settings.public_app_url:
        warnings.append("PUBLIC_APP_URL vẫn là localhost — logo trong email sẽ không hiện được.")
    return warnings
