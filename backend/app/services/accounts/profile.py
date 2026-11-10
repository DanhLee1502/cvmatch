"""Hồ sơ người dùng: tên, giới thiệu bản thân, mục tiêu, định hướng nghề nghiệp, ảnh đại diện."""

import time

import pymupdf

from app.db.database import db
from app.services.accounts.auth import AuthError

MAX_NAME = 100
MAX_TEXT = 2000
AVATAR_MAX_UPLOAD = 5 * 1024 * 1024   # ảnh gốc gửi lên (frontend đã thu nhỏ, đây chỉ là giới hạn an toàn)
AVATAR_EDGE = 512                     # cạnh lớn nhất của ảnh lưu lại
AVATAR_MAX_SOURCE_PIXELS = 40_000_000  # chặn ảnh "bom giải nén" (kích thước khai báo cực lớn)

FIELDS = ("about", "goals", "career_direction")


def _clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    return "".join(ch for ch in text if ch in "\n\t" or ord(ch) >= 32)


def get_profile(user_id: int) -> dict[str, str]:
    with db() as conn:
        row = conn.execute("SELECT about, goals, career_direction FROM user_profiles WHERE user_id = ?",
                           (user_id,)).fetchone()
    return {f: (row[f] if row else "") for f in FIELDS}


def update_profile(user_id: int, name: str, about: str, goals: str, career_direction: str) -> dict[str, str]:
    name = " ".join(name.split())
    if len(name) > MAX_NAME:
        raise AuthError(f"Tên tối đa {MAX_NAME} ký tự.")
    values = {f: _clean_text(v) for f, v in zip(FIELDS, (about, goals, career_direction))}
    if any(len(v) > MAX_TEXT for v in values.values()):
        raise AuthError(f"Mỗi mục tối đa {MAX_TEXT} ký tự.")
    with db() as conn:
        conn.execute("UPDATE users SET name = ? WHERE id = ?", (name, user_id))
        conn.execute(
            "INSERT INTO user_profiles(user_id, about, goals, career_direction, updated_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET about = excluded.about, goals = excluded.goals, "
            "career_direction = excluded.career_direction, updated_at = excluded.updated_at",
            (user_id, values["about"], values["goals"], values["career_direction"], time.time()))
    return values


# ---------- Ảnh đại diện ----------

def _reencode(data: bytes) -> bytes:
    """Giải mã rồi mã hoá lại thành JPEG vuông (cắt giữa): bỏ mọi dữ liệu lạ/EXIF (vị trí GPS…) trong file gốc."""
    if not data or len(data) > AVATAR_MAX_UPLOAD:
        raise AuthError("Ảnh tối đa 5MB.")
    if not (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")):
        raise AuthError("Chỉ nhận ảnh JPG, PNG hoặc WEBP.")
    from app.services.image_guard import image_size

    size = image_size(data)  # đọc từ header, chưa giải mã: chặn ảnh "bom" trước khi PyMuPDF cấp phát bộ nhớ
    if size is None or size[0] * size[1] > AVATAR_MAX_SOURCE_PIXELS or min(size) < 16:
        raise AuthError("Kích thước ảnh không phù hợp (tối đa khoảng 25 megapixel).")
    try:
        pix = pymupdf.Pixmap(data)
        if pix.width * pix.height > AVATAR_MAX_SOURCE_PIXELS or min(pix.width, pix.height) < 16:
            raise AuthError("Kích thước ảnh không phù hợp.")
        if pix.alpha:
            pix = pymupdf.Pixmap(pix, 0)  # bỏ kênh trong suốt (JPEG không hỗ trợ)
        if pix.colorspace is None or pix.colorspace.n != 3:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        side = min(pix.width, pix.height)
        x0, y0 = (pix.width - side) // 2, (pix.height - side) // 2
        square = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, side, side), False)
        pix.set_origin(-x0, -y0)  # dời ảnh để vùng giữa nằm ở (0, 0) rồi chép sang ảnh vuông
        square.copy(pix, pymupdf.IRect(0, 0, side, side))
        target = min(AVATAR_EDGE, side)
        out = pymupdf.Pixmap(square, target, target, None) if target < side else square
        return out.tobytes("jpg", jpg_quality=85)
    except AuthError:
        raise
    except Exception as e:
        raise AuthError("Không đọc được ảnh này. Hãy thử ảnh khác.") from e


def set_avatar(user_id: int, data: bytes) -> float:
    jpeg = _reencode(data)
    now = time.time()
    with db() as conn:
        conn.execute("INSERT INTO user_avatars(user_id, data, updated_at) VALUES (?, ?, ?) "
                     "ON CONFLICT(user_id) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at",
                     (user_id, jpeg, now))
    return now


def get_avatar(user_id: int) -> tuple[bytes, float] | None:
    with db() as conn:
        row = conn.execute("SELECT data, updated_at FROM user_avatars WHERE user_id = ?", (user_id,)).fetchone()
    return (bytes(row["data"]), row["updated_at"]) if row else None


def avatar_version(user_id: int) -> float | None:
    with db() as conn:
        row = conn.execute("SELECT updated_at FROM user_avatars WHERE user_id = ?", (user_id,)).fetchone()
    return row["updated_at"] if row else None


def delete_avatar(user_id: int) -> None:
    with db() as conn:
        conn.execute("DELETE FROM user_avatars WHERE user_id = ?", (user_id,))
