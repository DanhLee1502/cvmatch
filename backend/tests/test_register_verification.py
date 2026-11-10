"""Đăng ký phải nhập mã gửi tới email: tài khoản chỉ được tạo khi nhập đúng mã; trang web trả lời giống hệt nhau
dù email đã có tài khoản hay chưa (không dò được email nào đã đăng ký)."""

import pytest
from fastapi.testclient import TestClient

from app.api.routes import auth as auth_route
from app.core.config import settings
from app.main import app
from app.services.accounts import auth

PW = "MatKhau#2026"


@pytest.fixture
def mails(monkeypatch):
    sent: list[tuple[str, str, str | None]] = []
    monkeypatch.setattr(settings, "register_email_verification", True)
    monkeypatch.setattr(auth_route.mailer, "available", lambda: True)
    monkeypatch.setattr(auth_route.mailer, "send_register_code", lambda to, code: sent.append(("code", to, code)))
    monkeypatch.setattr(auth_route.mailer, "send_register_existing", lambda to: sent.append(("existing", to, None)))
    return sent


def reg(c, email="an@example.com", password=PW, name="An"):
    return c.post("/api/auth/register", json={"email": email, "password": password, "name": name, "accept_terms": True})


def test_account_created_only_after_correct_code(mails):
    c = TestClient(app)
    r = reg(c, email="An@Example.com")
    assert r.status_code == 202 and r.json()["verification_required"] is True and r.json()["email"] == "an@example.com"
    assert "cvmatch_session" not in r.cookies and c.get("/api/auth/me").json() is None
    assert not auth.email_registered("an@example.com")                     # chưa có tài khoản
    kind, to, code = mails[-1]
    assert kind == "code" and to == "an@example.com" and len(code) == 6
    wrong = "000000" if code != "000000" else "111111"
    assert c.post("/api/auth/register/verify", json={"email": "an@example.com", "code": wrong, "password": PW}).status_code == 400
    r = c.post("/api/auth/register/verify", json={"email": "AN@example.com", "code": code, "password": PW})
    assert r.status_code == 201 and r.json()["email"] == "an@example.com" and r.json()["name"] == "An"
    assert c.get("/api/auth/me").json()["email"] == "an@example.com"     # đã đăng nhập
    # mã chỉ dùng được một lần; mật khẩu đăng ký dùng để đăng nhập được
    assert c.post("/api/auth/register/verify", json={"email": "an@example.com", "code": code, "password": PW}).status_code == 400
    assert TestClient(app).post("/api/auth/login", json={"email": "an@example.com", "password": PW}).status_code == 200


def test_existing_email_looks_the_same_but_gets_a_notice_instead_of_a_code(mails):
    c = TestClient(app)
    new = reg(c, email="moi@example.com")
    code = mails[-1][2]
    c.post("/api/auth/register/verify", json={"email": "moi@example.com", "code": code, "password": PW})
    mails.clear()
    again = reg(TestClient(app), email="moi@example.com", password="KhacHoanToan#1")
    fresh = reg(TestClient(app), email="chua-co@example.com")
    assert again.status_code == fresh.status_code == new.status_code == 202
    assert set(again.json()) == set(fresh.json()) and again.json()["verification_required"] is True
    assert ("existing", "moi@example.com", None) in mails                 # chủ email được báo, không có mã
    for guess in ("123456", "654321"):
        assert TestClient(app).post("/api/auth/register/verify",
                                    json={"email": "moi@example.com", "code": guess, "password": PW}).status_code == 400
    # mật khẩu cũ vẫn đúng: đăng ký lại không ghi đè tài khoản có sẵn
    assert TestClient(app).post("/api/auth/login", json={"email": "moi@example.com", "password": PW}).status_code == 200


def test_too_many_wrong_codes_cancels_the_request(mails, monkeypatch):
    monkeypatch.setattr(settings, "password_reset_max_attempts", 3)
    monkeypatch.setattr(settings, "login_max_failures", 100)   # giới hạn theo IP không chen vào
    c = TestClient(app)
    reg(c)
    code = mails[-1][2]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(3):
        assert c.post("/api/auth/register/verify", json={"email": "an@example.com", "code": wrong, "password": PW}).status_code == 400
    assert c.post("/api/auth/register/verify", json={"email": "an@example.com", "code": code, "password": PW}).status_code == 400
    assert not auth.email_registered("an@example.com")


def test_expired_code_rejected(mails, monkeypatch):
    monkeypatch.setattr(settings, "register_code_ttl_min", 0)
    c = TestClient(app)
    reg(c)
    assert c.post("/api/auth/register/verify", json={"email": "an@example.com", "code": mails[-1][2], "password": PW}).status_code == 400


def test_resend_replaces_code(mails):
    c = TestClient(app)
    reg(c)
    old = mails[-1][2]
    assert c.post("/api/auth/register/resend", json={"email": "an@example.com"}).status_code == 202
    new = mails[-1][2]
    assert mails[-1][0] == "code"
    if new != old:
        assert c.post("/api/auth/register/verify", json={"email": "an@example.com", "code": old, "password": PW}).status_code == 400
    assert c.post("/api/auth/register/verify", json={"email": "an@example.com", "code": new, "password": PW}).status_code == 201


def test_resend_for_unknown_or_existing_email(mails):
    c = TestClient(app)
    mails.clear()
    assert c.post("/api/auth/register/resend", json={"email": "khong-ai@example.com"}).status_code == 202
    assert mails == []                                                       # không có yêu cầu nào → không gửi gì
    reg(c, email="co@example.com")
    c.post("/api/auth/register/verify", json={"email": "co@example.com", "code": mails[-1][2], "password": PW})
    assert c.post("/api/auth/register/resend", json={"email": "co@example.com"}).status_code == 202
    assert mails[-1] == ("existing", "co@example.com", None)


def test_mail_cap_per_address(mails, monkeypatch):
    monkeypatch.setattr(settings, "register_mail_per_hour_email", 2)
    for _ in range(4):
        assert reg(TestClient(app), email="nan-nhan@example.com").status_code == 202
    assert len([m for m in mails if m[1] == "nan-nhan@example.com"]) == 2   # không dùng web để spam hộp thư người khác


def test_validation_happens_before_any_email(mails):
    r = reg(TestClient(app), password="ngan")
    assert r.status_code == 400 and mails == []


def test_switch_off_or_mail_unavailable_registers_directly(mails, monkeypatch):
    monkeypatch.setattr(settings, "register_email_verification", False)
    r = reg(TestClient(app), email="tat@example.com")
    assert r.status_code == 201 and r.json()["email"] == "tat@example.com" and mails == []
    monkeypatch.setattr(settings, "register_email_verification", True)
    monkeypatch.setattr(auth_route.mailer, "available", lambda: False)     # máy chủ chưa gửi được email
    r = reg(TestClient(app), email="khong-mail@example.com")
    assert r.status_code == 201 and mails == []
    assert TestClient(app).post("/api/auth/register/resend", json={"email": "x@example.com"}).status_code == 404
