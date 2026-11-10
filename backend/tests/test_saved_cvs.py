"""CV đã lưu trong tài khoản: chỉ chủ tài khoản xem/xoá được, giới hạn số lượng, tên trùng thì ghi đè."""

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

PASSWORD = "mat-khau-du-dai-1"


def logged_in(email: str) -> TestClient:
    c = TestClient(app)
    r = c.post("/api/auth/register", json={"email": email, "password": PASSWORD, "name": "An"})
    assert r.status_code == 201, r.text
    return c


def test_requires_login():
    c = TestClient(app)
    assert c.get("/api/cvs").status_code == 401
    assert c.post("/api/cvs", json={"name": "CV", "cv_text": "abc"}).status_code == 401


def test_save_list_get_delete():
    c = logged_in("an@example.com")
    r = c.post("/api/cvs", json={"name": "  CV   Backend ", "cv_text": "Nội dung CV"})
    assert r.status_code == 201, r.text
    saved = r.json()
    assert saved["name"] == "CV Backend" and saved["char_count"] == len("Nội dung CV")

    items = c.get("/api/cvs").json()
    assert [i["name"] for i in items] == ["CV Backend"] and "cv_text" not in items[0]
    assert c.get(f"/api/cvs/{saved['id']}").json()["cv_text"] == "Nội dung CV"

    # Tên trùng (không phân biệt hoa thường) → ghi đè, không tạo bản mới
    r = c.post("/api/cvs", json={"name": "cv backend", "cv_text": "Bản mới"})
    assert r.status_code == 201 and r.json()["id"] == saved["id"]
    assert len(c.get("/api/cvs").json()) == 1
    assert c.get(f"/api/cvs/{saved['id']}").json()["cv_text"] == "Bản mới"

    assert c.delete(f"/api/cvs/{saved['id']}").status_code == 204
    assert c.get(f"/api/cvs/{saved['id']}").status_code == 404
    assert c.delete(f"/api/cvs/{saved['id']}").status_code == 404


def test_other_user_cannot_read_or_delete():
    owner = logged_in("an@example.com")
    cv_id = owner.post("/api/cvs", json={"name": "CV", "cv_text": "bí mật"}).json()["id"]
    other = logged_in("binh@example.com")
    assert other.get(f"/api/cvs/{cv_id}").status_code == 404
    assert other.delete(f"/api/cvs/{cv_id}").status_code == 404
    assert other.get("/api/cvs").json() == []
    assert owner.get(f"/api/cvs/{cv_id}").status_code == 200


def test_limit_and_validation(monkeypatch):
    monkeypatch.setattr(settings, "saved_cvs_max_per_user", 2)
    c = logged_in("an@example.com")
    assert c.post("/api/cvs", json={"name": "A", "cv_text": "a"}).status_code == 201
    assert c.post("/api/cvs", json={"name": "B", "cv_text": "b"}).status_code == 201
    r = c.post("/api/cvs", json={"name": "C", "cv_text": "c"})
    assert r.status_code == 409 and "tối đa" in r.json()["detail"]
    assert c.post("/api/cvs", json={"name": "a", "cv_text": "ghi đè vẫn được"}).status_code == 201  # đủ số vẫn ghi đè

    assert c.post("/api/cvs", json={"name": "   ", "cv_text": "x"}).status_code == 422
    assert c.post("/api/cvs", json={"name": "X", "cv_text": "x" * 50_001}).status_code == 422
    assert c.post("/api/cvs", json={"name": "X" * 101, "cv_text": "x"}).status_code == 422


def test_delete_account_removes_saved_cvs():
    c = logged_in("an@example.com")
    c.post("/api/cvs", json={"name": "CV", "cv_text": "abc"})
    assert c.post("/api/auth/me/delete", json={"password": "mat-khau-du-dai-1"}).status_code == 204
    c2 = logged_in("an@example.com")  # đăng ký lại cùng email → không thấy CV cũ
    assert c2.get("/api/cvs").json() == []
