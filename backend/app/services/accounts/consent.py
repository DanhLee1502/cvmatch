"""Ghi nhận sự đồng ý của người dùng: lần đầu đồng ý mỗi phiên bản điều khoản được lưu kèm thời điểm."""

import time

from app.core.config import settings
from app.db.database import db

CONSENT_HEADER = "x-cvmatch-consent"
CONSENT_REQUIRED_MESSAGE = ("Bạn cần đồng ý với Điều khoản sử dụng và Chính sách quyền riêng tư trước khi gửi CV "
                            "hoặc câu hỏi tới AI.")


GUEST_KEEP_S = 365 * 86400  # bản ghi đồng ý của khách (IP đã băm) giữ 12 tháng — xem trang /privacy
_PURGE_EVERY_S = 86400
_last_purge = 0.0


def record(subject: str, kind: str, version: str | None = None) -> None:
    """Lưu lần đồng ý đầu tiên (subject, kind, version); các lần sau giữ nguyên thời điểm cũ."""
    global _last_purge
    now = time.time()
    with db() as conn:
        conn.execute("INSERT OR IGNORE INTO consents(ts, subject, kind, version) VALUES (?, ?, ?, ?)",
                     (now, subject, kind, version or settings.consent_version))
        if now - _last_purge > _PURGE_EVERY_S:
            conn.execute("DELETE FROM consents WHERE subject NOT LIKE 'user:%' AND ts < ?", (now - GUEST_KEEP_S,))
            _last_purge = now


def has_valid_header(value: str | None) -> bool:
    return (value or "").strip() == settings.consent_version
