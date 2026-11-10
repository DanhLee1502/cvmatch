"""Mục 6 — tài khoản: đăng ký, đăng nhập, đăng xuất, thông tin, xoá tài khoản (mount tại /api/auth)."""

import logging
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.core.auth import SESSION_COOKIE, clear_session_cookie, current_user, require_user, set_session_cookie
from app.core.config import settings
from app.core.rate_limit import client_ip, enforce, window_limit
from app.services.accounts import auth, consent, mailer, profile
from app.services.accounts.auth import AuthError, User
from app.services.usage import store

router = APIRouter()

LOGIN_WINDOW_S = 15 * 60
RESET_WINDOW_S = 60 * 60

log = logging.getLogger("cvmatch.auth")

# Kiểm tra số lần sai → kiểm mật khẩu (scrypt, chậm) → ghi lần sai là ba bước tách rời: gửi 40 request song song thì
# cả 40 đều qua bước kiểm tra trước khi lần sai đầu tiên kịp ghi. Khoá theo từng khoá đếm (IP, tài khoản) để chạy lần lượt.
_serial_locks: dict[str, threading.Lock] = {}
_serial_guard = threading.Lock()


@contextmanager
def _serial(*keys: str) -> Iterator[None]:
    with _serial_guard:
        if len(_serial_locks) > 20_000:  # dọn khoá không ai giữ (bộ nhớ không tăng mãi)
            for k in [k for k, lock in _serial_locks.items() if not lock.locked()]:
                _serial_locks.pop(k, None)
        locks = [_serial_locks.setdefault(k, threading.Lock()) for k in sorted(set(keys))]
    for lock in locks:
        lock.acquire()
    try:
        yield
    finally:
        for lock in reversed(locks):
            lock.release()


