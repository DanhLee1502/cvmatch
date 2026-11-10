"""Theo dõi đơn ứng tuyển: chỉ người đăng nhập, chỉ thấy đơn của mình, kiểm tra dữ liệu, xoá theo tài khoản."""

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

PW = "mat-khau-du-dai-1"


def user(email: str) -> TestClient:
    c = TestClient(app)
    assert c.post("/api/auth/register", json={"email": email, "password": PW}).status_code == 201
    return c


def test_requires_login():
    c = TestClient(app)
    assert c.get("/api/applications").status_code == 401
    assert c.post("/api/applications", json={"position": "Data Analyst"}).status_code == 401


def test_crud_and_isolation():
    a, b = user("a@example.com"), user("b@example.com")
    r = a.post("/api/applications", json={"company": " FPT ", "position": "Data Analyst Intern",
                                          "job_url": "https://itviec.com/it-jobs/abc", "applied_on": "2026-11-01",
                                          "notes": "Hẹn phỏng vấn tuần sau", "score": 78.5})
    assert r.status_code == 201, r.text
    item = r.json()
    assert item["company"] == "FPT" and item["status"] == "applied" and item["applied_on"] == "2026-11-01"
    assert [x["id"] for x in a.get("/api/applications").json()] == [item["id"]]
    assert b.get("/api/applications").json() == []                                       # người khác không thấy
    assert b.patch(f"/api/applications/{item['id']}", json={"status": "offer"}).status_code == 404
    assert b.delete(f"/api/applications/{item['id']}").status_code == 404
    r = a.patch(f"/api/applications/{item['id']}", json={"status": "interview", "notes": "Vòng 2"})
    assert r.status_code == 200 and r.json()["status"] == "interview" and r.json()["company"] == "FPT"
    assert a.delete(f"/api/applications/{item['id']}").status_code == 204
    assert a.get("/api/applications").json() == []


def test_validation():
    a = user("v@example.com")
    post = lambda body: a.post("/api/applications", json=body)  # noqa: E731
    assert post({"position": ""}).status_code == 422
    assert post({"position": "   "}).status_code == 422
    assert post({"position": "Dev", "job_url": "javascript:alert(1)"}).status_code == 422   # không nhận link lạ
    assert post({"position": "Dev", "status": "hired"}).status_code == 422
    assert post({"position": "Dev", "score": 140}).status_code == 422
    assert post({"position": "Dev", "applied_on": "2026-13-40"}).status_code == 422
    assert post({"position": "Dev", "job_url": ""}).json()["job_url"] is None


def test_analysis_id_only_links_own_history():
    a, b = user("x@example.com"), user("y@example.com")
    from app.schemas.analysis import AnalysisResult
    from app.services.accounts import auth as auth_service, history
    other = auth_service.authenticate("y@example.com", PW)
    foreign = history.save(other.id, "cv", "jd", AnalysisResult(job_title="X", overall_score=50))
    r = a.post("/api/applications", json={"position": "Dev", "analysis_id": foreign})
    assert r.status_code == 201 and r.json()["analysis_id"] is None                       # không trỏ sang lịch sử người khác


def test_limit_and_account_deletion(monkeypatch):
    monkeypatch.setattr(settings, "applications_max_per_user", 2)
    a = user("z@example.com")
    for i in range(2):
        assert a.post("/api/applications", json={"position": f"Dev {i}"}).status_code == 201
    assert a.post("/api/applications", json={"position": "Dev 3"}).status_code == 409
    assert a.post("/api/auth/me/delete", json={"password": PW}).status_code == 204
    from app.db.database import db
    with db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0] == 0
