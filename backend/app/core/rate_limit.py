"""Mục 8 — giới hạn lượt dùng các chức năng AI theo người dùng (IP), dùng làm FastAPI dependency.

    @router.post("", dependencies=[Depends(rate_limit("analyze"))])

Hai mức: theo phút (chặn bấm liên tục) và theo 24 giờ. Vượt mức → 429 kèm Retry-After và thông báo tiếng Việt.
Dependency cũng gắn ngữ cảnh (người dùng, chức năng) để tầng gọi AI ghi log chi phí đúng người/chức năng.
"""

import ipaddress
import math
import time

from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool

from app.core.auth import current_user
from app.core.config import settings
from app.services.accounts import consent
from app.services.usage import store


def client_ip(request: Request) -> str:
    """IP người dùng. Sau reverse proxy: lấy địa chỉ do proxy GẦN NHẤT ghi vào X-Forwarded-For (tính từ phải sang,
    PROXY_HOPS = số proxy tin cậy) — các phần bên trái do trình duyệt tự gửi được nên có thể giả mạo.
    PROXY_HOPS=0: không biết trước số proxy (vd Hugging Face Spaces) → lấy IP công khai đầu tiên tính từ phải sang,
    bỏ qua địa chỉ nội bộ của hạ tầng."""
    parts = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
    if parts and getattr(request.state, "cvmatch_trusted_proxy", False):
        # Đi qua frontend (đường dẫn bí mật): frontend (Vercel) ghi đè X-Forwarded-For bằng IP thật của người dùng,
        # các proxy phía sau chỉ nối thêm vào bên phải → phần tử đầu tiên là IP người dùng.
        return parts[0]
    if settings.trust_proxy_headers:
        if parts and settings.proxy_hops <= 0:
            for p in reversed(parts):
                try:
                    if ipaddress.ip_address(p).is_global:
                        return p
                except ValueError:
                    continue
            return parts[0]
        if parts:
            return parts[-min(settings.proxy_hops, len(parts))]
    return request.client.host if request.client else "unknown"


def _retry_after(oldest: float | None, window: float, now: float) -> int:
    return max(1, math.ceil((oldest or now) + window - now))


def rate_limit(feature: str, cost: int = 1):
    async def dependency(request: Request) -> None:
        # Truy vấn CSDL (có thể qua mạng — Turso) chạy ở luồng phụ để không chặn vòng lặp sự kiện.
        # Ngữ cảnh lượt dùng (contextvar) phải đặt ở đây, trong luồng của request, để tầng gọi AI đọc được.
        account = await run_in_threadpool(current_user, request)
        # Đã đăng nhập → tính theo tài khoản (hạn mức cao hơn); khách → theo IP đã băm
        user = f"user:{account.id}" if account else store.hash_ip(client_ip(request))
        if settings.require_consent:
            if not consent.has_valid_header(request.headers.get(consent.CONSENT_HEADER)):
                # 428: frontend hiện lại ô đồng ý (lần đầu, hoặc điều khoản vừa đổi phiên bản)
                raise HTTPException(428, consent.CONSENT_REQUIRED_MESSAGE)
            await run_in_threadpool(consent.record, user, "submit_cv")
        store.current.set(store.UsageContext(user=user, feature=feature))
        await run_in_threadpool(_check_and_record, user, feature, cost, account is not None)

    return dependency


def subject(request: Request) -> str:
    """Khoá giới hạn của người gọi: tài khoản nếu đã đăng nhập, không thì IP đã băm."""
    account = current_user(request)
    return f"user:{account.id}" if account else store.hash_ip(client_ip(request))


def enforce(key: str, limit: int, window_s: float, message: str) -> None:
    """Giới hạn đơn giản: tối đa `limit` lần trong `window_s` giây cho `key`; cho qua thì ghi một lượt.
    `message` có thể chứa {minutes}. Tắt cùng RATE_LIMIT_ENABLED (test, chạy local)."""
    if not settings.rate_limit_enabled:
        return
    now = time.time()
    row, _, oldest = store.reserve(key, key.split(":", 1)[0], 1, [(limit, now - window_s)])
    if row is None:
        wait = _retry_after(oldest, window_s, now)
        raise HTTPException(429, message.format(minutes=max(1, math.ceil(wait / 60))), headers={"Retry-After": str(wait)})


def window_limit(name: str, limit_setting: str, window_s: float, message: str):
    """Dependency: giới hạn theo người gọi, vd Depends(window_limit("export", "export_per_hour", 3600, "..."))."""
    async def dependency(request: Request) -> None:
        def check() -> None:
            enforce(f"{name}:{subject(request)}", getattr(settings, limit_setting), window_s, message)
        await run_in_threadpool(check)

    return dependency


async def charge(request: Request, feature: str, cost: int) -> None:
    """Tính thêm đơn vị trong route khi chi phí phụ thuộc dữ liệu (vd xếp hạng N CV gọi AI N lần). Cùng hạn mức với
    rate_limit(); không kiểm tra lại ô đồng ý (dependency của route đã làm)."""
    if cost <= 0:
        return
    account = await run_in_threadpool(current_user, request)
    user = f"user:{account.id}" if account else store.hash_ip(client_ip(request))
    await run_in_threadpool(_check_and_record, user, feature, cost, account is not None, False)


def _check_and_record(user: str, feature: str, cost: int, logged_in: bool, per_minute: bool = True) -> None:
    per_day = settings.rate_limit_per_day_user if logged_in else settings.rate_limit_per_day
    if not settings.rate_limit_enabled:
        store.record_request(user, feature, cost)
        return
    now = time.time()
    # Một lần kiểm tra + ghi nguyên tử cho cả hai khung (phút, ngày): request song song không lọt qua được
    windows = [(per_day, now - 86400)]
    if per_minute:
        windows.insert(0, (max(settings.rate_limit_per_minute, cost), now - 60))
    row, failed, oldest = store.reserve(user, feature, cost, windows)
    if row is not None:
        return
    if per_minute and failed == 0:
        wait = _retry_after(oldest, 60, now)
        raise HTTPException(429, f"Bạn thao tác hơi nhanh. Vui lòng thử lại sau {wait} giây.",
                            headers={"Retry-After": str(wait)})
    if True:
        wait = _retry_after(oldest, 86400, now)
        hours = max(1, round(wait / 3600))
        hint = "" if logged_in else " Đăng nhập để có hạn mức cao hơn."
        raise HTTPException(
            429,
            f"Bạn đã dùng hết {per_day} lượt phân tích trong 24 giờ. "
            f"Vui lòng quay lại sau khoảng {hours} giờ.{hint}",
            headers={"Retry-After": str(wait)},
        )
