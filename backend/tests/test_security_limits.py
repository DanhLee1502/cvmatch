"""Giới hạn chống lạm dụng (đăng ký, đăng nhập theo tài khoản, xuất Word, lấy JD từ link, đọc câu hỏi) và chặn SSRF
kiểu DNS rebinding ở bước mở kết nối."""

import asyncio
import socket

import pytest
from fastapi.testclient import TestClient

from app.api.routes import extract as extract_route
from app.core.config import settings
from app.main import app
from app.schemas.extraction import ExtractionResult
from app.services.parsing import url_fetcher
from app.services.parsing.errors import ExtractionError

PW = "MatKhau#2026"


@pytest.fixture
def limits_on(monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    # Mỗi request một IP khác nhau qua X-Forwarded-For (TestClient luôn là "testclient")
    monkeypatch.setattr(settings, "trust_proxy_headers", True)
    monkeypatch.setattr(settings, "proxy_hops", 1)


def ip(n: int) -> dict:
    return {"X-Forwarded-For": f"203.0.113.{n}"}


def test_register_limited_per_ip_including_duplicates(limits_on, monkeypatch):
    monkeypatch.setattr(settings, "register_per_hour_ip", 3)
    c = TestClient(app)
    body = lambda i: {"email": f"user{i}@example.com", "password": PW, "name": "A"}  # noqa: E731
    assert c.post("/api/auth/register", json=body(1), headers=ip(1)).status_code == 201
    assert c.post("/api/auth/register", json=body(1), headers=ip(1)).status_code == 409   # trùng vẫn tính lượt
    assert c.post("/api/auth/register", json=body(2), headers=ip(1)).status_code == 201
    r = c.post("/api/auth/register", json=body(3), headers=ip(1))
    assert r.status_code == 429 and "Retry-After" in r.headers
    assert c.post("/api/auth/register", json=body(3), headers=ip(2)).status_code == 201   # IP khác không bị ảnh hưởng


def test_login_failures_limited_per_account_across_ips(limits_on, monkeypatch):
    monkeypatch.setattr(settings, "login_max_failures", 100)
    monkeypatch.setattr(settings, "login_max_failures_per_account", 3)
    c = TestClient(app)
    for email in ("an@example.com", "binh@example.com"):
        assert c.post("/api/auth/register", json={"email": email, "password": PW}, headers=ip(50)).status_code == 201
    for n in range(3):   # dò mật khẩu từ 3 IP khác nhau
        assert c.post("/api/auth/login", json={"email": "an@example.com", "password": "sai-mat-khau"},
                      headers=ip(n + 1)).status_code == 401
    r = c.post("/api/auth/login", json={"email": "AN@example.com", "password": PW}, headers=ip(9))
    assert r.status_code == 429 and "Quên mật khẩu" in r.json()["detail"]   # khoá cả khi đúng mật khẩu, IP mới
    assert c.post("/api/auth/login", json={"email": "binh@example.com", "password": PW},
                  headers=ip(9)).status_code == 200   # tài khoản khác vẫn đăng nhập được


def test_export_docx_limited(limits_on, monkeypatch):
    monkeypatch.setattr(settings, "export_per_hour", 2)
    c = TestClient(app)
    body = {"blocks": [{"type": "name", "text": "Nguyễn An"}, {"type": "text", "text": "Python, SQL"}], "title": "CV"}
    assert [c.post("/api/export/cv-docx", json=body, headers=ip(1)).status_code for _ in range(3)] == [200, 200, 429]
    assert c.post("/api/export/cv-docx", json=body, headers=ip(2)).status_code == 200


def test_jd_url_limited(limits_on, monkeypatch):
    monkeypatch.setattr(settings, "jd_url_per_hour", 1)

    async def fake(url):
        return ExtractionResult(text="Mô tả công việc " * 30, method="web", source=url)

    monkeypatch.setattr(extract_route, "fetch_jd_from_url", fake)
    c = TestClient(app)
    assert c.post("/api/extract/jd/url", json={"url": "https://example.com/jd"}, headers=ip(1)).status_code == 200
    r = c.post("/api/extract/jd/url", json={"url": "https://example.com/jd2"}, headers=ip(1))
    assert r.status_code == 429 and "dán nội dung JD" in r.json()["detail"]


def test_tts_limited_per_minute(limits_on, monkeypatch):
    from app.services.career_tools import tts

    async def edge(text, language):
        return b"MP3", "audio/mpeg"

    monkeypatch.setattr(tts, "_edge", edge)
    monkeypatch.setattr(tts, "_edge_enabled", lambda: True)
    monkeypatch.setattr(settings, "tts_providers", ["edge"])
    monkeypatch.setattr(settings, "tts_per_minute", 2)
    monkeypatch.setattr(settings, "require_consent", False)
    c = TestClient(app)
    codes = [c.post("/api/interview/tts", json={"text": f"Câu {i}?"}, headers=ip(1)).status_code for i in range(3)]
    assert codes == [200, 200, 429]


# ---------- SSRF: kiểm tra IP ngay khi mở kết nối ----------

def _fake_dns(monkeypatch, answers: list[str]):
    """Mỗi lần phân giải trả địa chỉ kế tiếp trong danh sách (giả lập DNS rebinding)."""
    from types import SimpleNamespace
    calls = []

    async def getaddrinfo(host, port, type=0):  # noqa: A002
        calls.append(host)
        addr = answers[min(len(calls) - 1, len(answers) - 1)]
        fam = socket.AF_INET6 if ":" in addr else socket.AF_INET
        return [(fam, socket.SOCK_STREAM, 6, "", (addr, port))]

    monkeypatch.setattr(url_fetcher.asyncio, "get_running_loop", lambda: SimpleNamespace(getaddrinfo=getaddrinfo))
    return calls


def test_backend_connects_to_the_checked_ip_only(monkeypatch):
    calls = _fake_dns(monkeypatch, ["93.184.215.14", "127.0.0.1"])   # lần 1 công khai, lần 2 nội bộ
    connected = []
    backend = url_fetcher._PublicOnlyBackend()

    async def inner_connect(host, port, **kwargs):
        connected.append(host)
        return object()

    monkeypatch.setattr(backend._inner, "connect_tcp", inner_connect)
    asyncio.run(backend.connect_tcp("evil.example", 80))
    assert connected == ["93.184.215.14"] and calls == ["evil.example"]   # một lần phân giải, kết nối đúng IP đó
    with pytest.raises(ExtractionError):                                 # lần kết nối sau: DNS trả IP nội bộ → chặn
        asyncio.run(backend.connect_tcp("evil.example", 80))
    assert connected == ["93.184.215.14"]


@pytest.mark.parametrize("addr", ["127.0.0.1", "10.1.2.3", "169.254.169.254", "192.168.1.1", "::1", "fd00::1"])
def test_private_addresses_rejected(monkeypatch, addr):
    _fake_dns(monkeypatch, [addr])
    with pytest.raises(ExtractionError):
        asyncio.run(url_fetcher._resolve_public("x.example", 80))


def test_download_rejects_non_http_scheme():
    with pytest.raises(ExtractionError):
        asyncio.run(url_fetcher._download("file:///etc/passwd"))
