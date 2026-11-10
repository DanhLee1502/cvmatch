"""Đăng ký, đăng nhập, phiên đăng nhập. Mã phiên gốc chỉ nằm trong cookie; CSDL lưu bản băm SHA-256."""

import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from dataclasses import dataclass

from app.core.config import settings
from app.db.database import db
from app.services.accounts.passwords import DUMMY_HASH, hash_password, verify_password

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CODE = re.compile(r"[0-9]{6}")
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


def _hash_code(user_id: int, code: str) -> str:
    return hmac.new(settings.usage_ip_salt.encode(), f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


def create_password_reset_code(email: str) -> tuple[User, str] | None:
    """Tạo mã 6 số (thay mã cũ). Trả về (người dùng, mã gốc), hoặc None nếu email chưa đăng ký."""
    now = time.time()
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (normalize_email(email),)).fetchone()
        if row is None:
            return None
        code = f"{secrets.randbelow(1_000_000):06d}"
        conn.execute("DELETE FROM password_reset_codes WHERE user_id = ? OR expires_at < ?", (row["id"], now))
        conn.execute("INSERT INTO password_reset_codes(user_id, code_hash, attempts, created_at, expires_at) VALUES (?, ?, 0, ?, ?)",
                     (row["id"], _hash_code(row["id"], code), now, now + settings.password_reset_ttl_min * 60))
    return _user(row), code


def _match_code(email: str, code: str) -> sqlite3.Row | None:
    """Trả về bản ghi mã nếu đúng; mỗi lần gọi tốn một lượt thử. Không raise trong khối with: lỗi sẽ huỷ lượt thử vừa ghi."""
    code = code.strip()
    if not _CODE.fullmatch(code):
        return None
    now = time.time()
    with db() as conn:
        row = conn.execute(
            "SELECT c.user_id, c.code_hash FROM password_reset_codes c JOIN users u ON u.id = c.user_id "
            "WHERE u.email = ? AND c.expires_at > ?", (normalize_email(email), now)).fetchone()
        if row is None:
            return None
        # Ghi lượt thử trước khi so mã: nhiều request song song cũng không vượt được giới hạn
        reserved = conn.execute(
            "UPDATE password_reset_codes SET attempts = attempts + 1 WHERE user_id = ? AND attempts < ? AND expires_at > ?",
            (row["user_id"], settings.password_reset_max_attempts, now)).rowcount == 1
        if not reserved:
            conn.execute("DELETE FROM password_reset_codes WHERE user_id = ?", (row["user_id"],))
            return None
    return row if hmac.compare_digest(row["code_hash"], _hash_code(row["user_id"], code)) else None


def _invalid_code() -> AuthError:
    return AuthError("Mã xác nhận không đúng hoặc đã hết hạn. Hãy kiểm tra lại hoặc gửi mã mới.", 401)


def verify_reset_code(email: str, code: str) -> None:
    """Kiểm tra mã trước khi cho nhập mật khẩu mới. Mã vẫn còn hiệu lực cho bước đổi mật khẩu."""
    row = _match_code(email, code)
    if row is None:
        raise _invalid_code()
    with db() as conn:  # nhập đúng không tính là một lần sai
        conn.execute("UPDATE password_reset_codes SET attempts = attempts - 1 WHERE user_id = ? AND attempts > 0", (row["user_id"],))


