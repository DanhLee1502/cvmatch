"""Mục 8 — thống kê cho quản trị (mount tại /api/admin).

Quyền truy cập (một trong hai):
- Đăng nhập bằng tài khoản có email trong ADMIN_EMAILS (dùng cho trang /admin trên web);
- Header `Authorization: Bearer <ADMIN_TOKEN>` (dùng cho script).
Không bật cách nào → 404 (không để lộ là có trang quản trị).
"""

import hmac

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request

from app.core.auth import current_user
from app.core.config import settings
from app.services.accounts import feedback
from app.services.accounts.auth import User
from app.services.usage import store, traffic

router = APIRouter()


def is_admin_user(user: User | None) -> bool:
    return user is not None and user.email in {e.strip().lower() for e in settings.admin_emails}


def require_admin(authorization: str | None = Header(None), user: User | None = Depends(current_user)) -> None:
    if not settings.admin_token and not settings.admin_emails:
        raise HTTPException(404, "Not Found")
    if is_admin_user(user):
        return
    token = (authorization or "").removeprefix("Bearer ").strip()
    if settings.admin_token and token and hmac.compare_digest(token.encode(), settings.admin_token.encode()):
        return
    raise HTTPException(401 if user is None else 403, "Bạn không có quyền quản trị.")


@router.get("/me")
def admin_me(user: User | None = Depends(current_user)) -> dict:
    """Cho frontend biết có hiện mục Quản trị hay không (không lộ danh sách admin)."""
    return {"is_admin": is_admin_user(user)}


@router.get("/usage", dependencies=[Depends(require_admin)])
def usage(days: int = Query(7, ge=1, le=90)) -> dict:
    """Số lượt gọi AI, token vào/ra theo ngày × nhà cung cấp × model; số yêu cầu theo chức năng."""
    return store.summary(days)


@router.get("/overview", dependencies=[Depends(require_admin)])
def overview(days: int = Query(7, ge=1, le=90)) -> dict:
    """Người dùng, lượt phân tích đã lưu, phản hồi (đếm + 50 phản hồi gần nhất)."""
    return feedback.overview(days)


@router.get("/traffic", dependencies=[Depends(require_admin)])
def traffic_stats(days: int = Query(7, ge=1, le=90)) -> dict:
    """Lượt xem / khách theo ngày và giờ (giờ Việt Nam), trang, nguồn, thiết bị, quốc gia, tỉ lệ bấm phân tích."""
    return traffic.summary(days)


@router.get("/client-ip", dependencies=[Depends(require_admin)])
def admin_client_ip(request: Request) -> dict:
    """Kiểm tra sau khi triển khai: backend nhận ra IP của chính quản trị viên đúng chưa (giới hạn lượt dựa vào đây)."""
    from app.core.rate_limit import client_ip

    return {"client_ip": client_ip(request), "x_forwarded_for": request.headers.get("x-forwarded-for", ""),
            "via_frontend_proxy": bool(getattr(request.state, "cvmatch_trusted_proxy", False)),
            "x_vercel_ip_country": request.headers.get("x-vercel-ip-country", ""),
            "x_cvmatch_country": request.headers.get("x-cvmatch-country", "")}
