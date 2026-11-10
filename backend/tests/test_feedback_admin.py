"""Mục 8 — phản hồi người dùng và quyền quản trị (email trong ADMIN_EMAILS hoặc ADMIN_TOKEN)."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.schemas.analysis import AssessmentOutput, RequirementJudgement
from app.schemas.jd import StructuredJD
from app.services.llm import client as llm

PASSWORD = "mat-khau-du-dai-1"
BODY = {"cv_text": "Nguyễn An\n- Python developer 3 năm", "jd_text": "Tuyển Backend Python " * 10}


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    async def fake(*, schema, **kw):
        if schema is StructuredJD:
            return StructuredJD(title="Backend", level="mid", domain="IT", min_years_experience=None,
                                required_skills=["Python"], nice_to_have_skills=[], responsibilities=[],
                                education_requirements=[], keywords=["Python"])
        return AssessmentOutput(judgements=[RequirementJudgement(id=0, status="met", evidence=["Python developer 3 năm"],
                                                                 note="")], relevant_years=3, cv_level="mid", summary="ok")
    monkeypatch.setattr(llm, "complete_json", fake)


def user_client(email: str) -> TestClient:
    """Tạo tài khoản ở tầng dịch vụ (email quản trị không đăng ký thẳng qua API được khi tắt xác minh email)."""
    from app.services.accounts import auth as auth_service
    auth_service.register(email, PASSWORD)
    c = TestClient(app)
    assert c.post("/api/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200
    return c


def test_guest_and_user_feedback_and_overview(monkeypatch):
    monkeypatch.setattr(settings, "admin_emails", ["Boss@Example.com"])
    guest = TestClient(app)
    assert guest.post("/api/feedback", json={"rating": "helpful", "page": "analyze"}).status_code == 201
    user = user_client("an@example.com")
    hid = user.post("/api/analyze", json=BODY).json()["history_id"]
    r = user.post("/api/feedback", json={"rating": "not_helpful", "comment": "Chấm sai kỹ năng", "analysis_id": hid})
    assert r.status_code == 201

    boss = user_client("boss@example.com")
    assert boss.get("/api/admin/me").json() == {"is_admin": True}
    ov = boss.get("/api/admin/overview?days=1").json()
    assert ov["users_total"] == 2 and ov["analyses_saved"] == 1
    assert ov["feedback"] == {"helpful": 1, "not_helpful": 1}
    latest = ov["recent_feedback"][0]
    assert latest["comment"] == "Chấm sai kỹ năng" and latest["email"] == "an@example.com" and latest["analysis_id"] == hid
    usage = boss.get("/api/admin/usage?days=1").json()
    features = {r["feature"] for r in usage["requests"]}
    assert "analyze" in features and "feedback" not in features  # bộ đếm chống spam không tính là lượt dùng AI


def test_feedback_cannot_point_to_someone_elses_analysis():
    a, b = user_client("a@example.com"), user_client("b@example.com")
    hid = a.post("/api/analyze", json=BODY).json()["history_id"]
    assert b.post("/api/feedback", json={"rating": "helpful", "analysis_id": hid}).status_code == 201
    import sqlite3
    with sqlite3.connect(settings.app_db_path) as db:
        assert db.execute("SELECT analysis_id FROM feedback").fetchone()[0] is None


def test_feedback_validation_and_spam_limit(monkeypatch):
    c = TestClient(app)
    assert c.post("/api/feedback", json={"rating": "tuyệt"}).status_code == 422
    monkeypatch.setattr(settings, "feedback_per_hour", 2)
    assert [c.post("/api/feedback", json={"rating": "helpful"}).status_code for _ in range(3)] == [201, 201, 429]


def test_admin_access_rules(monkeypatch):
    assert TestClient(app).get("/api/admin/overview").status_code == 404  # chưa bật quản trị → ẩn hoàn toàn
    monkeypatch.setattr(settings, "admin_emails", ["boss@example.com"])
    assert TestClient(app).get("/api/admin/overview").status_code == 401   # khách
    normal = user_client("an@example.com")
    assert normal.get("/api/admin/overview").status_code == 403            # người dùng thường
    assert normal.get("/api/admin/me").json() == {"is_admin": False}
    monkeypatch.setattr(settings, "admin_token", "s3cret")
    r = TestClient(app).get("/api/admin/overview", headers={"Authorization": "Bearer s3cret"})
    assert r.status_code == 200                                            # script dùng token
