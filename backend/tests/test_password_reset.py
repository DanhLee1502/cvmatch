"""Quên mật khẩu: không lộ email đã đăng ký, mã dùng một lần, hết hạn, giới hạn số lần gửi."""

import sqlite3
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services.accounts import mailer

PW = "mat-khau-du-dai-1"
NEW = "mat-khau-moi-dai-2"
EMAIL = "a@example.com"


@pytest.fixture
def sent(monkeypatch):
    mails: list[tuple[str, str]] = []
    monkeypatch.setattr(mailer, "send_password_reset", lambda to, link: mails.append((to, link)))
    return mails


def register(email=EMAIL) -> TestClient:
    c = TestClient(app)
    assert c.post("/api/auth/register", json={"email": email, "password": PW}).status_code == 201
    return c


def forgot(email=EMAIL):
    return TestClient(app).post("/api/auth/forgot-password", json={"email": email})


def reset(token, password=NEW):
    return TestClient(app).post("/api/auth/reset-password", json={"token": token, "new_password": password})


def token_of(link: str) -> str:
    assert "#token=" in link  # nằm sau dấu #: không đi vào log máy chủ và header Referer
    return link.split("#token=")[1]


def can_login(password: str) -> bool:
    return TestClient(app).post("/api/auth/login", json={"email": EMAIL, "password": password}).status_code == 200


def test_unknown_and_known_email_get_same_response(sent):
    register()
    known, unknown = forgot(), forgot("khong-ton-tai@example.com")
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert [to for to, _ in sent] == [EMAIL]


def test_reset_changes_password_and_logs_out_all_devices(sent):
    device = register()
    forgot(" A@Example.com ")  # email được chuẩn hoá như lúc đăng nhập
    assert reset(token_of(sent[0][1])).status_code == 204
    assert not can_login(PW)
    assert can_login(NEW)
    assert device.get("/api/auth/me").json() is None


def test_token_is_single_use_and_stored_hashed(sent):
    register()
    forgot()
    token = token_of(sent[0][1])
    with sqlite3.connect(settings.app_db_path) as db:
        stored = db.execute("SELECT token_hash FROM password_resets").fetchone()[0]
    assert stored != token and token not in stored
    assert reset(token).status_code == 204
    again = reset(token, "mat-khau-khac-dai-3")
    assert again.status_code == 400 and "hết hạn" in again.json()["detail"]
    assert can_login(NEW)


def test_expired_token_rejected(sent):
    register()
    forgot()
    with sqlite3.connect(settings.app_db_path) as db:
        db.execute("UPDATE password_resets SET expires_at = ?", (time.time() - 1,))
    assert reset(token_of(sent[0][1])).status_code == 400
    assert can_login(PW)


def test_new_request_invalidates_previous_link(sent):
    register()
    forgot()
    forgot()
    assert reset(token_of(sent[0][1])).status_code == 400
    assert reset(token_of(sent[1][1])).status_code == 204


def test_weak_password_does_not_burn_token(sent):
    register()
    forgot()
    token = token_of(sent[0][1])
    assert reset(token, "ngan").status_code == 400
    assert reset(token).status_code == 204


@pytest.mark.parametrize("token", ["", "sai", "x" * 150])
def test_invalid_token_rejected(sent, token):
    register()
    assert reset(token).status_code == 400
    assert can_login(PW)


def test_per_email_limit_is_silent(sent, monkeypatch):
    monkeypatch.setattr(settings, "password_reset_per_hour_email", 2)
    register()
    assert [forgot().status_code for _ in range(4)] == [202] * 4
    assert len(sent) == 2


def test_per_ip_limit(sent, monkeypatch):
    monkeypatch.setattr(settings, "password_reset_per_hour_ip", 2)
    codes = [forgot(f"u{i}@example.com").status_code for i in range(3)]
    assert codes == [202, 202, 429]


def test_mail_failure_keeps_same_response(monkeypatch):
    def boom(to, link):
        raise httpx.ConnectError("mail down")
    monkeypatch.setattr(mailer, "send_password_reset", boom)
    register()
    assert forgot().status_code == 202


def test_production_without_mail_config_says_unavailable(sent, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "brevo_api_key", "")
    r = forgot()
    assert r.status_code == 503 and sent == []


def test_delete_account_removes_reset_tokens(sent):
    c = register()
    forgot()
    assert c.delete("/api/auth/me").status_code == 204
    with sqlite3.connect(settings.app_db_path) as db:
        assert db.execute("SELECT COUNT(*) FROM password_resets").fetchone()[0] == 0


def test_link_uses_configured_site_not_request_host(sent, monkeypatch):
    monkeypatch.setattr(settings, "public_app_url", "https://cvmatch.example/")
    register()
    TestClient(app).post("/api/auth/forgot-password", json={"email": EMAIL}, headers={"Host": "evil.example"})
    assert sent[0][1].startswith("https://cvmatch.example/reset-password#token=")


def test_brevo_request_format(monkeypatch):
    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append((url, headers, json))
        return httpx.Response(201, json={"messageId": "x"}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(settings, "brevo_api_key", "khoa-thu")
    monkeypatch.setattr(settings, "email_from", "gui@example.com")
    monkeypatch.setattr(settings, "public_app_url", "https://site/")
    mailer.send_password_reset(EMAIL, "https://site/reset-password#token=abc")
    url, headers, body = calls[0]
    assert 'src="https://site/apple-icon.png"' in body["htmlContent"] and 'alt="CVMatch"' in body["htmlContent"]
    assert url == mailer.BREVO_URL and headers["api-key"] == "khoa-thu"
    assert body["to"] == [{"email": EMAIL}] and body["sender"]["email"] == "gui@example.com"
    assert "#token=abc" in body["htmlContent"] and "#token=abc" in body["textContent"]


def test_brevo_error_raises(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: httpx.Response(401, request=httpx.Request("POST", url)))
    monkeypatch.setattr(settings, "brevo_api_key", "khoa-sai")
    monkeypatch.setattr(settings, "email_from", "gui@example.com")
    with pytest.raises(httpx.HTTPStatusError):
        mailer.send_password_reset(EMAIL, "https://site/x")
