"""Thống kê lượt truy cập ẩn danh cho trang quản trị — không cookie, không lưu IP.

Mỗi lượt xem trang ghi: thời điểm (giờ Việt Nam), trang, nguồn truy cập (tên miền giới thiệu, đã gom nhóm),
loại thiết bị, quốc gia, và một mã khách = băm(IP + trình duyệt + muối NGẪU NHIÊN CỦA NGÀY ĐÓ).
Muối mỗi ngày được tạo ngẫu nhiên, lưu trong CSDL và xoá khi sang ngày mới → sau đó không ai (kể cả quản trị viên)
tính ngược được IP hay nối một người qua nhiều ngày. Chỉ dùng để đếm số khách không trùng trong từng ngày.
"""

import hashlib
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from urllib.parse import urlsplit

from app.core.config import settings
from app.services.usage import store

VN = timezone(timedelta(hours=7))  # Việt Nam không đổi giờ theo mùa

BOT_RE = re.compile(
    r"bot|crawl|spider|slurp|headless|lighthouse|preview|facebookexternalhit|embedly|whatsapp|zalo/|telegram|"
    r"curl|wget|python|httpx|axios|node-fetch|go-http|java/|okhttp|monitor|uptime|pingdom|scan",
    re.I,
)
SOURCES = [  # (mẫu tên miền, nhãn)
    (r"(^|\.)google\.", "Google"), (r"(^|\.)bing\.com$", "Bing"), (r"(^|\.)coccoc\.com$", "Cốc Cốc"),
    (r"(^|\.)(facebook\.com|fb\.com|fb\.me|messenger\.com)$", "Facebook"), (r"(^|\.)zalo\.(me|vn)$", "Zalo"),
    (r"(^|\.)(linkedin\.com|lnkd\.in)$", "LinkedIn"), (r"(^|\.)tiktok\.com$", "TikTok"),
    (r"(^|\.)(youtube\.com|youtu\.be)$", "YouTube"), (r"(^|\.)(t\.co|x\.com|twitter\.com)$", "X (Twitter)"),
    (r"(^|\.)(chatgpt\.com|openai\.com)$", "ChatGPT"), (r"(^|\.)github\.com$", "GitHub"),
    (r"(^|\.)(duckduckgo\.com)$", "DuckDuckGo"), (r"(^|\.)yahoo\.", "Yahoo"),
]
DIRECT = "Trực tiếp"

def now_vn(ts: float | None = None) -> datetime:
    return datetime.fromtimestamp(ts if ts is not None else time.time(), VN)


_salt_cache: dict[str, str] = {}  # chỉ giữ muối của ngày đang dùng (đỡ gọi CSDL qua mạng mỗi lượt xem)


def _daily_salt(day: str) -> str:
    """Muối ngẫu nhiên của ngày `day`; xoá muối các ngày trước (không thể tính lại mã khách cũ)."""
    if day in _salt_cache and store._conn is not None and store._conn_key == store.connection_key(settings.usage_db_path):
        return _salt_cache[day]
    with store._lock:
        db = store._db()
        row = db.execute("SELECT salt FROM traffic_salts WHERE day = ?", (day,)).fetchone()
        if row is None:
            db.execute("INSERT OR IGNORE INTO traffic_salts(day, salt) VALUES (?, ?)", (day, secrets.token_hex(16)))
            row = db.execute("SELECT salt FROM traffic_salts WHERE day = ?", (day,)).fetchone()
        db.execute("DELETE FROM traffic_salts WHERE day < ?", (day,))
        db.commit()
    _salt_cache.clear()
    _salt_cache[day] = row[0]
    return row[0]


def visitor_id(ip: str, user_agent: str, day: str) -> str:
    return hashlib.sha256(f"{_daily_salt(day)}:{ip}:{user_agent}".encode()).hexdigest()[:20]


def is_bot(user_agent: str) -> bool:
    return not user_agent.strip() or bool(BOT_RE.search(user_agent))


