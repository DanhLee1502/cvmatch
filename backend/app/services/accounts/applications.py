"""Theo dõi đơn ứng tuyển: người dùng tự ghi các công việc đã/định nộp (công ty, vị trí, link tin, trạng thái, ngày nộp,
ghi chú, điểm phù hợp nếu đã phân tích). Không gọi AI, không tự lấy tin từ trang tuyển dụng — chỉ lưu những gì người
dùng nhập."""

import time

from app.core.config import settings
from app.db.database import db

STATUSES = ("saved", "applied", "interview", "offer", "rejected")
FIELDS = ("company", "position", "job_url", "status", "applied_on", "notes", "analysis_id", "score")


class ApplicationLimitError(Exception):
    """Đã lưu đủ số đơn tối đa."""


def _item(row) -> dict:
    return {k: row[k] for k in ("id", *FIELDS, "created_at", "updated_at")}


def list_for_user(user_id: int) -> list[dict]:
    with db() as conn:
        rows = conn.execute(f"SELECT id, {', '.join(FIELDS)}, created_at, updated_at FROM applications "
                            "WHERE user_id = ? ORDER BY updated_at DESC, id DESC", (user_id,)).fetchall()
    return [_item(r) for r in rows]


def get(user_id: int, app_id: int) -> dict | None:
    with db() as conn:
        row = conn.execute(f"SELECT id, {', '.join(FIELDS)}, created_at, updated_at FROM applications "
                           "WHERE id = ? AND user_id = ?", (app_id, user_id)).fetchone()
    return _item(row) if row else None


def _analysis_belongs(conn, user_id: int, analysis_id: int | None) -> int | None:
    """Chỉ gắn lần phân tích của chính người dùng (không trỏ sang lịch sử người khác)."""
    if analysis_id is None:
        return None
    row = conn.execute("SELECT 1 FROM analyses WHERE id = ? AND user_id = ?", (analysis_id, user_id)).fetchone()
    return analysis_id if row else None


def create(user_id: int, data: dict) -> dict:
    now = time.time()
    with db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM applications WHERE user_id = ?", (user_id,)).fetchone()[0]
        if count >= settings.applications_max_per_user:
            new_id = None
        else:
            values = {**data, "analysis_id": _analysis_belongs(conn, user_id, data.get("analysis_id"))}
            cur = conn.execute(
                f"INSERT INTO applications(user_id, {', '.join(FIELDS)}, created_at, updated_at) "
                f"VALUES (?, {', '.join('?' for _ in FIELDS)}, ?, ?)",
                (user_id, *(values.get(k) for k in FIELDS), now, now))
            new_id = int(cur.lastrowid)
    if new_id is None:
        raise ApplicationLimitError(f"Bạn đã lưu {settings.applications_max_per_user} đơn ứng tuyển (tối đa). "
                                    "Hãy xoá bớt các đơn cũ.")
    item = get(user_id, new_id)
    assert item is not None
    return item


def update(user_id: int, app_id: int, changes: dict) -> dict | None:
    changes = {k: v for k, v in changes.items() if k in FIELDS}
    if not changes:
        return get(user_id, app_id)
    with db() as conn:
        if "analysis_id" in changes:
            changes["analysis_id"] = _analysis_belongs(conn, user_id, changes["analysis_id"])
        sets = ", ".join(f"{k} = ?" for k in changes)
        cur = conn.execute(f"UPDATE applications SET {sets}, updated_at = ? WHERE id = ? AND user_id = ?",
                           (*changes.values(), time.time(), app_id, user_id))
    return get(user_id, app_id) if cur.rowcount else None


def delete(user_id: int, app_id: int) -> bool:
    with db() as conn:
        cur = conn.execute("DELETE FROM applications WHERE id = ? AND user_id = ?", (app_id, user_id))
    return cur.rowcount > 0
