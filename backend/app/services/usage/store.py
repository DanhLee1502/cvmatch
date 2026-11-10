"""Mục 8 — lưu lượt dùng và chi phí AI bằng SQLite (một file, không cần máy chủ CSDL).

- requests: mỗi yêu cầu dùng AI của người dùng (để giới hạn lượt).
- llm_calls: mỗi lần gọi nhà cung cấp AI (nhà cung cấp, model, token vào/ra) để theo dõi chi phí.
IP không bao giờ được lưu nguyên văn — chỉ lưu dạng băm SHA-256 kèm salt.
Ngữ cảnh (người dùng, chức năng) được truyền xuống tầng gọi AI bằng contextvar, nên service không cần biết.
"""

import hashlib
import ipaddress
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from dataclasses import dataclass

from app.core.config import settings
from app.db.connection import connection_key, open_db, use_turso

log = logging.getLogger(__name__)

_lock = threading.Lock()
_conn = None
_conn_key: str | None = None
_last_purge = 0.0
PURGE_EVERY_S = 3600
REQUESTS_KEEP_S = 2 * 86400  # bảng requests chỉ cần cho cửa sổ 24 giờ của giới hạn lượt


@dataclass(frozen=True)
class UsageContext:
    user: str      # IP đã băm, hoặc "local" (MCP server, script)
    feature: str   # analyze | suggest | career | rank | ocr | ...


current: ContextVar[UsageContext | None] = ContextVar("usage_context", default=None)

# Bộ đếm dùng chung bảng requests nhưng không phải chức năng AI (loại khỏi thống kê quản trị)
# Bộ đếm chống lạm dụng (không phải lượt dùng AI) — trang quản trị không tính vào thống kê sử dụng
NON_AI_FEATURES = ("feedback", "login_fail", "register", "register_code", "register_mail", "register_code_fail",
                   "regresend", "password_reset", "password_reset_mail", "password_reset_fail", "email_change_mail",
                   "email_change_fail", "export", "jd_url", "tts_min", "avatar")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    user TEXT NOT NULL,
    feature TEXT NOT NULL,
    cost INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_requests_user_ts ON requests(user, ts);
CREATE TABLE IF NOT EXISTS llm_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    user TEXT NOT NULL,
    feature TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_llm_calls_ts ON llm_calls(ts);
-- Thống kê truy cập ẩn danh (services/usage/traffic.py): visitor = băm(IP + trình duyệt + muối của ngày)
CREATE TABLE IF NOT EXISTS page_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    day TEXT NOT NULL,
    hour INTEGER NOT NULL,
    visitor TEXT NOT NULL,
    kind TEXT NOT NULL,
    path TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',
    device TEXT NOT NULL DEFAULT '',
    country TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_page_events_day ON page_events(day, kind);
