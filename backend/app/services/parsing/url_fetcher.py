"""Lấy JD từ link tin tuyển dụng (chức năng 1.5).

Chống SSRF: chỉ http/https, chặn IP nội bộ, tự xử lý redirect và kiểm tra từng bước.
"""

import asyncio
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx
import trafilatura

from app.schemas.extraction import ExtractionResult
from app.services.parsing.errors import ExtractionError

MAX_BYTES = 3 * 1024 * 1024
MAX_REDIRECTS = 5
MIN_JD_CHARS = 200
TIMEOUT = httpx.Timeout(15.0, connect=5.0)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CVMatchBot/0.1)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "vi,en;q=0.8",
}
# Trang yêu cầu đăng nhập / chặn bot — báo người dùng dán text luôn
LOGIN_WALLED = ("linkedin.com", "facebook.com", "fb.com")

_NOT_READABLE = (
    "Không lấy được nội dung JD từ link này (trang có thể yêu cầu đăng nhập hoặc tải bằng JavaScript). "
    "Hãy copy nội dung JD và dán vào ô text."
)


async def _assert_public_host(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ExtractionError("Link không hợp lệ. Chỉ hỗ trợ http/https.")
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(parsed.hostname, None, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise ExtractionError("Không tìm thấy trang web này. Hãy kiểm tra lại link.") from e
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise ExtractionError("Link không hợp lệ.", 400)


async def _download(url: str) -> tuple[str, str]:
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=HEADERS, follow_redirects=False) as client:
        for _ in range(MAX_REDIRECTS + 1):
            await _assert_public_host(url)
            async with client.stream("GET", url) as resp:
                if resp.is_redirect:
                    url = urljoin(url, resp.headers.get("location", ""))
                    continue
                if resp.status_code in (401, 403, 429):
                    raise ExtractionError(_NOT_READABLE)
                if resp.status_code >= 400:
                    raise ExtractionError(f"Trang trả về lỗi {resp.status_code}. Hãy kiểm tra lại link.")
                ctype = resp.headers.get("content-type", "")
                if "html" not in ctype and "text" not in ctype:
                    raise ExtractionError("Link không phải trang web chứa JD (có thể là file). Hãy dán nội dung JD.")
                body = bytearray()
                async for chunk in resp.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_BYTES:
                        raise ExtractionError("Trang quá lớn, không xử lý được.")
                return bytes(body).decode(resp.encoding or "utf-8", errors="replace"), str(resp.url)
    raise ExtractionError("Link chuyển hướng quá nhiều lần.")


async def fetch_jd_from_url(url: str) -> ExtractionResult:
    host = (urlparse(url).hostname or "").lower()
    if any(host == d or host.endswith("." + d) for d in LOGIN_WALLED):
        raise ExtractionError(_NOT_READABLE)

    try:
        html, final_url = await _download(url)
    except httpx.TimeoutException as e:
        raise ExtractionError("Trang phản hồi quá chậm. Hãy thử lại hoặc dán nội dung JD.") from e
    except httpx.HTTPError as e:
        raise ExtractionError("Không kết nối được tới trang này. Hãy dán nội dung JD.") from e

    text = trafilatura.extract(html, url=final_url, include_tables=True, include_comments=False, favor_recall=True)
    if not text or len(text) < MIN_JD_CHARS:
        raise ExtractionError(_NOT_READABLE)

    meta = trafilatura.extract_metadata(html, default_url=final_url)
    return ExtractionResult(
        text=text,
        method="web",
        source=final_url,
        title=meta.title if meta else None,
        warnings=["Nội dung lấy tự động từ trang web — có thể lẫn phần không thuộc JD, hãy xem lại và xoá bớt."],
    )
