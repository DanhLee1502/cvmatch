"""Đồng ý xử lý dữ liệu (đăng ký, gửi CV/câu hỏi tới AI) và đổi mật khẩu."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

PW = "mat-khau-du-dai-1"


@pytest.fixture
def consent_on(monkeypatch):
    monkeypatch.setattr(settings, "require_consent", True)


def consents():
    with sqlite3.connect(settings.app_db_path) as db:
        return db.execute("SELECT subject, kind, version FROM consents ORDER BY id").fetchall()


def test_register_requires_accepting_terms(consent_on):
    c = TestClient(app)
    r = c.post("/api/auth/register", json={"email": "a@example.com", "password": PW})
    assert r.status_code == 400 and "đồng ý" in r.json()["detail"]
    r = c.post("/api/auth/register", json={"email": "a@example.com", "password": PW, "accept_terms": True})
    assert r.status_code == 201
    assert consents() == [(f"user:{r.json()['id']}", "register", settings.consent_version)]


def test_ai_features_require_consent_header_and_log_first_time(consent_on):
    c = TestClient(app)
    body = {"message": ""}  # bị chặn trước khi tới phần kiểm tra nội dung
    r = c.post("/api/chat", json=body)
    assert r.status_code == 428 and "đồng ý" in r.json()["detail"]
    assert c.post("/api/chat", json=body, headers={"X-CVMatch-Consent": "phien-ban-cu"}).status_code == 428
    ok = {"X-CVMatch-Consent": settings.consent_version}
    assert c.post("/api/chat", json=body, headers=ok).status_code == 422   # qua được bước đồng ý
    assert c.post("/api/chat", json=body, headers=ok).status_code == 422
    rows = consents()
    assert len(rows) == 1 and rows[0][1:] == ("submit_cv", settings.consent_version)  # chỉ lưu lần đầu
    assert c.post("/api/extract/cv/text", json={"text": "CV"}).status_code != 428  # không gọi AI → không cần


def test_change_password_logs_out_other_devices():
    me, other = TestClient(app), TestClient(app)
    assert me.post("/api/auth/register", json={"email": "b@example.com", "password": PW}).status_code == 201
    assert other.post("/api/auth/login", json={"email": "b@example.com", "password": PW}).status_code == 200

    bad = me.post("/api/auth/password", json={"current_password": "sai-mat-khau", "new_password": "moi-dai-hon-8"})
    assert bad.status_code == 400 and "không đúng" in bad.json()["detail"]
    same = me.post("/api/auth/password", json={"current_password": PW, "new_password": PW})
    assert same.status_code == 400
    short = me.post("/api/auth/password", json={"current_password": PW, "new_password": "ngan"})
    assert short.status_code == 400

    assert me.post("/api/auth/password", json={"current_password": PW, "new_password": "mat-khau-moi-2"}).status_code == 204
    assert me.get("/api/auth/me").json()["email"] == "b@example.com"      # thiết bị đang dùng vẫn đăng nhập
    assert other.get("/api/auth/me").json() is None                       # thiết bị khác bị đăng xuất
    assert TestClient(app).post("/api/auth/login", json={"email": "b@example.com", "password": PW}).status_code == 401
    assert TestClient(app).post("/api/auth/login",
                                json={"email": "b@example.com", "password": "mat-khau-moi-2"}).status_code == 200


def test_change_password_requires_login():
    r = TestClient(app).post("/api/auth/password", json={"current_password": PW, "new_password": "mat-khau-moi-2"})
    assert r.status_code == 401


def test_delete_account_removes_consents(consent_on):
    c = TestClient(app)
    c.post("/api/auth/register", json={"email": "c@example.com", "password": PW, "accept_terms": True})
    assert consents()
    assert c.post("/api/auth/me/delete", json={"password": "mat-khau-du-dai-1"}).status_code == 204
    assert consents() == []


def test_guest_consents_expire_after_12_months(consent_on, monkeypatch):
    from app.services.accounts import consent

    old = 1_000_000.0
    monkeypatch.setattr(consent.time, "time", lambda: old)
    consent.record("abc123", "submit_cv")
    consent.record("user:7", "register")
    monkeypatch.setattr(consent, "_last_purge", 0.0)
    monkeypatch.setattr(consent.time, "time", lambda: old + consent.GUEST_KEEP_S + 10)
    consent.record("new-guest", "submit_cv")
    assert [r[0] for r in consents()] == ["user:7", "new-guest"]
