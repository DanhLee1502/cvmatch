"""Lấy JD từ link tin tuyển dụng (chức năng 1.5).

Chống SSRF: chỉ http/https, chặn IP nội bộ, tự xử lý redirect và kiểm tra từng bước.
Kiểm tra IP nằm NGAY trong bước mở kết nối (_PublicOnlyBackend): tên miền được phân giải một lần, kiểm tra, rồi kết nối
thẳng tới đúng IP đó. Trước đây kiểm tra trước rồi httpx tự phân giải lại khi kết nối → kẻ tấn công trả IP công khai
ở lần đầu và IP nội bộ ở lần sau (DNS rebinding) là lọt.
"""

import asyncio
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpcore
import httpx
import trafilatura

from app.schemas.extraction import ExtractionResult
from app.services.parsing.errors import ExtractionError

MAX_BYTES = 3 * 1024 * 1024
MAX_REDIRECTS = 5
TOTAL_TIMEOUT_S = 30  # hạn chung cho cả lần tải: máy chủ gửi nhỏ giọt (1 byte / 14 giây) không giữ request mãi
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


def _check_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ExtractionError("Link không hợp lệ. Chỉ hỗ trợ http/https.")


async def _resolve_public(host: str, port: int) -> str:
    """Phân giải tên miền; mọi địa chỉ trả về đều phải là IP công khai. Trả về IP để kết nối."""
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise ExtractionError("Không tìm thấy trang web này. Hãy kiểm tra lại link.") from e
    ips = [ipaddress.ip_address(info[4][0].split("%")[0]) for info in infos]
    if not ips or any(not ip.is_global for ip in ips):
        raise ExtractionError("Link không hợp lệ.", 400)
    return str(ips[0])


class _PublicOnlyBackend(httpcore.AsyncNetworkBackend):
    """Lớp mở kết nối của httpcore: kiểm tra IP rồi kết nối tới chính IP đó. TLS vẫn dùng tên miền gốc (SNI, chứng
    chỉ) vì httpcore lấy server_hostname từ URL, không từ địa chỉ kết nối."""

    def __init__(self) -> None:
        self._inner = httpcore.AnyIOBackend()

    async def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        ip = await _resolve_public(host, port)
        return await self._inner.connect_tcp(ip, port, timeout=timeout, local_address=local_address,
                                             socket_options=socket_options)

    async def connect_unix_socket(self, path, timeout=None, socket_options=None):
        raise ExtractionError("Link không hợp lệ.", 400)

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


def _transport() -> httpx.AsyncHTTPTransport:
    transport = httpx.AsyncHTTPTransport()
    # httpx chưa cho truyền network_backend → gắn vào pool của httpcore (đã kiểm tra với httpx 0.28 / httpcore 1.0)
    transport._pool._network_backend = _PublicOnlyBackend()  # noqa: SLF001
    return transport


async def _download(url: str) -> tuple[str, str]:
    # trust_env=False: không đi qua proxy trong biến môi trường (proxy sẽ tự phân giải tên miền, bỏ qua kiểm tra IP)
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=HEADERS, follow_redirects=False, trust_env=False,
                                 transport=_transport()) as client:
        for _ in range(MAX_REDIRECTS + 1):
            _check_url(url)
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
        async with asyncio.timeout(TOTAL_TIMEOUT_S):
            html, final_url = await _download(url)
    except (httpx.TimeoutException, TimeoutError) as e:
        raise ExtractionError("Trang phản hồi quá chậm. Hãy thử lại hoặc dán nội dung JD.") from e
    except httpx.HTTPError as e:
        raise ExtractionError("Không kết nối được tới trang này. Hãy dán nội dung JD.") from e

    # Tách chữ từ HTML (tới 3MB) tốn CPU → luồng phụ, không chặn các request khác
    text = await asyncio.to_thread(trafilatura.extract, html, url=final_url, include_tables=True,
                                   include_comments=False, favor_recall=True)
    if not text or len(text) < MIN_JD_CHARS:
        raise ExtractionError(_NOT_READABLE)

    meta = await asyncio.to_thread(trafilatura.extract_metadata, html, default_url=final_url)
    return ExtractionResult(
        text=text,
        method="web",
        source=final_url,
        title=meta.title if meta else None,
        warnings=["Nội dung lấy tự động từ trang web — có thể lẫn phần không thuộc JD, hãy xem lại và xoá bớt."],
    )
