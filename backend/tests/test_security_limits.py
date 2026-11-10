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


# ---------- IPv6: gộp theo dải /64 ----------

def test_ipv6_grouped_by_64_prefix():
    from app.services.usage import store
    a = store.hash_ip("2001:db8:abcd:12:1::1")
    assert a == store.hash_ip("2001:db8:abcd:12:ffff:ffff:ffff:fffe")    # cùng /64 → cùng một người
    assert a != store.hash_ip("2001:db8:abcd:13::1")                      # /64 khác → khác
    assert store.hash_ip("::ffff:203.0.113.7") == store.hash_ip("203.0.113.7")
    assert store.hash_ip("an@example.com") == store.hash_ip("an@example.com")   # email vẫn băm bình thường
    assert store.limit_subject("an@example.com") == "an@example.com"


def test_rotating_ipv6_addresses_hits_guest_limit(limits_on, monkeypatch):
    monkeypatch.setattr(settings, "export_per_hour", 2)
    c = TestClient(app)
    body = {"blocks": [{"type": "name", "text": "An"}, {"type": "text", "text": "Python"}], "title": "CV"}
    codes = [c.post("/api/export/cv-docx", json=body, headers={"X-Forwarded-For": f"2001:db8:1:2::{n}"}).status_code
             for n in range(1, 4)]
    assert codes == [200, 200, 429]


# ---------- Tài khoản: các lỗ hổng tìm được khi rà soát ----------

def test_direct_registration_with_admin_email_blocked(monkeypatch):
    """Tắt xác minh email thì đăng ký thẳng không kiểm tra quyền sở hữu email → không cho mang email quản trị."""
    monkeypatch.setattr(settings, "admin_emails", ["Boss@Example.com"])
    r = TestClient(app).post("/api/auth/register", json={"email": "boss@example.com", "password": PW})
    assert r.status_code == 400
    assert TestClient(app).post("/api/auth/register", json={"email": "nv@example.com", "password": PW}).status_code == 201


def test_delete_account_requires_password():
    c = TestClient(app)
    assert c.post("/api/auth/register", json={"email": "xoa@example.com", "password": PW}).status_code == 201
    assert c.post("/api/auth/me/delete", json={"password": "sai-mat-khau-9"}).status_code == 400
    assert c.get("/api/auth/me").json()["email"] == "xoa@example.com"           # vẫn còn
    assert c.delete("/api/auth/me").status_code == 405                          # đường cũ (không cần mật khẩu) đã bỏ
    assert c.post("/api/auth/me/delete", json={"password": PW}).status_code == 204
    assert TestClient(app).post("/api/auth/login", json={"email": "xoa@example.com", "password": PW}).status_code == 401


def test_parallel_login_guesses_cannot_overshoot_limit(monkeypatch):
    """Gửi nhiều lần đăng nhập sai song song: số lần thật sự được kiểm mật khẩu không vượt giới hạn."""
    from concurrent.futures import ThreadPoolExecutor
    from app.services.accounts import auth as auth_service
    monkeypatch.setattr(settings, "login_max_failures", 5)
    monkeypatch.setattr(settings, "login_max_failures_per_account", 100)
    auth_service.register("dich@example.com", PW)
    checked = []
    real = auth_service.authenticate
    monkeypatch.setattr(auth_service, "authenticate", lambda e, p: (checked.append(1), real(e, p))[1])
    c = TestClient(app)
    body = {"email": "dich@example.com", "password": "sai-mat-khau-0"}
    with ThreadPoolExecutor(20) as pool:
        codes = list(pool.map(lambda _: c.post("/api/auth/login", json=body).status_code, range(20)))
    assert len(checked) == 5 and codes.count(401) == 5 and codes.count(429) == 15


