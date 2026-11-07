"""Cấu hình chạy thật: IP sau reverse proxy, kiểm tra cấu hình production, header bảo mật, healthcheck."""

import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.core import config
from app.core.config import settings
from app.core.rate_limit import client_ip
from app.main import app


def req(xff: str | None, host: str = "10.0.0.2") -> Request:
    headers = [(b"x-forwarded-for", xff.encode())] if xff is not None else []
    return Request({"type": "http", "headers": headers, "client": (host, 1234)})


def test_client_ip_ignores_header_unless_trusted(monkeypatch):
    monkeypatch.setattr(settings, "trust_proxy_headers", False)
    assert client_ip(req("1.2.3.4")) == "10.0.0.2"


def test_client_ip_takes_address_added_by_nearest_proxy(monkeypatch):
    monkeypatch.setattr(settings, "trust_proxy_headers", True)
    monkeypatch.setattr(settings, "proxy_hops", 1)
    assert client_ip(req("9.9.9.9, 5.6.7.8")) == "5.6.7.8"   # 9.9.9.9 do trình duyệt tự gửi → bỏ qua
    assert client_ip(req("5.6.7.8")) == "5.6.7.8"
    assert client_ip(req(None)) == "10.0.0.2"
    monkeypatch.setattr(settings, "proxy_hops", 2)              # Cloudflare + Caddy
    assert client_ip(req("9.9.9.9, 5.6.7.8, 172.68.1.1")) == "5.6.7.8"
    assert client_ip(req("5.6.7.8")) == "5.6.7.8"


def test_client_ip_auto_mode_skips_internal_proxies(monkeypatch):
    monkeypatch.setattr(settings, "trust_proxy_headers", True)
    monkeypatch.setattr(settings, "proxy_hops", 0)
    assert client_ip(req("9.9.9.9, 5.6.7.8, 10.16.0.3, 172.17.0.1")) == "5.6.7.8"
    assert client_ip(req("10.0.0.5")) == "10.0.0.5"


def test_check_production(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "development")
    assert config.check_production() == []
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "usage_ip_salt", "cvmatch-dev")
    with pytest.raises(RuntimeError, match="USAGE_IP_SALT"):
        config.check_production()
    monkeypatch.setattr(settings, "usage_ip_salt", "a" * 32)
    monkeypatch.setattr(settings, "session_cookie_secure", False)
    assert any("SESSION_COOKIE_SECURE" in w for w in config.check_production())


def test_security_headers_and_health():
    c = TestClient(app)
    for path in ("/health", "/api/health"):
        r = c.get(path)
        assert r.status_code == 200 and r.json() == {"status": "ok"}
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["cache-control"] == "no-store"


def test_proxy_path_secret(monkeypatch):
    import app.core.rate_limit as rl

    monkeypatch.setattr(settings, "proxy_path_secret", "bi-mat-123")
    seen = []
    orig = rl.client_ip
    monkeypatch.setattr(rl, "client_ip", lambda r: seen.append(orig(r)) or seen[-1])
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    c = TestClient(app)
    assert c.get("/api/auth/me").status_code == 403                  # gọi thẳng backend → chặn
    assert c.get("/health").status_code == 200                       # healthcheck vẫn mở
    assert c.get("/sai-bi-mat/api/auth/me").status_code == 404
    r = c.get("/bi-mat-123/api/auth/me")
    assert r.status_code == 200
    # Qua frontend: IP người dùng là phần tử đầu tiên của X-Forwarded-For (proxy sau chỉ nối thêm)
    c.post("/bi-mat-123/api/chat", json={"message": ""}, headers={"x-forwarded-for": "5.6.7.8, 76.76.21.1"})
    c.post("/api/chat", json={"message": ""}, headers={"x-forwarded-for": "9.9.9.9"})
    assert seen == ["5.6.7.8"]
