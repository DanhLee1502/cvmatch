"""Mục 8 — phản hồi của người dùng về kết quả ("có hữu ích không?") và thống kê cho trang quản trị."""

import time

from app.db.database import db

RATINGS = ("helpful", "not_helpful")


def add(rating: str, comment: str, page: str, user_id: int | None, analysis_id: int | None) -> int:
    with db() as conn:
        # Chỉ gắn analysis_id nếu lần phân tích đó thuộc về chính người gửi (không để lộ/gắn nhầm của người khác)
        if analysis_id is not None:
            owner = conn.execute("SELECT user_id FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            if owner is None or user_id is None or owner["user_id"] != user_id:
                analysis_id = None
        cur = conn.execute(
            "INSERT INTO feedback(created_at, user_id, analysis_id, rating, comment, page) VALUES (?, ?, ?, ?, ?, ?)",
            (time.time(), user_id, analysis_id, rating, comment.strip()[:1000], page[:100]),
        )
        return int(cur.lastrowid)


def overview(days: int) -> dict:
    since = time.time() - days * 86400
    with db() as conn:
        users_total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        users_new = conn.execute("SELECT COUNT(*) FROM users WHERE created_at >= ?", (since,)).fetchone()[0]
        saved = conn.execute("SELECT COUNT(*) FROM analyses WHERE created_at >= ?", (since,)).fetchone()[0]
        counts = dict(conn.execute("SELECT rating, COUNT(*) FROM feedback WHERE created_at >= ? GROUP BY rating",
                                   (since,)).fetchall())
        recent = conn.execute(
            "SELECT f.id, f.created_at, f.rating, f.comment, f.page, f.analysis_id, u.email FROM feedback f "
            "LEFT JOIN users u ON u.id = f.user_id WHERE f.created_at >= ? ORDER BY f.created_at DESC LIMIT 50",
            (since,)).fetchall()
    return {
        "users_total": users_total,
        "users_new": users_new,
        "analyses_saved": saved,
        "feedback": {"helpful": counts.get("helpful", 0), "not_helpful": counts.get("not_helpful", 0)},
        "recent_feedback": [dict(r) for r in recent],
    }