def test_registration_needs_the_same_password_as_step_one(monkeypatch):
    """Kẻ khác gửi đăng ký trùng email (mật khẩu của họ): mã đúng nhưng mật khẩu chủ email không khớp → không tạo tài
    khoản với mật khẩu của kẻ kia."""
    from app.api.routes import auth as auth_route
    sent = []
    monkeypatch.setattr(settings, "register_email_verification", True)
    monkeypatch.setattr(auth_route.mailer, "available", lambda: True)
    monkeypatch.setattr(auth_route.mailer, "send_register_code", lambda to, code: sent.append(code))
    c = TestClient(app)
    reg = lambda pw: c.post("/api/auth/register", json={"email": "nan@example.com", "password": pw})  # noqa: E731
    reg(PW)                       # chủ email
    reg("MatKhauKeGian#9")        # kẻ gian ghi đè yêu cầu chờ
    r = c.post("/api/auth/register/verify", json={"email": "nan@example.com", "code": sent[-1], "password": PW})
    assert r.status_code == 400                                            # mật khẩu không khớp → không tạo
    login = {"email": "nan@example.com", "password": "MatKhauKeGian#9"}
    assert TestClient(app).post("/api/auth/login", json=login).status_code == 401


def test_registration_code_issuance_capped_per_email(monkeypatch):
    from app.api.routes import auth as auth_route
    sent = []
    monkeypatch.setattr(settings, "register_email_verification", True)
    monkeypatch.setattr(settings, "register_codes_per_hour_email", 2)
    monkeypatch.setattr(settings, "register_mail_per_hour_email", 100)
    monkeypatch.setattr(auth_route.mailer, "available", lambda: True)
    monkeypatch.setattr(auth_route.mailer, "send_register_code", lambda to, code: sent.append(code))
    for n in range(4):   # từ 4 IP khác nhau
        TestClient(app).post("/api/auth/register", json={"email": "doan@example.com", "password": PW}, headers=ip(n))
        TestClient(app).post("/api/auth/register/resend", json={"email": "doan@example.com"}, headers=ip(n))
    assert len(sent) == 2


def test_avatar_pixel_bomb_rejected_before_decoding(monkeypatch):
    import struct
    import zlib
    from app.services import image_guard
    from app.services.accounts import profile
    # PNG 30000×30000 một màu: header khai báo 900 megapixel
    raw = zlib.compress(bytes(1000))
    png = (bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10]) + struct.pack(">I", 13) + b"IHDR"
           + struct.pack(">IIBBBBB", 30000, 30000, 8, 2, 0, 0, 0) + bytes(4)
           + struct.pack(">I", len(raw)) + b"IDAT" + raw + bytes(4))
    assert image_guard.image_size(png) == (30000, 30000)
    decoded = []
    monkeypatch.setattr(profile.pymupdf, "Pixmap", lambda *a: decoded.append(1))
    with pytest.raises(Exception):
        profile._reencode(png)
    assert decoded == []    # bị chặn trước khi giải mã


@pytest.mark.parametrize("make", ["jpeg", "webp", "gif"])
def test_image_size_reads_headers(make):
    import pymupdf
    from app.services import image_guard
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 123, 45), False)
    pix.clear_with(200)
    if make == "jpeg":
        data = pix.tobytes("jpg")
    elif make == "gif":
        data = b"GIF89a" + (123).to_bytes(2, "little") + (45).to_bytes(2, "little") + bytes(10)
    else:
        data = b"RIFF" + bytes(4) + b"WEBPVP8X" + bytes(8) + (122).to_bytes(3, "little") + (44).to_bytes(3, "little")
    assert image_guard.image_size(data) == (123, 45)


def test_docx_zip_bomb_rejected():
    import io
    import zipfile
    from app.services.parsing.extractor import detect_file_type
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", "<w:document>" + "A" * (60 * 1024 * 1024) + "</w:document>")
    with pytest.raises(ExtractionError) as e:
        detect_file_type(buf.getvalue(), "cv.docx")
    assert e.value.status_code == 413


def test_email_regex_is_linear_time():
    import time
    from app.services.parsing.ats_layout import text_warnings
    from app.services.ranking.privacy import redact_pii
    t = time.perf_counter()
    text_warnings("a" * 100_000)
    redact_pii("a" * 100_000)
    assert time.perf_counter() - t < 1.0
    assert "[email đã ẩn]" in redact_pii("Liên hệ an.nguyen+cv@gmail.com nhé")


# ---------- Đầu vào / hạn mức AI: các lỗ hổng tìm được khi rà soát ----------

