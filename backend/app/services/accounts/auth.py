"""Đăng ký, đăng nhập, phiên đăng nhập. Mã phiên gốc chỉ nằm trong cookie; CSDL lưu bản băm SHA-256."""

import hashlib
import re
import secrets
import sqlite3
import time
from dataclasses import dataclass

from app.core.config import settings
from app.db.database import db
from app.services.accounts.passwords import DUMMY_HASH, hash_password, verify_password

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8
MAX_PASSWORD = 128


class AuthError(Exception):
    """Lỗi hiển thị được cho người dùng (message tiếng Việt)."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class User:
    id: int
    email: str
    name: str
    created_at: float


def _user(row: sqlite3.Row) -> User:
    return User(id=row["id"], email=row["email"], name=row["name"], created_at=row["created_at"])


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _check_password(password: str, email: str) -> None:
    if not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
        raise AuthError(f"Mật khẩu cần từ {MIN_PASSWORD} đến {MAX_PASSWORD} ký tự.")
    if password.strip().lower() == email or password.isdigit() and len(set(password)) <= 2:
        raise AuthError("Mật khẩu quá dễ đoán, hãy chọn mật khẩu khác.")


def change_password(user: User, current_password: str, new_password: str, keep_token: str | None) -> None:
    """Đổi mật khẩu: kiểm tra mật khẩu hiện tại, rồi đăng xuất mọi thiết bị khác (giữ phiên đang dùng)."""
    authenticate(user.email, current_password)  # sai → AuthError 401
    if new_password == current_password:
        raise AuthError("Mật khẩu mới phải khác mật khẩu hiện tại.")
    _check_password(new_password, user.email)
    keep = _hash_token(keep_token) if keep_token else ""
    with db() as conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_password), user.id))
        conn.execute("DELETE FROM sessions WHERE user_id = ? AND token_hash != ?", (user.id, keep))


def create_password_reset(email: str) -> tuple[User, str] | None:
    """Tạo mã đặt lại mật khẩu (thay mã cũ). Trả về (người dùng, mã gốc), hoặc None nếu email chưa đăng ký."""
    now = time.time()
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (normalize_email(email),)).fetchone()
        if row is None:
            return None
        token = secrets.token_urlsafe(32)
        conn.execute("DELETE FROM password_resets WHERE user_id = ? OR expires_at < ?", (row["id"], now))
        conn.execute("INSERT INTO password_resets(token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                     (_hash_token(token), row["id"], now, now + settings.password_reset_ttl_min * 60))
    return _user(row), token


def reset_password(token: str, new_password: str) -> None:
    """Đặt mật khẩu mới bằng mã trong email, rồi đăng xuất mọi thiết bị. Mã chỉ dùng được một lần."""
    invalid = AuthError("Liên kết đặt lại mật khẩu không hợp lệ hoặc đã hết hạn. Hãy yêu cầu liên kết mới.")
    if not token or len(token) > 200:
        raise invalid
    token_hash, now = _hash_token(token), time.time()
    with db() as conn:
        row = conn.execute(
            "SELECT u.id, u.email FROM password_resets r JOIN users u ON u.id = r.user_id "
            "WHERE r.token_hash = ? AND r.expires_at > ?", (token_hash, now)).fetchone()
    if row is None:
        raise invalid
    _check_password(new_password, row["email"])  # kiểm tra trước khi tiêu mã: nhập mật khẩu yếu thì vẫn thử lại được
    pw_hash = hash_password(new_password)
    with db() as conn:
        # DELETE có điều kiện là bước giữ chỗ: hai request cùng mã thì chỉ một request xoá được
        if conn.execute("DELETE FROM password_resets WHERE token_hash = ? AND expires_at > ?", (token_hash, now)).rowcount != 1:
            raise invalid
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (pw_hash, row["id"]))
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (row["id"],))
        conn.execute("DELETE FROM password_resets WHERE user_id = ?", (row["id"],))


def register(email: str, password: str, name: str = "") -> User:
    email = normalize_email(email)
    if not _EMAIL.match(email) or len(email) > 254:
        raise AuthError("Email không hợp lệ.")
    _check_password(password, email)
    pw_hash = hash_password(password)
    try:
        with db() as conn:
            cur = conn.execute("INSERT INTO users(email, password_hash, name, created_at) VALUES (?, ?, ?, ?)",
                               (email, pw_hash, name.strip()[:100], time.time()))
            row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    except sqlite3.IntegrityError as e:
        raise AuthError("Email này đã được đăng ký. Hãy đăng nhập.", 409) from e
    return _user(row)


def authenticate(email: str, password: str) -> User:
    """Sai email hay sai mật khẩu đều trả cùng một thông báo (không lộ email nào đã đăng ký)."""
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (normalize_email(email),)).fetchone()
    if row is None:
        verify_password(password, DUMMY_HASH)  # giữ thời gian phản hồi tương đương
        raise AuthError("Email hoặc mật khẩu không đúng.", 401)
    if not verify_password(password, row["password_hash"]):
        raise AuthError("Email hoặc mật khẩu không đúng.", 401)
    return _user(row)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: int) -> tuple[str, float]:
    """Trả về (mã phiên gốc để đặt vào cookie, thời điểm hết hạn)."""
    token = secrets.token_urlsafe(32)
    now = time.time()
    expires = now + settings.session_days * 86400
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))  # dọn phiên hết hạn
        conn.execute("INSERT INTO sessions(token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                     (_hash_token(token), user_id, now, expires))
    return token, expires


def user_from_session(token: str | None) -> User | None:
    if not token or len(token) > 200:
        return None
    with db() as conn:
        row = conn.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ? AND s.expires_at > ?",
            (_hash_token(token), time.time()),
        ).fetchone()
    return _user(row) if row else None


def delete_session(token: str | None) -> None:
    if token:
        with db() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(token),))


def delete_account(user_id: int) -> None:
    """Xoá tài khoản cùng mọi phiên và lịch sử. Xoá rõ từng bảng thay vì chỉ dựa vào ON DELETE CASCADE
    (CSDL trên mạng như Turso không chắc bật khoá ngoại)."""
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM password_resets WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM analyses WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM consents WHERE subject = ?", (f"user:{user_id}",))
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