def _check_failures(keys_limits: tuple[tuple[str, int], ...], message: str) -> None:
    for key, limit in keys_limits:
        failures, oldest = store.used_since(key, time.time() - LOGIN_WINDOW_S)
        if failures >= limit:
            wait = max(60, int((oldest or time.time()) + LOGIN_WINDOW_S - time.time()))
            raise HTTPException(429, message.format(minutes=max(1, wait // 60)), headers={"Retry-After": str(wait)})


PW_LOCKED = "Nhập sai mật khẩu quá nhiều lần. Vui lòng thử lại sau {minutes} phút, hoặc dùng \"Quên mật khẩu\"."


def _password_keys(request: Request, email: str) -> tuple[tuple[str, int], ...]:
    """Kiểm mật khẩu khi đã đăng nhập (đổi mật khẩu, đổi email, xoá tài khoản): khoá cả theo IP lẫn theo tài khoản —
    người cầm phiên bị đánh cắp không đổi IP liên tục để dò mật khẩu được."""
    return ((_fail_key(request), settings.login_max_failures),
            (_account_fail_key(email), settings.login_max_failures_per_account))


def _record_failure(keys_limits: tuple[tuple[str, int], ...]) -> None:
    for key, _ in keys_limits:
        store.record_request(key, "login_fail", 1)


class RegisterRequest(BaseModel):
    email: str = Field(..., max_length=254)
    password: str = Field(..., max_length=auth.MAX_PASSWORD)
    name: str = Field("", max_length=100)
    # Đủ tuổi tối thiểu và đồng ý Điều khoản + Chính sách quyền riêng tư (ô tick trên form đăng ký)
    accept_terms: bool = False


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., max_length=auth.MAX_PASSWORD)
    new_password: str = Field(..., max_length=auth.MAX_PASSWORD)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., max_length=254)


class VerifyResetCodeRequest(BaseModel):
    email: str = Field(..., max_length=254)
    code: str = Field(..., max_length=12)


class ResetPasswordRequest(BaseModel):
    email: str = Field(..., max_length=254)
    code: str = Field(..., max_length=12)
    new_password: str = Field(..., max_length=auth.MAX_PASSWORD)


class LoginRequest(BaseModel):
    email: str = Field(..., max_length=254)
    password: str = Field(..., max_length=auth.MAX_PASSWORD)


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    created_at: float
    avatar_version: float | None = None  # thời điểm đổi ảnh đại diện gần nhất (đổi URL ảnh để trình duyệt tải lại)


class ProfileIn(BaseModel):
    name: str = Field("", max_length=profile.MAX_NAME + 50)
    about: str = Field("", max_length=profile.MAX_TEXT + 200)
    goals: str = Field("", max_length=profile.MAX_TEXT + 200)
    career_direction: str = Field("", max_length=profile.MAX_TEXT + 200)


class ProfileOut(BaseModel):
    about: str
    goals: str
    career_direction: str
    pending_email: str | None  # email mới đang chờ xác nhận mã (nếu có)


class EmailChangeRequest(BaseModel):
    new_email: str = Field(..., max_length=254)
    password: str = Field(..., max_length=auth.MAX_PASSWORD)


class EmailChangeConfirm(BaseModel):
    code: str = Field(..., max_length=12)


class RegisterPending(BaseModel):
    """Đăng ký đang chờ nhập mã gửi tới email (giống hệt nhau dù email đã có tài khoản hay chưa)."""
    verification_required: bool = True
    email: str
    code_ttl_min: int


class RegisterVerifyRequest(BaseModel):
    email: str = Field(..., max_length=254)
    code: str = Field(..., max_length=12)
    password: str = Field(..., max_length=auth.MAX_PASSWORD)  # phải khớp mật khẩu đã đặt ở bước 1


class DeleteAccountRequest(BaseModel):
    password: str = Field(..., max_length=auth.MAX_PASSWORD)


class RegisterResendRequest(BaseModel):
    email: str = Field(..., max_length=254)


def _out(user: User) -> UserOut:
    return UserOut(id=user.id, email=user.email, name=user.name, created_at=user.created_at,
                   avatar_version=profile.avatar_version(user.id))


def _start_session(response: Response, user: User) -> None:
    token, expires = auth.create_session(user.id)
    set_session_cookie(response, token, max_age=int(expires - time.time()))


def _fail_key(request: Request) -> str:
    return "loginfail:" + store.hash_ip(client_ip(request))


def _account_fail_key(email: str) -> str:
    """Đếm đăng nhập sai theo tài khoản (email đã chuẩn hoá, băm — không lưu email trong log lượt dùng)."""
    return "loginfail-acct:" + store.hash_ip(auth.normalize_email(email))


def _verification_on() -> bool:
    """Bắt buộc xác minh email khi đăng ký — trừ khi tắt bằng công tắc, hoặc máy chủ chưa gửi được email (khi đó đăng ký
    thẳng như trước để không ai bị kẹt)."""
    return settings.register_email_verification and mailer.available()


def _send_register_email(email: str, code: str | None) -> None:
    """Chạy sau khi đã trả lời (thời gian phản hồi không lộ email nào đã có tài khoản). Lỗi chỉ ghi log."""
    try:
        key = "regmail:" + store.hash_ip(email)
        sent, _ = store.used_since(key, time.time() - RESET_WINDOW_S)
        if sent >= settings.register_mail_per_hour_email:
            log.info("Bỏ qua email đăng ký: đã gửi %d thư tới địa chỉ này trong 1 giờ", sent)
            return
        store.record_request(key, "register_mail", 1)
        if code is None:
            mailer.send_register_existing(email)
        else:
            mailer.send_register_code(email, code)
    except Exception:  # noqa: BLE001
        log.exception("Không gửi được email đăng ký")


@router.post("/register", response_model=UserOut | RegisterPending, status_code=201)
def register(body: RegisterRequest, request: Request, response: Response,
             background: BackgroundTasks) -> UserOut | RegisterPending:
    # Mọi lần thử (kể cả trùng email) đều tính: chặn tạo hàng loạt tài khoản và dò xem email nào đã đăng ký
    enforce("register:" + store.hash_ip(client_ip(request)), settings.register_per_hour_ip, RESET_WINDOW_S,
            "Bạn đã thử đăng ký nhiều lần. Vui lòng thử lại sau {minutes} phút.")
    if settings.require_consent and not body.accept_terms:
        raise HTTPException(400, "Bạn cần xác nhận đủ 16 tuổi và đồng ý Điều khoản sử dụng, Chính sách quyền riêng tư.")
    if _verification_on():
        try:
            email = auth.check_registration_input(body.email, body.password)
            # Mỗi lần tạo mã mới có thêm 5 lượt đoán → giới hạn số mã cho MỘT email (đổi IP không tạo thêm được)
            issue_key = "regcode:" + store.hash_ip(email)
            issued, _ = store.used_since(issue_key, time.time() - RESET_WINDOW_S)
            if issued < settings.register_codes_per_hour_email:
                store.record_request(issue_key, "register_code", 1)
                email, code = auth.start_registration(body.email, body.password, body.name)
                background.add_task(_send_register_email, email, code)
        except AuthError as e:
            raise HTTPException(e.status_code, e.message) from e
        response.status_code = 202
        return RegisterPending(email=email, code_ttl_min=settings.register_code_ttl_min)
    if auth.normalize_email(body.email) in {e.strip().lower() for e in settings.admin_emails}:
        # Đăng ký thẳng không kiểm tra quyền sở hữu email → không cho tạo tài khoản mang email quản trị theo cách này
        raise HTTPException(400, "Không tạo được tài khoản với email này.")
    try:
        user = auth.register(body.email, body.password, body.name)
    except AuthError as e:
        raise HTTPException(e.status_code, e.message) from e
    consent.record(f"user:{user.id}", "register")
    _start_session(response, user)
    return _out(user)


@router.post("/register/verify", response_model=UserOut, status_code=201)
def verify_register(body: RegisterVerifyRequest, request: Request, response: Response) -> UserOut:
    """Nhập đúng mã → tạo tài khoản và đăng nhập. Nhập sai tính theo IP (như mã quên mật khẩu) và theo từng mã."""
    key = _check_code_limit(request)
    try:
        user = auth.complete_registration(body.email, body.code, body.password)
    except AuthError as e:
        if e.status_code == 401:
            store.record_request(key, "register_code_fail", 1)
            raise HTTPException(400, e.message) from e
        raise HTTPException(e.status_code, e.message) from e
    consent.record(f"user:{user.id}", "register")
    _start_session(response, user)
    return _out(user)


@router.post("/register/resend", status_code=202)
def resend_register_code(body: RegisterResendRequest, request: Request, background: BackgroundTasks) -> dict[str, bool]:
    """Gửi lại mã (mã cũ hết hiệu lực). Luôn trả cùng một kết quả."""
    if not _verification_on():
        raise HTTPException(404, "Not Found")
    enforce("regresend:" + store.hash_ip(client_ip(request)), settings.register_resend_per_hour_ip, RESET_WINDOW_S,
            "Bạn đã yêu cầu gửi lại mã nhiều lần. Vui lòng thử lại sau {minutes} phút.")
    email = auth.normalize_email(body.email)
    issue_key = "regcode:" + store.hash_ip(email)
    issued, _ = store.used_since(issue_key, time.time() - RESET_WINDOW_S)
    if issued >= settings.register_codes_per_hour_email:
        return {"ok": True}  # trả lời như thường nhưng không tạo mã mới
    store.record_request(issue_key, "register_code", 1)
    email, code = auth.renew_registration_code(email)
    if code is not None:
        background.add_task(_send_register_email, email, code)
    elif auth.email_registered(email):
        background.add_task(_send_register_email, email, None)
    return {"ok": True}


@router.post("/login", response_model=UserOut)
def login(body: LoginRequest, request: Request, response: Response) -> UserOut:
    keys = _password_keys(request, body.email)
    with _serial(*(k for k, _ in keys)):
        _check_failures(keys, "Đăng nhập sai quá nhiều lần. Vui lòng thử lại sau {minutes} phút, hoặc dùng "
                              "\"Quên mật khẩu\".")
        try:
            user = auth.authenticate(body.email, body.password)
        except AuthError as e:
            _record_failure(keys)
            raise HTTPException(e.status_code, e.message) from e
    _start_session(response, user)
    return _out(user)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response) -> Response:
    auth.delete_session(request.cookies.get(SESSION_COOKIE))
    clear_session_cookie(response)
    response.status_code = 204
    return response