CREATE TABLE IF NOT EXISTS traffic_salts (
    day TEXT PRIMARY KEY,
    salt TEXT NOT NULL
);
"""


def limit_subject(value: str) -> str:
    """Chuẩn hoá trước khi băm để đếm lượt: một thiết bị/mạng IPv6 thường được cấp cả dải /64 (hàng tỉ tỉ địa chỉ) —
    tính theo từng địa chỉ thì chỉ cần đổi địa chỉ là vượt mọi giới hạn theo IP. Gộp IPv6 theo /64; IPv4 dạng IPv6
    (::ffff:1.2.3.4) về IPv4. Chuỗi không phải IP (vd email) giữ nguyên."""
    try:
        addr = ipaddress.ip_address(value.strip().split("%")[0])
    except ValueError:
        return value
    if addr.version == 6:
        if addr.ipv4_mapped:
            return str(addr.ipv4_mapped)
        return f"{ipaddress.ip_network(f'{addr}/64', strict=False).network_address}/64"
    return str(addr)


def hash_ip(ip: str) -> str:
    return hashlib.sha256(f"{settings.usage_ip_salt}:{limit_subject(ip)}".encode()).hexdigest()[:24]


def _db():
    """Kết nối dùng chung: file SQLite, hoặc Turso khi có TURSO_DATABASE_URL (mở lại nếu đường dẫn đổi)."""
    global _conn, _conn_key
    key = connection_key(settings.usage_db_path)
    if _conn is None or _conn_key != key:
        if _conn is not None:
            _conn.close()
        _conn = open_db(settings.usage_db_path, _SCHEMA, row_objects=False)
        _conn_key = key
    return _conn


def purge_old(now: float | None = None) -> None:
    """Xoá log cũ (chính sách quyền riêng tư): requests sau 2 ngày, llm_calls và page_events sau USAGE_RETENTION_DAYS ngày."""
    global _last_purge
    now = now or time.time()
    with _lock:
        db = _db()
        db.execute("DELETE FROM requests WHERE ts < ?", (now - REQUESTS_KEEP_S,))
        db.execute("DELETE FROM llm_calls WHERE ts < ?", (now - settings.usage_retention_days * 86400,))
        db.execute("DELETE FROM page_events WHERE ts < ?", (now - settings.usage_retention_days * 86400,))
        db.commit()
        _last_purge = now


def record_request(user: str, feature: str, cost: int, ts: float | None = None) -> None:
    with _lock:
        db = _db()
        db.execute("INSERT INTO requests(ts, user, feature, cost) VALUES (?, ?, ?, ?)",
                   (ts or time.time(), user, feature, cost))
        db.commit()
    if time.time() - _last_purge > PURGE_EVERY_S:
        try:
            purge_old()
        except Exception:  # noqa: BLE001
            log.warning("Could not purge old usage rows", exc_info=True)


def reserve(user: str, feature: str, cost: int, windows: list[tuple[int, float]]) -> tuple[int | None, int, float | None]:
    """Kiểm tra mọi khung (giới hạn, từ thời điểm) rồi ghi lượt — trong CÙNG một khoá. Tách "kiểm tra" và "ghi" ra hai
    bước thì N request song song cùng đọc được số cũ và cùng lọt qua. Trả về (id dòng vừa ghi, -, -) nếu cho qua;
    (None, chỉ số khung bị vượt, thời điểm cũ nhất của khung đó) nếu vượt. Dùng release(id) để trả lại khi lỗi."""
    with _lock:
        db = _db()
        for i, (limit, since) in enumerate(windows):
            row = db.execute("SELECT COALESCE(SUM(cost), 0), MIN(ts) FROM requests WHERE user = ? AND ts >= ?",
                             (user, since)).fetchone()
            if int(row[0]) + cost > limit:
                return None, i, row[1]
        cur = db.execute("INSERT INTO requests(ts, user, feature, cost) VALUES (?, ?, ?, ?)",
                         (time.time(), user, feature, cost))
        db.commit()
        return cur.lastrowid, -1, None


def release(row_id: int | None) -> None:
    """Trả lại lượt đã giữ chỗ (lời gọi AI lỗi → không trừ lượt của người dùng)."""
    if row_id is None:
        return
    try:
        with _lock:
            db = _db()
            db.execute("DELETE FROM requests WHERE id = ?", (row_id,))
            db.commit()
    except Exception:  # noqa: BLE001
        log.warning("Could not release reserved usage row", exc_info=True)


def llm_calls_since(since: float) -> int:
    with _lock:
        return int(_db().execute("SELECT COUNT(*) FROM llm_calls WHERE ts >= ?", (since,)).fetchone()[0])


def used_since(user: str, since: float) -> tuple[int, float | None]:
    """(tổng đơn vị đã dùng từ thời điểm `since`, thời điểm của yêu cầu cũ nhất trong khoảng đó)."""
    with _lock:
        row = _db().execute("SELECT COALESCE(SUM(cost), 0), MIN(ts) FROM requests WHERE user = ? AND ts >= ?",
                            (user, since)).fetchone()
    return int(row[0]), row[1]


_log_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="usage-log")


def record_llm_call(provider: str, model: str, input_tokens: int | None, output_tokens: int | None) -> None:
    """Ghi một lần gọi AI. Không bao giờ làm hỏng hay làm chậm lời gọi chính: với CSDL qua mạng (Turso), việc ghi
    chạy ở luồng nền (lời gọi AI nằm trong vòng lặp sự kiện, không được chờ mạng)."""
    ctx = current.get() or UsageContext(user="local", feature="local")
    if use_turso():
        _log_executor.submit(_write_llm_call, ctx, provider, model, input_tokens, output_tokens)
    else:
        _write_llm_call(ctx, provider, model, input_tokens, output_tokens)


def _write_llm_call(ctx: UsageContext, provider: str, model: str, input_tokens, output_tokens) -> None:
    try:
        with _lock:
            db = _db()
            db.execute(
                "INSERT INTO llm_calls(ts, user, feature, provider, model, input_tokens, output_tokens) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (time.time(), ctx.user, ctx.feature, provider, model or "?", int(input_tokens or 0),
                 int(output_tokens or 0)),
            )
            db.commit()
    except Exception:  # noqa: BLE001
        log.warning("Could not record LLM usage", exc_info=True)


def summary(days: int = 7) -> dict:
    """Thống kê cho trang quản trị: theo ngày × nhà cung cấp × model, và theo chức năng."""
    since = time.time() - days * 86400
    with _lock:
        db = _db()
        by_model = db.execute(
            "SELECT date(ts, 'unixepoch', 'localtime') AS day, provider, model, COUNT(*), SUM(input_tokens), "
            "SUM(output_tokens) FROM llm_calls WHERE ts >= ? GROUP BY day, provider, model ORDER BY day DESC",
            (since,)).fetchall()
        # Bảng requests còn chứa bộ đếm chống spam (phản hồi, đăng nhập sai) — không phải lượt dùng AI
        not_ai = ",".join(f"'{f}'" for f in NON_AI_FEATURES)
        by_feature = db.execute(
            f"SELECT feature, COUNT(*), SUM(cost), COUNT(DISTINCT user) FROM requests WHERE ts >= ? "
            f"AND feature NOT IN ({not_ai}) GROUP BY feature ORDER BY COUNT(*) DESC", (since,)).fetchall()
        users = db.execute(f"SELECT COUNT(DISTINCT user) FROM requests WHERE ts >= ? AND feature NOT IN ({not_ai})",
                           (since,)).fetchone()[0]
    return {
        "days": days,
        "distinct_users": users,
        "llm_calls": [{"day": d, "provider": p, "model": m, "calls": c, "input_tokens": i or 0,
                       "output_tokens": o or 0} for d, p, m, c, i, o in by_model],
        "requests": [{"feature": f, "requests": n, "units": u or 0, "users": us} for f, n, u, us in by_feature],
    }