def reset_password_with_code(email: str, code: str, new_password: str) -> None:
    """Đặt mật khẩu mới bằng mã trong email, rồi đăng xuất mọi thiết bị. Sai mã → AuthError 401 (như nhau cho mọi trường hợp)."""
    _check_password(new_password, normalize_email(email))  # kiểm tra trước: mật khẩu yếu không làm mất lượt nhập mã
    row = _match_code(email, code)
    if row is None:
        raise _invalid_code()
    pw_hash = hash_password(new_password)
    with db() as conn:
        # DELETE có điều kiện: hai request cùng mã thì chỉ một request dùng được
        consumed = conn.execute("DELETE FROM password_reset_codes WHERE user_id = ? AND code_hash = ?",
                                (row["user_id"], row["code_hash"])).rowcount == 1
        if consumed:
            # Turso chạy từng câu riêng (không gộp giao dịch): xoá phiên TRƯỚC — lỗi mạng giữa chừng thì cùng lắm
            # người dùng phải đăng nhập lại, không bao giờ để mật khẩu mới đi kèm phiên cũ còn sống.
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (row["user_id"],))
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (pw_hash, row["user_id"]))
    if not consumed:
        raise _invalid_code()


def _check_email(email: str) -> str:
    email = normalize_email(email)
    if not _EMAIL.match(email) or len(email) > 254:
        raise AuthError("Email không hợp lệ.")
    return email


# ---------- Đổi email: mã gửi về email cũ ----------

def _hash_email_code(user_id: int, new_email: str, code: str) -> str:
    # Gắn cả email mới vào mã: mã của yêu cầu này không dùng được cho email khác
    return hmac.new(settings.usage_ip_salt.encode(), f"email:{user_id}:{new_email}:{code}".encode(), hashlib.sha256).hexdigest()


def create_email_change_code(user: User, password: str, new_email: str) -> tuple[str, str, bool]:
    """Kiểm tra mật khẩu và email mới, tạo mã 6 số (thay yêu cầu cũ). Trả về (email mới, mã gốc, email mới đã có tài
    khoản?). Mã phải gửi tới EMAIL MỚI để chứng minh người dùng sở hữu nó. Email mới đã có tài khoản: vẫn tạo yêu cầu
    như thường (trả lời giống hệt, không dò được email nào đã đăng ký) nhưng nơi gọi KHÔNG gửi mã. Sai mật khẩu → 401."""
    new_email = _check_email(new_email)
    authenticate(user.email, password)
    if new_email == user.email:
        raise AuthError("Email mới phải khác email hiện tại.")
    now = time.time()
    code = _new_code()
    with db() as conn:
        taken = conn.execute("SELECT 1 FROM users WHERE email = ?", (new_email,)).fetchone() is not None
        conn.execute("DELETE FROM email_change_codes WHERE user_id = ? OR expires_at < ?", (user.id, now))
        conn.execute("INSERT INTO email_change_codes(user_id, new_email, code_hash, attempts, created_at, expires_at) "
                     "VALUES (?, ?, ?, 0, ?, ?)",
                     (user.id, new_email, _hash_email_code(user.id, new_email, code), now,
                      now + settings.password_reset_ttl_min * 60))
    return new_email, code, taken


def pending_email_change(user_id: int) -> str | None:
    with db() as conn:
        row = conn.execute("SELECT new_email FROM email_change_codes WHERE user_id = ? AND expires_at > ?",
                           (user_id, time.time())).fetchone()
    return row["new_email"] if row else None


def cancel_email_change(user_id: int) -> None:
    with db() as conn:
        conn.execute("DELETE FROM email_change_codes WHERE user_id = ?", (user_id,))