@router.get("/me", response_model=UserOut | None)
def me(user: User | None = Depends(current_user)) -> UserOut | None:
    """Người dùng hiện tại, hoặc null nếu chưa đăng nhập (không trả lỗi để frontend kiểm tra dễ)."""
    return _out(user) if user else None


@router.post("/password", status_code=204)
def change_password(body: ChangePasswordRequest, request: Request, response: Response,
                    user: User = Depends(require_user)) -> Response:
    """Đổi mật khẩu, đăng xuất mọi thiết bị khác. Nhập sai mật khẩu hiện tại tính như đăng nhập sai."""
    keys = _password_keys(request, user.email)
    with _serial(*(k for k, _ in keys)):
        _check_failures(keys, PW_LOCKED)
        try:
            auth.change_password(user, body.current_password, body.new_password, request.cookies.get(SESSION_COOKIE))
        except AuthError as e:
            if e.status_code == 401:
                _record_failure(keys)
                raise HTTPException(400, "Mật khẩu hiện tại không đúng.") from e
            raise HTTPException(e.status_code, e.message) from e
    response.status_code = 204
    return response


def _send_reset_email(email: str) -> None:
    """Chạy sau khi đã trả lời, nên thời gian phản hồi không để lộ email nào đã đăng ký. Lỗi chỉ ghi log."""
    try:
        key = "pwreset-mail:" + store.hash_ip(auth.normalize_email(email))
        sent, _ = store.used_since(key, time.time() - RESET_WINDOW_S)
        if sent >= settings.password_reset_per_hour_email:
            return
        store.record_request(key, "password_reset_mail", 1)
        created = auth.create_password_reset_code(email)
        if created is None:
            return
        user, code = created
        mailer.send_password_reset_code(user.email, code)
    except Exception:
        log.exception("Không gửi được email đặt lại mật khẩu")


