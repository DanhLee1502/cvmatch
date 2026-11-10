"""Mục 6 — tài khoản (email + mật khẩu), phiên đăng nhập bằng cookie, lịch sử phân tích."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.schemas.analysis import AssessmentOutput, RequirementJudgement
from app.schemas.jd import StructuredJD
from app.services.llm import client as llm

JD = StructuredJD(title="Backend Python", level="mid", domain="IT", min_years_experience=None,
                  required_skills=["Python"], nice_to_have_skills=[], responsibilities=[], education_requirements=[],
                  keywords=["Python"])
CV = "Nguyễn An\nan@example.com 0912345678\nKinh nghiệm\n- Python developer 3 năm\nHọc vấn\n- ĐH\nKỹ năng\n- Python"
BODY = {"cv_text": CV, "jd_text": "Tuyển Backend Python " * 10}
PASSWORD = "mat-khau-du-dai-1"


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    async def fake(*, schema, **kw):
        if schema is StructuredJD:
            return JD.model_copy(deep=True)
        return AssessmentOutput(judgements=[RequirementJudgement(id=0, status="met", evidence=["Python developer 3 năm"],
                                                                 note="")], relevant_years=3, cv_level="mid",
                                summary="Phù hợp.")
    monkeypatch.setattr(llm, "complete_json", fake)


def new_client() -> TestClient:
    return TestClient(app)


def register(c: TestClient, email="an@example.com", password=PASSWORD, name="An"):
    return c.post("/api/auth/register", json={"email": email, "password": password, "name": name})


# ---------- Tài khoản ----------

def test_register_login_me_logout():
    c = new_client()
    assert c.get("/api/auth/me").json() is None
    r = register(c, email="  An@Example.COM ")
    assert r.status_code == 201 and r.json()["email"] == "an@example.com"  # email chuẩn hoá
    cookie = r.headers["set-cookie"].lower()
    assert "cvmatch_session=" in cookie and "httponly" in cookie and "samesite=lax" in cookie
    assert c.get("/api/auth/me").json()["name"] == "An"

    assert c.post("/api/auth/logout").status_code == 204
    assert c.get("/api/auth/me").json() is None
    r = c.post("/api/auth/login", json={"email": "an@example.com", "password": PASSWORD})
    assert r.status_code == 200 and c.get("/api/auth/me").json()["email"] == "an@example.com"


def test_password_is_hashed_not_stored():
    register(new_client())
    with sqlite3.connect(settings.app_db_path) as db:
        stored = db.execute("SELECT password_hash FROM users").fetchone()[0]
    assert stored.startswith("scrypt$") and PASSWORD not in stored


@pytest.mark.parametrize(("email", "password", "status", "text"), [
    ("khong-phai-email", PASSWORD, 400, "Email không hợp lệ"),
    ("b@example.com", "ngan", 400, "từ 8 đến"),
    ("b@example.com", "11111111", 400, "quá dễ đoán"),
])
def test_register_validation(email, password, status, text):
    r = register(new_client(), email=email, password=password)
    assert r.status_code == status and text in r.json()["detail"]


def test_duplicate_email():
    register(new_client())
    r = register(new_client(), email="AN@example.com")
    assert r.status_code == 409 and "Quên mật khẩu" in r.json()["detail"]
    assert "đã được đăng ký" not in r.json()["detail"]   # không khẳng định email đã có tài khoản


def test_wrong_email_and_wrong_password_give_same_message():
    register(new_client())
    c = new_client()
    a = c.post("/api/auth/login", json={"email": "an@example.com", "password": "sai-mat-khau"})
    b = c.post("/api/auth/login", json={"email": "khong-ton-tai@example.com", "password": PASSWORD})
    assert a.status_code == b.status_code == 401
    assert a.json()["detail"] == b.json()["detail"] == "Email hoặc mật khẩu không đúng."


def test_brute_force_lockout(monkeypatch):
    monkeypatch.setattr(settings, "login_max_failures", 3)
    register(new_client())
    c = new_client()
    for _ in range(3):
        assert c.post("/api/auth/login", json={"email": "an@example.com", "password": "sai"}).status_code == 401
    r = c.post("/api/auth/login", json={"email": "an@example.com", "password": PASSWORD})  # đúng nhưng đang bị khoá
    assert r.status_code == 429 and "quá nhiều lần" in r.json()["detail"] and "Retry-After" in r.headers


def test_tampered_or_unknown_cookie_is_guest():
    c = new_client()
    c.cookies.set("cvmatch_session", "gia-mao")
    assert c.get("/api/auth/me").json() is None
    assert c.get("/api/history").status_code == 401


# ---------- Lịch sử ----------

def test_guest_analysis_is_not_saved():
    import os

    r = new_client().post("/api/analyze", json=BODY)
    assert r.status_code == 200 and r.json()["history_id"] is None
    # Khách không có cookie phiên → backend không hề mở CSDL tài khoản, nên không thể có gì được lưu
    assert not os.path.exists(settings.app_db_path)


def test_history_saved_listed_viewed_deleted():
    c = new_client()
    register(c)
    ids = [c.post("/api/analyze", json=BODY).json()["history_id"] for _ in range(2)]
    assert all(ids)
    lst = c.get("/api/history").json()
    assert lst["total"] == 2 and [i["id"] for i in lst["items"]] == ids[::-1]  # mới nhất trước
    assert lst["items"][0]["job_title"] == "Backend Python"

    detail = c.get(f"/api/history/{ids[0]}").json()
    assert detail["cv_text"] == CV and detail["result"]["overall_score"] > 0

    assert c.delete(f"/api/history/{ids[0]}").status_code == 204
    assert c.get(f"/api/history/{ids[0]}").status_code == 404
    assert c.delete("/api/history").status_code == 204
    assert c.get("/api/history").json()["total"] == 0


def test_users_cannot_see_each_others_history():
    a, b = new_client(), new_client()
    register(a, email="a@example.com")
    register(b, email="b@example.com")
    hid = a.post("/api/analyze", json=BODY).json()["history_id"]
    assert b.get(f"/api/history/{hid}").status_code == 404
    assert b.delete(f"/api/history/{hid}").status_code == 404
    assert b.get("/api/history").json()["total"] == 0
    assert a.get(f"/api/history/{hid}").status_code == 200  # vẫn còn


def test_history_keeps_only_latest(monkeypatch):
    monkeypatch.setattr(settings, "history_max_per_user", 2)
    c = new_client()
    register(c)
    for _ in range(3):
        c.post("/api/analyze", json=BODY)
    assert c.get("/api/history").json()["total"] == 2


def test_delete_account_removes_history_and_sessions():
    c = new_client()
    register(c)
    c.post("/api/analyze", json=BODY)
    assert c.post("/api/auth/me/delete", json={"password": "mat-khau-du-dai-1"}).status_code == 204
    assert c.get("/api/auth/me").json() is None
    with sqlite3.connect(settings.app_db_path) as db:
        counts = [db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("users", "sessions", "analyses")]
    assert counts == [0, 0, 0]
    assert new_client().post("/api/auth/login", json={"email": "an@example.com", "password": PASSWORD}).status_code == 401


# ---------- Hạn mức theo tài khoản ----------

def test_logged_in_users_get_higher_daily_limit(monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_per_minute", 100)
    monkeypatch.setattr(settings, "rate_limit_per_day", 1)
    monkeypatch.setattr(settings, "rate_limit_per_day_user", 3)
    guest = new_client()
    assert guest.post("/api/analyze", json=BODY).status_code == 200
    r = guest.post("/api/analyze", json=BODY)
    assert r.status_code == 429 and "Đăng nhập để có hạn mức cao hơn" in r.json()["detail"]

    user = new_client()
    register(user)
    assert [user.post("/api/analyze", json=BODY).status_code for _ in range(4)] == [200, 200, 200, 429]