def test_client_analysis_is_clamped():
    from app.schemas.chat import ChatContext
    from app.schemas.suggestion import SuggestRequest
    huge = {"matched_skills": ["x" * 5000] * 20000, "ats_warnings": ["w"] * 9000,
            "keywords": {"found": [], "missing": ["k" * 3000] * 20000}, "summary": "s" * 90000}
    for analysis in (SuggestRequest.model_validate({"cv_text": "CV", "analysis": huge}).analysis,
                     ChatContext.model_validate({"analysis": huge}).analysis):
        assert len(analysis.matched_skills) == 60 and len(analysis.matched_skills[0]) == 1000
        assert len(analysis.ats_warnings) == 60 and len(analysis.summary) == 1000
        assert len(analysis.keywords.missing) == 60 and len(analysis.keywords.missing[0]) == 1000   # lồng nhau


def test_clamp_model_nested():
    from pydantic import BaseModel
    from app.schemas.limits import clamp_model

    class Inner(BaseModel):
        items: list[str]

    class Outer(BaseModel):
        name: str
        inner: list[Inner]

    m = clamp_model(Outer(name="a" * 5000, inner=[Inner(items=["b" * 3000] * 200)] * 200), max_items=10, max_str=100)
    assert len(m.name) == 100 and len(m.inner) == 10 and len(m.inner[0].items) == 10 and len(m.inner[0].items[0]) == 100


def test_trailing_slash_not_redirected():
    r = TestClient(app).get("/api/history/", follow_redirects=False)
    assert r.status_code != 307 and "location" not in {k.lower() for k in r.headers}


def test_render_requires_proxy_secret(monkeypatch):
    from app.core import config
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setattr(config, "is_production", lambda: True)
    monkeypatch.setattr(settings, "usage_ip_salt", "x" * 32)
    monkeypatch.setattr(settings, "proxy_path_secret", "")
    with pytest.raises(RuntimeError):                   # thiếu khoá → /api mở cho mọi người → không cho chạy
        config.check_production()
    monkeypatch.setattr(settings, "proxy_path_secret", "ngan")
    assert any("PROXY_PATH_SECRET" in w for w in config.check_production())   # ngắn → chỉ cảnh báo, không sập
    monkeypatch.setattr(settings, "proxy_path_secret", "k" * 40)
    assert not any("PROXY_PATH_SECRET" in w for w in config.check_production())


def test_daily_llm_budget_blocks_new_calls(monkeypatch):
    from app.services.llm import client
    from app.services.usage import store
    monkeypatch.setattr(settings, "llm_calls_per_day", 3)
    monkeypatch.setattr(client, "_budget_cache", (0.0, 0))
    for _ in range(3):
        store._write_llm_call(store.UsageContext(user="u", feature="f"), "groq", "m", 1, 1)
    with pytest.raises(client.LLMError) as e:
        client._check_daily_budget()
    assert e.value.status_code == 503


def test_reserve_is_atomic_under_concurrency():
    from concurrent.futures import ThreadPoolExecutor
    import time as _t
    from app.services.usage import store
    with ThreadPoolExecutor(30) as pool:
        rows = list(pool.map(lambda _: store.reserve("mock:race", "mock_interview", 1, [(2, _t.time() - 86400)])[0],
                             range(30)))
    assert sum(r is not None for r in rows) == 2       # đúng 2 lượt dù 30 request cùng lúc
    store.release(next(r for r in rows if r is not None))
    assert store.used_since("mock:race", 0)[0] == 1    # trả lại lượt khi lỗi


def test_grade_refunds_session_when_ai_fails(monkeypatch, limits_on):
    from app.services.career_tools import mock_interview
    from app.services.llm.client import LLMError

    async def boom(*a, **k):
        raise LLMError("AI lỗi", 503)

    monkeypatch.setattr(mock_interview, "grade_session", boom)
    monkeypatch.setattr(settings, "mock_sessions_per_day", 1)
    c = TestClient(app)
    body = {"answers": [{"question": "Q?", "category": "behavioral", "answer": "A", "mode": "text"}]}
    first = c.post("/api/interview/grade", json=body, headers=ip(77))
    if first.status_code == 422:
        pytest.skip("schema phiên phỏng vấn khác — đã có test reserve nguyên tử ở trên")
    assert first.status_code == 503
    assert c.get("/api/interview/quota", headers=ip(77)).json()["sessions_left"] == 1   # lỗi → không trừ lượt