def confirm_email_change(user: User, code: str, keep_token: str | None) -> User:
    """Nhập đúng mã → đổi email, đăng xuất các thiết bị khác (giữ phiên đang dùng). Sai/hết hạn → AuthError 401."""
    code = code.strip()
    now = time.time()
    with db() as conn:
        row = conn.execute("SELECT new_email, code_hash FROM email_change_codes WHERE user_id = ? AND expires_at > ?",
                           (user.id, now)).fetchone()
        reserved = row is not None and _CODE.fullmatch(code) is not None and conn.execute(
            "UPDATE email_change_codes SET attempts = attempts + 1 WHERE user_id = ? AND attempts < ?",
            (user.id, settings.password_reset_max_attempts)).rowcount == 1
        if row is not None and not reserved and _CODE.fullmatch(code):
            conn.execute("DELETE FROM email_change_codes WHERE user_id = ?", (user.id,))  # hết lượt thử
    if not reserved or not hmac.compare_digest(row["code_hash"], _hash_email_code(user.id, row["new_email"], code)):
        raise AuthError("Mã xác nhận không đúng hoặc đã hết hạn. Hãy kiểm tra lại hoặc gửi mã mới.", 401)

    keep = _hash_token(keep_token) if keep_token else ""
    try:
        with db() as conn:
            consumed = conn.execute("DELETE FROM email_change_codes WHERE user_id = ? AND code_hash = ?",
                                    (user.id, row["code_hash"])).rowcount == 1
            if consumed:
                conn.execute("UPDATE users SET email = ? WHERE id = ?", (row["new_email"], user.id))
                conn.execute("DELETE FROM sessions WHERE user_id = ? AND token_hash != ?", (user.id, keep))
                conn.execute("DELETE FROM password_reset_codes WHERE user_id = ?", (user.id,))
    except sqlite3.IntegrityError as e:  # có người vừa đăng ký email này
        raise AuthError("Email này đã được dùng cho một tài khoản khác.", 409) from e
    if not consumed:
        raise AuthError("Mã xác nhận không đúng hoặc đã hết hạn. Hãy kiểm tra lại hoặc gửi mã mới.", 401)
    return User(id=user.id, email=row["new_email"], name=user.name, created_at=user.created_at)


def register(email: str, password: str, name: str = "") -> User:
    email = _check_email(email)
    _check_password(password, email)
    pw_hash = hash_password(password)
    try:
        with db() as conn:
            cur = conn.execute("INSERT INTO users(email, password_hash, name, created_at) VALUES (?, ?, ?, ?)",
                               (email, pw_hash, name.strip()[:100], time.time()))
            row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    except sqlite3.IntegrityError as e:
        # Không khẳng định "email đã đăng ký"; số lần thử bị giới hạn theo IP (routes/auth.py) nên khó dò hàng loạt
        raise AuthError("Không tạo được tài khoản với email này. Nếu bạn đã đăng ký trước đây, hãy đăng nhập "
                        "hoặc dùng \"Quên mật khẩu\".", 409) from e
    return _user(row)


# ---------- Đăng ký có xác minh email ----------

def email_registered(email: str) -> bool:
    with db() as conn:
        return conn.execute("SELECT 1 FROM users WHERE email = ?", (normalize_email(email),)).fetchone() is not None


def _reg_code_hash(email: str, code: str) -> str:
    return hmac.new(settings.usage_ip_salt.encode(), f"reg:{email}:{code}".encode(), hashlib.sha256).hexdigest()


def _new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def check_registration_input(email: str, password: str) -> str:
    email = _check_email(email)
    _check_password(password, email)
    return email


def start_registration(email: str, password: str, name: str = "") -> tuple[str, str | None]:
    """Bước 1: kiểm tra dữ liệu, lưu yêu cầu chờ xác minh. Trả về (email chuẩn hoá, mã gốc) — mã là None nếu email đã có
    tài khoản (nơi gọi gửi thư "bạn đã có tài khoản" thay vì mã; người gọi API không phân biệt được hai trường hợp)."""
    email = _check_email(email)
    _check_password(password, email)
    pw_hash = hash_password(password)  # băm cả khi email đã có tài khoản: thời gian phản hồi như nhau
    now = time.time()
    with db() as conn:
        conn.execute("DELETE FROM pending_registrations WHERE expires_at < ?", (now,))
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            return email, None
        code = _new_code()
        conn.execute("DELETE FROM pending_registrations WHERE email = ?", (email,))
        conn.execute("INSERT INTO pending_registrations(email, password_hash, name, code_hash, attempts, created_at, "
                     "expires_at) VALUES (?, ?, ?, ?, 0, ?, ?)",
                     (email, pw_hash, name.strip()[:100], _reg_code_hash(email, code), now,
                      now + settings.register_code_ttl_min * 60))
    return email, code