def device_of(user_agent: str) -> str:
    ua = user_agent.lower()
    if "ipad" in ua or "tablet" in ua or ("android" in ua and "mobile" not in ua):
        return "tablet"
    if "mobi" in ua or "iphone" in ua or "android" in ua:
        return "mobile"
    return "desktop"


def source_of(referrer: str, utm_source: str = "") -> str:
    """Gom tên miền giới thiệu thành nhóm (chỉ giữ tên miền, không giữ đường dẫn có thể chứa thông tin riêng)."""
    utm = re.sub(r"[^\w.\- ]", "", utm_source or "").strip().lower()[:40]
    host = ""
    if referrer:
        try:
            host = (urlsplit(referrer).hostname or "").lower()
        except ValueError:
            host = ""
    for label_source in (host, utm):
        if not label_source:
            continue
        for pat, label in SOURCES:
            if re.search(pat, label_source) or label.lower() == label_source:
                return label
    if host:
        return host.removeprefix("www.")[:60]
    return utm or DIRECT


def normalize_path(path: str) -> str:
    path = (path or "/").split("?", 1)[0].split("#", 1)[0]
    path = "/" + "/".join(s for s in path.split("/") if s)
    path = re.sub(r"/\d+(?=/|$)", "/[id]", path)  # /history/123 → /history/[id]
    path = re.sub(r"[^\w/\-\[\]]", "", path)
    return path[:80] or "/"


@lru_cache(maxsize=1)
def _tz_country() -> dict[str, str]:
    """Múi giờ → mã quốc gia (bảng zone.tab của gói tzdata) — dự phòng khi không có header quốc gia của Vercel."""
    out = {"Asia/Saigon": "VN", "Asia/Ho_Chi_Minh": "VN"}
    try:
        from importlib.resources import files

        for line in files("tzdata.zoneinfo").joinpath("zone.tab").read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                parts = line.split("\t")
                if len(parts) >= 3:
                    out.setdefault(parts[2], parts[0])
    except Exception:  # noqa: BLE001 — thiếu tzdata thì chỉ mất phần dự phòng
        pass
    return out


# Windows ở Việt Nam hay đặt múi giờ "(UTC+07:00) Bangkok, Hanoi, Jakarta" → trình duyệt báo Asia/Bangkok
UTC7_ZONES = {"Asia/Bangkok", "Asia/Jakarta", "Asia/Ho_Chi_Minh", "Asia/Saigon", "Asia/Phnom_Penh", "Asia/Vientiane",
              "Asia/Pontianak", "Etc/GMT-7"}


def country_of(header_country: str, tz: str, lang: str = "") -> str:
    """Ưu tiên quốc gia Vercel cho biết (theo IP, Vercel tự tra); không có thì đoán theo múi giờ + ngôn ngữ."""
    c = (header_country or "").strip().upper()
    if re.fullmatch(r"[A-Z]{2}", c) and c not in ("XX", "T1"):
        return c
    tz = (tz or "").strip()
    if tz in UTC7_ZONES and (lang or "").lower().startswith("vi"):
        return "VN"
    return _tz_country().get(tz, "")


def record(kind: str, *, ip: str, user_agent: str, path: str = "", entry: bool = True, referrer: str = "",
           utm_source: str = "", header_country: str = "", tz: str = "", lang: str = "", ts: float | None = None) -> bool:
    """Ghi một sự kiện (view = xem trang, analyze = bấm phân tích thành công). Bỏ qua bot. Trả về đã ghi hay chưa."""
    if not settings.traffic_enabled or is_bot(user_agent):
        return False
    t = ts if ts is not None else time.time()
    local = now_vn(t)
    day = local.strftime("%Y-%m-%d")
    row = (t, day, local.hour, visitor_id(ip, user_agent, day), kind, normalize_path(path) if path else "",
           source_of(referrer, utm_source) if kind == "view" and entry else "", device_of(user_agent),
           country_of(header_country, tz, lang))
    with store._lock:
        db = store._db()
        db.execute("INSERT INTO page_events(ts, day, hour, visitor, kind, path, source, device, country) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", row)
        db.commit()
    return True