@router.post("/forgot-password", status_code=202)
def forgot_password(body: ForgotPasswordRequest, request: Request, background: BackgroundTasks) -> dict[str, bool]:
    """Luôn trả cùng một kết quả dù email có đăng ký hay không."""
    if not mailer.available():
        raise HTTPException(503, "Chức năng quên mật khẩu tạm thời chưa hoạt động. Vui lòng liên hệ quản trị viên.")
    key = "pwreset-ip:" + store.hash_ip(client_ip(request))
    used, oldest = store.used_since(key, time.time() - RESET_WINDOW_S)
    if used >= settings.password_reset_per_hour_ip:
        wait = max(60, int((oldest or time.time()) + RESET_WINDOW_S - time.time()))
        raise HTTPException(429, f"Bạn đã yêu cầu quá nhiều lần. Vui lòng thử lại sau {max(1, wait // 60)} phút.",
                            headers={"Retry-After": str(wait)})
    store.record_request(key, "password_reset", 1)
    background.add_task(_send_reset_email, body.email)
    return {"ok": True}


def _check_code_limit(request: Request) -> str:
    """Nhập sai mã tính theo IP để không dò mã qua nhiều email được. Trả về khoá để ghi lần sai."""
    key = "pwreset-fail:" + store.hash_ip(client_ip(request))
    failures, oldest = store.used_since(key, time.time() - LOGIN_WINDOW_S)
    if failures >= settings.login_max_failures:
        wait = max(60, int((oldest or time.time()) + LOGIN_WINDOW_S - time.time()))
        raise HTTPException(429, f"Nhập sai mã quá nhiều lần. Vui lòng thử lại sau {max(1, wait // 60)} phút.",
                            headers={"Retry-After": str(wait)})
    return key


@router.post("/verify-reset-code", status_code=204)
def verify_reset_code(body: VerifyResetCodeRequest, request: Request, response: Response) -> Response:
    """Kiểm tra mã trong email, đúng thì giao diện mới cho nhập mật khẩu mới."""
    key = _check_code_limit(request)
    try:
        auth.verify_reset_code(body.email, body.code)
    except AuthError as e:
        store.record_request(key, "password_reset_fail", 1)
        raise HTTPException(400, e.message) from e
    response.status_code = 204
    return response


