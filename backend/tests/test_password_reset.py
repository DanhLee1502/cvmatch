"""Quên mật khẩu bằng mã 6 số: không lộ email đã đăng ký, mã dùng một lần, hết hạn, giới hạn nhập sai và số thư."""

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
    monkeypatch.setattr(mailer, "send_password_reset_code", lambda to, code: mails.append((to, code)))
    return mails


def register(email=EMAIL) -> TestClient:
    c = TestClient(app)
    assert c.post("/api/auth/register", json={"email": email, "password": PW}).status_code == 201
    return c


def forgot(email=EMAIL):
    return TestClient(app).post("/api/auth/forgot-password", json={"email": email})


def reset(code, password=NEW, email=EMAIL):
    return TestClient(app).post("/api/auth/reset-password", json={"email": email, "code": code, "new_password": password})


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


def can_login(password: str) -> bool:
    return TestClient(app).post("/api/auth/login", json={"email": EMAIL, "password": password}).status_code == 200


def test_unknown_and_known_email_get_same_response(sent):
    register()
    known, unknown = forgot(), forgot("khong-ton-tai@example.com")
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert [to for to, _ in sent] == [EMAIL]
    assert len(sent[0][1]) == 6 and sent[0][1].isdigit()


def test_reset_changes_password_and_logs_out_all_devices(sent):
    device = register()
    forgot(" A@Example.com ")  # email được chuẩn hoá như lúc đăng nhập
    assert reset(sent[0][1], email=" A@example.COM ").status_code == 204
    assert not can_login(PW)
    assert can_login(NEW)
    assert device.get("/api/auth/me").json() is None


def test_code_is_single_use_and_not_stored_plain(sent):
    register()
    forgot()
    code = sent[0][1]
    with sqlite3.connect(settings.app_db_path) as db:
        stored = db.execute("SELECT code_hash FROM password_reset_codes").fetchone()[0]
    assert code not in stored and len(stored) == 64
    assert reset(code).status_code == 204
    again = reset(code, "mat-khau-khac-dai-3")
    assert again.status_code == 400 and "hết hạn" in again.json()["detail"]
    assert can_login(NEW)


def test_code_only_works_for_its_own_account(sent):
    register()
    register("b@example.com")
    forgot()
    assert reset(sent[0][1], email="b@example.com").status_code == 400
    assert can_login(PW)


def test_expired_code_rejected(sent):
    register()
    forgot()
    with sqlite3.connect(settings.app_db_path) as db:
        db.execute("UPDATE password_reset_codes SET expires_at = ?", (time.time() - 1,))
    assert reset(sent[0][1]).status_code == 400
    assert can_login(PW)


def test_new_request_invalidates_previous_code(sent, monkeypatch):
    register()
    forgot()
    forgot()
    first, second = sent[0][1], sent[1][1]
    if first != second:  # xác suất 1/1.000.000 hai mã trùng nhau
        assert reset(first).status_code == 400
    assert reset(second).status_code == 204


def test_too_many_wrong_codes_kill_the_code(sent, monkeypatch):
    monkeypatch.setattr(settings, "password_reset_max_attempts", 3)
    register()
    forgot()
    code = sent[0][1]
    assert [reset(wrong(code)).status_code for _ in range(3)] == [400] * 3
    assert reset(code).status_code == 400   # đúng mã nhưng đã hết lượt
    assert can_login(PW)
    with sqlite3.connect(settings.app_db_path) as db:
        assert db.execute("SELECT COUNT(*) FROM password_reset_codes").fetchone()[0] == 0


def test_wrong_attempts_persist(sent):
    register()
    forgot()
    reset(wrong(sent[0][1]))
    with sqlite3.connect(settings.app_db_path) as db:
        assert db.execute("SELECT attempts FROM password_reset_codes").fetchone()[0] == 1


def test_weak_password_does_not_use_an_attempt(sent):
    register()
    forgot()
    code = sent[0][1]
    r = reset(code, "ngan")
    assert r.status_code == 400 and "Mật khẩu" in r.json()["detail"]
    with sqlite3.connect(settings.app_db_path) as db:
        assert db.execute("SELECT attempts FROM password_reset_codes").fetchone()[0] == 0
    assert reset(code).status_code == 204


@pytest.mark.parametrize("code", ["", "12345", "abcdef", "1234567"])
def test_malformed_code_rejected(sent, code):
    register()
    forgot()
    assert reset(code).status_code == 400
    assert can_login(PW)