def renew_registration_code(email: str) -> tuple[str, str | None]:
    """Gửi lại mã: mã mới thay mã cũ, lượt nhập sai và hạn dùng được làm mới. None nếu không có yêu cầu nào đang chờ
    (đã hết hạn, hoặc email đã có tài khoản — khi đó nơi gọi gửi lại thư "bạn đã có tài khoản")."""
    email = normalize_email(email)
    now = time.time()
    with db() as conn:
        if not conn.execute("SELECT 1 FROM pending_registrations WHERE email = ? AND expires_at > ?",
                            (email, now)).fetchone():
            return email, None
        code = _new_code()
        conn.execute("UPDATE pending_registrations SET code_hash = ?, attempts = 0, expires_at = ? WHERE email = ?",
                     (_reg_code_hash(email, code), now + settings.register_code_ttl_min * 60, email))
    return email, code


def complete_registration(email: str, code: str, password: str) -> User:
    """Bước 2: đúng mã VÀ đúng mật khẩu đã nhập ở bước 1 → tạo tài khoản. Sai / hết hạn / quá số lần → AuthError 401.
    Phải kèm mật khẩu: nếu không, người khác gửi đăng ký trùng email (mật khẩu của họ) sẽ thay yêu cầu chờ; chủ email
    nhập mã mới thì tài khoản được tạo với mật khẩu của kẻ kia (chiếm tài khoản trước khi nó tồn tại)."""
    email = normalize_email(email)
    code = code.strip()
    invalid = AuthError("Mã xác nhận không đúng hoặc đã hết hạn. Hãy kiểm tra lại hoặc bấm \"Gửi lại mã\".", 401)
    if not _CODE.fullmatch(code):
        raise invalid
    now = time.time()
    with db() as conn:
        row = conn.execute("SELECT * FROM pending_registrations WHERE email = ? AND expires_at > ?",
                           (email, now)).fetchone()
        if row is None:
            raise invalid
        # Ghi lượt thử trước khi so mã (nhiều request song song cũng không vượt giới hạn); hết lượt → huỷ yêu cầu
        reserved = conn.execute("UPDATE pending_registrations SET attempts = attempts + 1 "
                                "WHERE email = ? AND attempts < ?",
                                (email, settings.password_reset_max_attempts)).rowcount == 1
        if not reserved:
            conn.execute("DELETE FROM pending_registrations WHERE email = ?", (email,))
    if not reserved or not hmac.compare_digest(row["code_hash"], _reg_code_hash(email, code)):
        raise invalid
    if not verify_password(password, row["password_hash"]):
        raise AuthError("Mật khẩu không khớp với mật khẩu bạn vừa đặt khi đăng ký. Hãy quay lại bước trước và đăng ký "
                        "lại nếu bạn đã quên.", 401)
    try:
        with db() as conn:
            cur = conn.execute("INSERT INTO users(email, password_hash, name, created_at) VALUES (?, ?, ?, ?)",
                               (email, row["password_hash"], row["name"], now))
            user_row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
            conn.execute("DELETE FROM pending_registrations WHERE email = ?", (email,))
    except sqlite3.IntegrityError as e:  # vừa có tài khoản khác tạo bằng email này
        raise AuthError("Email này đã có tài khoản. Hãy đăng nhập hoặc dùng \"Quên mật khẩu\".", 409) from e
    return _user(user_row)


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
        conn.execute("DELETE FROM password_reset_codes WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM email_change_codes WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM user_profiles WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM user_avatars WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM analyses WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM saved_cvs WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM applications WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM consents WHERE subject = ?", (f"user:{user_id}",))
        conn.execute("DELETE FROM feedback WHERE user_id = ?", (user_id,))
        row = conn.execute("SELECT email FROM users WHERE id = ?", (user_id,)).fetchone()
        if row:
            conn.execute("DELETE FROM pending_registrations WHERE email = ?", (row["email"],))
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