@router.post("/reset-password", status_code=204)
def reset_password(body: ResetPasswordRequest, request: Request, response: Response) -> Response:
    """Đặt mật khẩu mới; mã được kiểm tra lại ở đây vì bước trước chỉ là kiểm tra cho giao diện."""
    key = _check_code_limit(request)
    try:
        auth.reset_password_with_code(body.email, body.code, body.new_password)
    except AuthError as e:
        if e.status_code == 401:
            store.record_request(key, "password_reset_fail", 1)
            raise HTTPException(400, e.message) from e
        raise HTTPException(e.status_code, e.message) from e
    clear_session_cookie(response)
    response.status_code = 204
    return response


# ---------- Hồ sơ: tên, giới thiệu, mục tiêu, định hướng, ảnh đại diện ----------

def _profile_out(user_id: int, values: dict[str, str] | None = None) -> ProfileOut:
    return ProfileOut(**(values or profile.get_profile(user_id)), pending_email=auth.pending_email_change(user_id))


def _too_many(key: str, window: float, message: str) -> None:
    failures, oldest = store.used_since(key, time.time() - window)
    if failures >= settings.login_max_failures:
        wait = max(60, int((oldest or time.time()) + window - time.time()))
        raise HTTPException(429, message.format(minutes=max(1, wait // 60)), headers={"Retry-After": str(wait)})


@router.get("/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(require_user)) -> ProfileOut:
    return _profile_out(user.id)


@router.put("/profile", response_model=ProfileOut)
def update_profile(body: ProfileIn, user: User = Depends(require_user)) -> ProfileOut:
    try:
        values = profile.update_profile(user.id, body.name, body.about, body.goals, body.career_direction)
    except AuthError as e:
        raise HTTPException(e.status_code, e.message) from e
    return _profile_out(user.id, values)


@router.put("/avatar", response_model=UserOut, dependencies=[Depends(window_limit(
    "avatar", "avatar_per_hour", 3600, "Bạn đổi ảnh đại diện nhiều lần. Vui lòng thử lại sau {minutes} phút."))])
async def upload_avatar(file: UploadFile = File(...), user: User = Depends(require_user)) -> UserOut:
    data = await file.read(profile.AVATAR_MAX_UPLOAD + 1)
    try:
        await run_in_threadpool(profile.set_avatar, user.id, data)
    except AuthError as e:
        raise HTTPException(e.status_code, e.message) from e
    return await run_in_threadpool(_out, user)


@router.delete("/avatar", response_model=UserOut)
def delete_avatar(user: User = Depends(require_user)) -> UserOut:
    profile.delete_avatar(user.id)
    return _out(user)


@router.get("/avatar")
def get_avatar(user: User = Depends(require_user)) -> Response:
    """Ảnh đại diện của chính người đang đăng nhập. URL kèm ?v=<avatar_version> nên được lưu cache lâu."""
    found = profile.get_avatar(user.id)
    if found is None:
        raise HTTPException(404, "Chưa có ảnh đại diện.")
    return Response(content=found[0], media_type="image/jpeg", headers={
        "Cache-Control": "private, max-age=31536000, immutable",
        "Content-Security-Policy": "default-src 'none'",
    })


# ---------- Đổi email: mã gửi tới email MỚI (chứng minh sở hữu), email hiện tại chỉ nhận thư báo ----------

EMAIL_CHANGE_WINDOW_S = 60 * 60


def _notify_email_change(old_email: str, new_email: str) -> None:
    try:
        mailer.send_email_change_notice(old_email, new_email)
    except Exception:  # noqa: BLE001
        log.exception("Không gửi được thư báo đổi email")


@router.post("/email/request", response_model=ProfileOut)
def request_email_change(body: EmailChangeRequest, request: Request, background: BackgroundTasks,
                         user: User = Depends(require_user)) -> ProfileOut:
    """Kiểm tra mật khẩu, gửi mã 6 số tới EMAIL MỚI. Nhập đúng mã ở /email/confirm thì mới đổi. Trước đây mã gửi về
    email cũ nên không ai kiểm tra người dùng có sở hữu email mới không (đổi sang email quản trị / email người khác).
    Email mới đã có tài khoản: trả lời y hệt nhưng không gửi mã (không dò được email nào đã đăng ký)."""
    if not mailer.available():
        raise HTTPException(503, "Chức năng đổi email tạm thời chưa hoạt động. Vui lòng liên hệ quản trị viên.")
    keys = _password_keys(request, user.email)
    mail_key = f"emailchange-mail:user:{user.id}"
    sent, oldest = store.used_since(mail_key, time.time() - EMAIL_CHANGE_WINDOW_S)
    if sent >= settings.password_reset_per_hour_email:
        wait = max(60, int((oldest or time.time()) + EMAIL_CHANGE_WINDOW_S - time.time()))
        raise HTTPException(429, f"Bạn đã yêu cầu gửi mã quá nhiều lần. Vui lòng thử lại sau {max(1, wait // 60)} phút.",
                            headers={"Retry-After": str(wait)})
    with _serial(*(k for k, _ in keys)):
        _check_failures(keys, PW_LOCKED)
        try:
            new_email, code, taken = auth.create_email_change_code(user, body.password, body.new_email)
        except AuthError as e:
            if e.status_code == 401:
                _record_failure(keys)
                raise HTTPException(400, "Mật khẩu hiện tại không đúng.") from e
            raise HTTPException(e.status_code, e.message) from e
    store.record_request(mail_key, "email_change_mail", 1)  # mọi yêu cầu đều tính (kể cả email đã có tài khoản)
    if not taken:
        try:
            mailer.send_email_change_code(new_email, code)
        except Exception as e:
            log.exception("Không gửi được email mã đổi email")
            auth.cancel_email_change(user.id)
            raise HTTPException(502, "Chưa gửi được email chứa mã. Vui lòng thử lại sau ít phút.") from e
    background.add_task(_notify_email_change, user.email, new_email)
    return _profile_out(user.id)


@router.delete("/email/request", status_code=204)
def cancel_email_change(response: Response, user: User = Depends(require_user)) -> Response:
    auth.cancel_email_change(user.id)
    response.status_code = 204
    return response


@router.post("/email/confirm", response_model=UserOut)
def confirm_email_change(body: EmailChangeConfirm, request: Request, user: User = Depends(require_user)) -> UserOut:
    """Nhập đúng mã → email đăng nhập đổi ngay; các thiết bị khác bị đăng xuất."""
    key = "emailchange-fail:" + store.hash_ip(client_ip(request))
    _too_many(key, LOGIN_WINDOW_S, "Nhập sai mã quá nhiều lần. Vui lòng thử lại sau {minutes} phút.")
    try:
        updated = auth.confirm_email_change(user, body.code, request.cookies.get(SESSION_COOKIE))
    except AuthError as e:
        if e.status_code == 401:
            store.record_request(key, "email_change_fail", 1)
            raise HTTPException(400, e.message) from e
        raise HTTPException(e.status_code, e.message) from e
    return _out(updated)


@router.post("/me/delete", status_code=204)
def delete_me(body: DeleteAccountRequest, request: Request, response: Response,
              user: User = Depends(require_user)) -> Response:
    """Xoá tài khoản cùng toàn bộ lịch sử phân tích. Cần nhập lại mật khẩu: người cầm phiên đăng nhập (máy dùng chung,
    phiên bị đánh cắp) không xoá được tài khoản của người khác."""
    keys = _password_keys(request, user.email)
    with _serial(*(k for k, _ in keys)):
        _check_failures(keys, PW_LOCKED)
        try:
            auth.authenticate(user.email, body.password)
        except AuthError as e:
            _record_failure(keys)
            raise HTTPException(400, "Mật khẩu không đúng.") from e
    auth.delete_account(user.id)
    clear_session_cookie(response)
    response.status_code = 204
    return response
