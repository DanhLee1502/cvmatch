"""Mục 6 — lược đồ SQLite cho tài khoản, phiên đăng nhập và lịch sử phân tích.

Dùng sqlite3 của thư viện chuẩn (một file, không cần máy chủ CSDL). Khi chuyển sang Postgres,
giữ nguyên tên bảng/cột để dễ chuyển dữ liệu.
"""

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,          -- đã chuẩn hoá chữ thường
    password_hash TEXT NOT NULL,         -- scrypt$n$r$p$salt$hash (không lưu mật khẩu gốc)
    name TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,         -- SHA-256 của mã phiên (mã gốc chỉ nằm trong cookie)
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);

-- Quên mật khẩu: mỗi tài khoản có tối đa một mã còn hiệu lực. Chỉ lưu HMAC của mã (mã 6 số băm thường dò ngược được ngay).
DROP TABLE IF EXISTS password_resets;
CREATE TABLE IF NOT EXISTS password_reset_codes (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    code_hash TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);

-- Đổi email: mã 6 số gửi về email CŨ, xác nhận xong mới đổi. Mỗi tài khoản tối đa một yêu cầu còn hiệu lực.
CREATE TABLE IF NOT EXISTS email_change_codes (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    new_email TEXT NOT NULL,
    code_hash TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);

-- Đăng ký chờ xác minh email: tài khoản CHỈ được tạo khi nhập đúng mã gửi tới email (không ai đăng ký được bằng
-- email của người khác). Mật khẩu đã băm như bảng users; một email tối đa một yêu cầu, mã mới thay mã cũ.
CREATE TABLE IF NOT EXISTS pending_registrations (
    email TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL DEFAULT '',
    code_hash TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);

-- Hồ sơ người dùng tự viết (bảng riêng thay vì thêm cột vào users: CSDL đã chạy thật không cần ALTER TABLE)
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    about TEXT NOT NULL DEFAULT '',             -- giới thiệu bản thân
    goals TEXT NOT NULL DEFAULT '',             -- mục tiêu
    career_direction TEXT NOT NULL DEFAULT '',  -- định hướng nghề nghiệp
    updated_at REAL NOT NULL
);

-- Ảnh đại diện: JPEG đã được máy chủ mã hoá lại (tối đa 512px), vài chục KB
CREATE TABLE IF NOT EXISTS user_avatars (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    data BLOB NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at REAL NOT NULL,
    job_title TEXT NOT NULL DEFAULT '',
    overall_score REAL NOT NULL,
    verdict TEXT NOT NULL DEFAULT '',
    cv_text TEXT NOT NULL,
    jd_text TEXT NOT NULL,
    result_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analyses_user_time ON analyses(user_id, created_at DESC);

-- CV người dùng chủ động lưu để dùng lại (chỉ lưu chữ, không lưu file gốc). Tên trùng → ghi đè bản cũ.
CREATE TABLE IF NOT EXISTS saved_cvs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    cv_text TEXT NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_saved_cvs_user ON saved_cvs(user_id, updated_at DESC);

-- Theo dõi đơn ứng tuyển do người dùng tự ghi (không tự lấy tin từ trang tuyển dụng)
CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company TEXT NOT NULL DEFAULT '',
    position TEXT NOT NULL,
    job_url TEXT,
    status TEXT NOT NULL DEFAULT 'applied',
    applied_on TEXT,                       -- YYYY-MM-DD
    notes TEXT NOT NULL DEFAULT '',
    analysis_id INTEGER,                   -- lần phân tích liên quan (của chính người dùng), nếu có
    score REAL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_applications_user ON applications(user_id, updated_at DESC);

-- Ghi nhận sự đồng ý (Luật Bảo vệ dữ liệu cá nhân): ai (tài khoản hoặc IP đã băm), đồng ý gì, phiên bản điều khoản,
-- thời điểm đồng ý lần đầu. kind: register (khi đăng ký) | submit_cv (trước khi gửi CV/câu hỏi tới AI).
CREATE TABLE IF NOT EXISTS consents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    subject TEXT NOT NULL,
    kind TEXT NOT NULL,
    version TEXT NOT NULL,
    UNIQUE(subject, kind, version)
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    user_id INTEGER,                     -- NULL nếu là khách
    analysis_id INTEGER,
    rating TEXT NOT NULL,                -- helpful | not_helpful
    comment TEXT NOT NULL DEFAULT '',
    page TEXT NOT NULL DEFAULT ''
);
"""