def verify(code, email=EMAIL):
    return TestClient(app).post("/api/auth/verify-reset-code", json={"email": email, "code": code})


def attempts() -> int:
    with sqlite3.connect(settings.app_db_path) as db:
        return db.execute("SELECT attempts FROM password_reset_codes").fetchone()[0]


def test_verify_then_reset(sent):
    register()
    forgot()
    code = sent[0][1]
    assert verify(code).status_code == 204
    assert can_login(PW)           # kiểm tra mã chưa đổi gì
    assert attempts() == 0         # nhập đúng không mất lượt
    assert reset(code).status_code == 204
    assert can_login(NEW)


def test_verify_wrong_code_counts_and_kills_code(sent, monkeypatch):
    monkeypatch.setattr(settings, "password_reset_max_attempts", 2)
    register()
    forgot()
    code = sent[0][1]
    r = verify(wrong(code))
    assert r.status_code == 400 and "Mã xác nhận" in r.json()["detail"]
    assert attempts() == 1
    assert verify(wrong(code)).status_code == 400
    assert verify(code).status_code == 400   # đúng mã nhưng đã hết lượt
    assert reset(code).status_code == 400
    assert can_login(PW)


def test_right_code_after_some_wrong_keeps_remaining_attempts(sent):
    register()
    forgot()
    code = sent[0][1]
    verify(wrong(code))
    assert verify(code).status_code == 204
    assert attempts() == 1


def test_verify_does_not_replace_the_password_step(sent):
    """Qua được bước kiểm tra vẫn phải có mã đúng ở bước đổi mật khẩu."""
    register()
    forgot()
    code = sent[0][1]
    assert verify(code).status_code == 204
    assert reset(wrong(code)).status_code == 400
    assert can_login(PW)


def test_verify_failures_limited_per_ip(sent, monkeypatch):
    monkeypatch.setattr(settings, "login_max_failures", 2)
    assert [verify("123456", f"u{i}@example.com").status_code for i in range(3)] == [400, 400, 429]


def test_unknown_email_and_wrong_code_look_the_same(sent):
    register()
    forgot()
    a = reset(wrong(sent[0][1]))
    b = reset("123456", email="khong-ton-tai@example.com")
    assert a.status_code == b.status_code == 400 and a.json() == b.json()


def test_failed_codes_limited_per_ip_across_accounts(sent, monkeypatch):
    monkeypatch.setattr(settings, "login_max_failures", 3)
    codes = [reset("123456", email=f"u{i}@example.com").status_code for i in range(4)]
    assert codes == [400, 400, 400, 429]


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
    def boom(to, code):
        raise httpx.ConnectError("mail down")
    monkeypatch.setattr(mailer, "send_password_reset_code", boom)
    register()
    assert forgot().status_code == 202


def test_production_without_mail_config_says_unavailable(sent, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "brevo_api_key", "")
    r = forgot()
    assert r.status_code == 503 and sent == []


def test_delete_account_removes_codes(sent):
    c = register()
    forgot()
    assert c.post("/api/auth/me/delete", json={"password": "mat-khau-du-dai-1"}).status_code == 204
    with sqlite3.connect(settings.app_db_path) as db:
        assert db.execute("SELECT COUNT(*) FROM password_reset_codes").fetchone()[0] == 0


def test_brevo_request_format(monkeypatch):
    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append((url, headers, json))
        return httpx.Response(201, json={"messageId": "x"}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(settings, "brevo_api_key", "khoa-thu")
    monkeypatch.setattr(settings, "email_from", "gui@example.com")
    monkeypatch.setattr(settings, "public_app_url", "https://site/")
    mailer.send_password_reset_code(EMAIL, "042917")
    url, headers, body = calls[0]
    assert 'src="https://site/apple-icon.png"' in body["htmlContent"] and 'alt="CVMatch"' in body["htmlContent"]
    assert url == mailer.BREVO_URL and headers["api-key"] == "khoa-thu"
    assert body["to"] == [{"email": EMAIL}] and body["sender"]["email"] == "gui@example.com"
    assert "042917" in body["htmlContent"] and "042917" in body["textContent"]
    assert "042917" not in body["subject"]  # không lộ mã trên thông báo màn hình khoá


def test_brevo_error_raises(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: httpx.Response(401, request=httpx.Request("POST", url)))
    monkeypatch.setattr(settings, "brevo_api_key", "khoa-sai")
    monkeypatch.setattr(settings, "email_from", "gui@example.com")
    with pytest.raises(httpx.HTTPStatusError):
        mailer.send_password_reset_code(EMAIL, "123456")
