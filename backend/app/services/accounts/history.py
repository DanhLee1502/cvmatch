"""Lịch sử phân tích của người dùng đã đăng nhập: lưu, liệt kê, xem lại, xoá."""

import time

from app.core.config import settings
from app.db.database import db
from app.schemas.analysis import AnalysisResult


def save(user_id: int, cv_text: str, jd_text: str, result: AnalysisResult) -> int:
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO analyses(user_id, created_at, job_title, overall_score, verdict, cv_text, jd_text, result_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, time.time(), result.job_title, result.overall_score, result.verdict, cv_text, jd_text,
             result.model_dump_json()),
        )
        # Chỉ giữ N lần phân tích gần nhất
        conn.execute(
            "DELETE FROM analyses WHERE user_id = ? AND id NOT IN "
            "(SELECT id FROM analyses WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT ?)",
            (user_id, user_id, settings.history_max_per_user),
        )
        return int(cur.lastrowid)


def list_for_user(user_id: int, limit: int = 50, offset: int = 0) -> tuple[list[dict], int]:
    with db() as conn:
        rows = conn.execute(
            "SELECT id, created_at, job_title, overall_score, verdict, substr(jd_text, 1, 160) AS jd_preview "
            "FROM analyses WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
            (user_id, limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM analyses WHERE user_id = ?", (user_id,)).fetchone()[0]
    return [dict(r) for r in rows], int(total)


def get(user_id: int, analysis_id: int) -> dict | None:
    """Chỉ trả về bản ghi của chính người dùng đó."""
    with db() as conn:
        row = conn.execute("SELECT * FROM analyses WHERE id = ? AND user_id = ?", (analysis_id, user_id)).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"], "created_at": row["created_at"], "cv_text": row["cv_text"], "jd_text": row["jd_text"],
        "result": AnalysisResult.model_validate_json(row["result_json"]),
    }


def delete(user_id: int, analysis_id: int) -> bool:
    with db() as conn:
        cur = conn.execute("DELETE FROM analyses WHERE id = ? AND user_id = ?", (analysis_id, user_id))
    return cur.rowcount > 0


def delete_all(user_id: int) -> int:
    with db() as conn:
        cur = conn.execute("DELETE FROM analyses WHERE user_id = ?", (user_id,))
    return cur.rowcount