def summary(days: int = 7) -> dict:
    """Số liệu cho trang quản trị. "Khách" = mã khách không trùng trong từng ngày (cộng dồn qua các ngày)."""
    today = now_vn()
    start = (today - timedelta(days=days - 1)).strftime("%Y-%m-%d")
    pair = "(day || ':' || visitor)"
    with store._lock:
        db = store._db()

        def q(sql: str, *args):
            return db.execute(sql, (start, *args)).fetchall()

        daily = {d: (v, u) for d, v, u in q(
            f"SELECT day, COUNT(*), COUNT(DISTINCT visitor) FROM page_events WHERE day >= ? AND kind = 'view' GROUP BY day")}
        hourly = {h: (v, u) for h, v, u in q(
            f"SELECT hour, COUNT(*), COUNT(DISTINCT {pair}) FROM page_events WHERE day >= ? AND kind = 'view' GROUP BY hour")}
        pages = q(f"SELECT path, COUNT(*), COUNT(DISTINCT {pair}) FROM page_events WHERE day >= ? AND kind = 'view' "
                  "GROUP BY path ORDER BY COUNT(*) DESC LIMIT 15")

        def by(col: str, limit: int = 12):
            return q(f"SELECT {col}, COUNT(DISTINCT {pair}) AS n FROM page_events WHERE day >= ? AND kind = 'view' "
                     f"GROUP BY {col} ORDER BY n DESC LIMIT {limit}")

        sources = q(f"SELECT source, COUNT(DISTINCT {pair}) AS n FROM page_events WHERE day >= ? AND kind = 'view' "
                    "AND source != '' GROUP BY source ORDER BY n DESC LIMIT 12")  # chỉ lượt vào web đầu tiên
        devices, countries = by("device", 3), by("country")
        totals = db.execute(f"SELECT COUNT(*), COUNT(DISTINCT {pair}) FROM page_events WHERE day >= ? AND kind = 'view'",
                            (start,)).fetchone()
        viewed = db.execute(f"SELECT COUNT(DISTINCT {pair}) FROM page_events WHERE day >= ? AND kind = 'view' "
                            "AND path = '/analyze'", (start,)).fetchone()[0]
        converted = db.execute(
            f"SELECT COUNT(DISTINCT {pair}) FROM page_events a WHERE a.day >= ? AND a.kind = 'analyze' AND EXISTS "
            "(SELECT 1 FROM page_events b WHERE b.day = a.day AND b.visitor = a.visitor AND b.kind = 'view' "
            "AND b.path = '/analyze')", (start,)).fetchone()[0]
        runs = db.execute("SELECT COUNT(*) FROM page_events WHERE day >= ? AND kind = 'analyze'", (start,)).fetchone()[0]

    day_list = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days - 1, -1, -1)]
    return {
        "days": days,
        "totals": {"views": totals[0], "visitors": totals[1]},
        "daily": [{"day": d, "views": daily.get(d, (0, 0))[0], "visitors": daily.get(d, (0, 0))[1]} for d in day_list],
        "hourly": [{"hour": h, "views": hourly.get(h, (0, 0))[0], "visitors": hourly.get(h, (0, 0))[1]} for h in range(24)],
        "pages": [{"path": p, "views": v, "visitors": u} for p, v, u in pages],
        "sources": [{"name": s or DIRECT, "visitors": n} for s, n in sources],
        "devices": [{"name": s, "visitors": n} for s, n in devices],
        "countries": [{"code": s, "visitors": n} for s, n in countries],
        "funnel": {"analyze_viewers": viewed, "analyze_runners": converted, "analyze_runs": runs,
                   "rate": round(converted / viewed, 4) if viewed else None},
    }
