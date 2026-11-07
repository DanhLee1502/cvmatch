"""Mục 6 — FastAPI dependency: lấy người dùng từ cookie phiên (không bắt buộc / bắt buộc)."""

from fastapi import HTTPException, Request, Response

from app.core.config import settings
from app.services.accounts.auth import User, user_from_session

SESSION_COOKIE = "cvmatch_session"


def current_user(request: Request) -> User | None:
    """Người dùng đang đăng nhập, hoặc None (khách). Kết quả được nhớ trong request để không truy vấn lại."""
    if not hasattr(request.state, "user"):
        request.state.user = user_from_session(request.cookies.get(SESSION_COOKIE))
    return request.state.user


def require_user(request: Request) -> User:
    user = current_user(request)
    if user is None:
        raise HTTPException(401, "Bạn cần đăng nhập để dùng chức năng này.")
    return user


def set_session_cookie(response: Response, token: str, max_age: int) -> None:
    response.set_cookie(
        SESSION_COOKIE, token, max_age=max_age, httponly=True, secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite, path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", secure=settings.session_cookie_secure,
                           samesite=settings.session_cookie_samesite)
