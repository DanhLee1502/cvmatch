"""Ghi lượt xem trang ẩn danh (mount tại /api/track). Không cookie, không lưu IP — xem services/usage/traffic.py.

Không cần đồng ý xử lý CV (không gửi nội dung gì tới AI), không tính vào hạn mức. Lỗi ghi không bao giờ làm hỏng trang.
"""

import logging
import time
from collections import deque

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.core.rate_limit import client_ip
from app.services.usage import store, traffic

router = APIRouter()
log = logging.getLogger(__name__)

# Chống bơm số liệu: tối đa N lượt ghi / phút / (IP + trình duyệt), đếm trong bộ nhớ
_MAX_PER_MIN = 60
_recent: dict[str, deque] = {}


def _allow(key: str) -> bool:
    now = time.time()
    q = _recent.setdefault(key, deque())
    while q and q[0] < now - 60:
        q.popleft()
    if len(q) >= _MAX_PER_MIN:
        return False
    q.append(now)
    if len(_recent) > 5000:  # dọn khoá cũ
        for k in [k for k, v in _recent.items() if not v or v[-1] < now - 60]:
            _recent.pop(k, None)
    return True


class TrackIn(BaseModel):
    path: str = Field("/", max_length=300)
    entry: bool = True  # lượt xem đầu tiên của tab → mới tính nguồn truy cập
    referrer: str = Field("", max_length=500)
    utm_source: str = Field("", max_length=100)
    tz: str = Field("", max_length=64)
    lang: str = Field("", max_length=20)


async def record_from_request(request: Request, kind: str, body: TrackIn | None = None) -> None:
    ip = client_ip(request)
    ua = request.headers.get("user-agent", "")[:400]
    # Đếm theo mạng (IPv6 gộp /64), không theo User-Agent: đổi User-Agent / địa chỉ trong dải không bơm số liệu được
    if not _allow(store.limit_subject(ip)):
        return
    try:
        await run_in_threadpool(
            traffic.record, kind, ip=ip, user_agent=ua,
            path=body.path if body else "", entry=body.entry if body else False,
            referrer=body.referrer if body else "", utm_source=body.utm_source if body else "",
            tz=body.tz if body else "", lang=body.lang if body else "",
            # frontend/src/proxy.ts chép quốc gia của Vercel sang x-cvmatch-country (Vercel không tự chuyển tiếp)
            header_country=request.headers.get("x-cvmatch-country") or request.headers.get("x-vercel-ip-country", ""),
        )
    except Exception:  # noqa: BLE001 — thống kê không được làm hỏng chức năng chính
        log.exception("Không ghi được thống kê truy cập")


@router.post("", status_code=204)
async def track(body: TrackIn, request: Request) -> Response:
    if not body.path.startswith("/admin"):
        await record_from_request(request, "view", body)
    return Response(status_code=204)
