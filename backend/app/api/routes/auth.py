"""Mục 6 — tài khoản: đăng ký, đăng nhập, đăng xuất, thông tin, xoá tài khoản (mount tại /api/auth)."""

import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.core.auth import SESSION_COOKIE, clear_session_cookie, current_user, require_user, set_session_cookie
from app.core.config import settings
from app.core.rate_limit import client_ip
from app.services.accounts import auth, consent
from app.services.accounts.auth import AuthError, User
from app.services.usage import store

router = APIRouter()

LOGIN_WINDOW_S = 15 * 60


class RegisterRequest(BaseModel):
    email: str = Field(..., max_length=254)
    password: str = Field(..., max_length=auth.MAX_PASSWORD)
    name: str = Field("", max_length=100)
    # Đủ tuổi tối thiểu và đồng ý Điều khoản + Chính sách quyền riêng tư (ô tick trên form đăng ký)
    accept_terms: bool = False


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., max_length=auth.MAX_PASSWORD)
    new_password: str = Field(..., max_length=auth.MAX_PASSWORD)


class LoginRequest(BaseModel):
    email: str = Field(..., max_length=254)
    password: str = Field(..., max_length=auth.MAX_PASSWORD)


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    created_at: float


def _out(user: User) -> UserOut:
    return UserOut(id=user.id, email=user.email, name=user.name, created_at=user.created_at)


def _start_session(response: Response, user: User) -> None:
    token, expires = auth.create_session(user.id)
    set_session_cookie(response, token, max_age=int(expires - time.time()))


def _fail_key(request: Request) -> str:
    return "loginfail:" + store.hash_ip(client_ip(request))


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterRequest, request: Request, response: Response) -> UserOut:
    if settings.require_consent and not body.accept_terms:
        raise HTTPException(400, "Bạn cần xác nhận đủ 16 tuổi và đồng ý Điều khoản sử dụng, Chính sách quyền riêng tư.")
    try:
        user = auth.register(body.email, body.password, body.name)
    except AuthError as e:
        raise HTTPException(e.status_code, e.message) from e
    consent.record(f"user:{user.id}", "register")
    _start_session(response, user)
    return _out(user)


@router.post("/login", response_model=UserOut)
def login(body: LoginRequest, request: Request, response: Response) -> UserOut:
    key = _fail_key(request)
    failures, oldest = store.used_since(key, time.time() - LOGIN_WINDOW_S)
    if failures >= settings.login_max_failures:
        wait = max(60, int((oldest or time.time()) + LOGIN_WINDOW_S - time.time()))
        raise HTTPException(429, f"Đăng nhập sai quá nhiều lần. Vui lòng thử lại sau {max(1, wait // 60)} phút.",
                            headers={"Retry-After": str(wait)})
    try:
        user = auth.authenticate(body.email, body.password)
    except AuthError as e:
        store.record_request(key, "login_fail", 1)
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
    key = _fail_key(request)
    failures, oldest = store.used_since(key, time.time() - LOGIN_WINDOW_S)
    if failures >= settings.login_max_failures:
        wait = max(60, int((oldest or time.time()) + LOGIN_WINDOW_S - time.time()))
        raise HTTPException(429, f"Nhập sai mật khẩu quá nhiều lần. Vui lòng thử lại sau {max(1, wait // 60)} phút.",
                            headers={"Retry-After": str(wait)})
    try:
        auth.change_password(user, body.current_password, body.new_password, request.cookies.get(SESSION_COOKIE))
    except AuthError as e:
        if e.status_code == 401:
            store.record_request(key, "login_fail", 1)
            raise HTTPException(400, "Mật khẩu hiện tại không đúng.") from e
        raise HTTPException(e.status_code, e.message) from e
    response.status_code = 204
    return response


@router.delete("/me", status_code=204)
def delete_me(response: Response, user: User = Depends(require_user)) -> Response:
    """Xoá tài khoản cùng toàn bộ lịch sử phân tích."""
    auth.delete_account(user.id)
    clear_session_cookie(response)
    response.status_code = 204
    return response
