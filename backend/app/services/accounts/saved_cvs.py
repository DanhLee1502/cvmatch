"""CV người dùng chủ động lưu vào tài khoản để dùng lại (chỉ lưu chữ đã trích, không lưu file gốc)."""

import time

from app.core.config import settings
from app.db.database import db


class SavedCvLimitError(Exception):
    """Đã lưu đủ số CV tối đa — người dùng phải xoá bớt hoặc lưu đè lên một CV cùng tên."""


def _item(row) -> dict:
    return {"id": row["id"], "name": row["name"], "char_count": row["char_count"],
            "created_at": row["created_at"], "updated_at": row["updated_at"]}


def list_for_user(user_id: int) -> list[dict]:
    with db() as conn:
        rows = conn.execute(
            "SELECT id, name, length(cv_text) AS char_count, created_at, updated_at FROM saved_cvs "
            "WHERE user_id = ? ORDER BY updated_at DESC, id DESC", (user_id,),
        ).fetchall()
    return [_item(r) for r in rows]


def get(user_id: int, cv_id: int) -> dict | None:
    """Chỉ trả về CV của chính người dùng đó."""
    with db() as conn:
        row = conn.execute(
            "SELECT id, name, cv_text, length(cv_text) AS char_count, created_at, updated_at FROM saved_cvs "
            "WHERE id = ? AND user_id = ?", (cv_id, user_id),
        ).fetchone()
    if row is None:
        return None
    return {**_item(row), "cv_text": row["cv_text"]}


def save(user_id: int, name: str, cv_text: str) -> dict:
    """Lưu CV mới; nếu đã có CV cùng tên (không phân biệt hoa thường) thì ghi đè nội dung."""
    name = " ".join(name.split())[:100]
    now = time.time()
    with db() as conn:
        same = conn.execute("SELECT id FROM saved_cvs WHERE user_id = ? AND lower(name) = lower(?)",
                            (user_id, name)).fetchone()
        if same is not None:
            conn.execute("UPDATE saved_cvs SET name = ?, cv_text = ?, updated_at = ? WHERE id = ?",
                         (name, cv_text, now, same["id"]))
            cv_id = int(same["id"])
        else:
            count = conn.execute("SELECT COUNT(*) FROM saved_cvs WHERE user_id = ?", (user_id,)).fetchone()[0]
            if count >= settings.saved_cvs_max_per_user:
                cv_id = None  # báo lỗi sau khi ra khỏi giao dịch (chưa ghi gì nên không có gì bị rollback)
            else:
                cur = conn.execute(
                    "INSERT INTO saved_cvs(user_id, name, cv_text, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (user_id, name, cv_text, now, now),
                )
                cv_id = int(cur.lastrowid)
    if cv_id is None:
        raise SavedCvLimitError(
            f"Bạn đã lưu {settings.saved_cvs_max_per_user} CV (tối đa). Hãy xoá bớt ở trang Tài khoản, "
            "hoặc lưu với tên trùng một CV cũ để ghi đè."
        )
    saved = get(user_id, cv_id)
    assert saved is not None
    return saved


def delete(user_id: int, cv_id: int) -> bool:
    with db() as conn:
        cur = conn.execute("DELETE FROM saved_cvs WHERE id = ? AND user_id = ?", (cv_id, user_id))
    return cur.rowcount > 0
