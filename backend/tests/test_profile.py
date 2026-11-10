"""Hồ sơ tài khoản: đổi tên + giới thiệu/mục tiêu/định hướng, ảnh đại diện, đổi email bằng mã gửi về email cũ."""

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.accounts import mailer

PASSWORD = "mat-khau-du-dai-1"
OLD = "an@example.com"
NEW = "an.moi@example.com"


@pytest.fixture
def mails(monkeypatch):
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(mailer, "send_email_change_code", lambda to, code: sent.append((to, code)))
    sent_notices.clear()  # thư báo gửi tới email cũ (xem test_change_email_flow)
    monkeypatch.setattr(mailer, "send_email_change_notice", lambda to, new: sent_notices.append((to, new)))
    return sent


sent_notices: list[tuple[str, str]] = []


def logged_in(email: str = OLD) -> TestClient:
    c = TestClient(app)
    r = c.post("/api/auth/register", json={"email": email, "password": PASSWORD, "name": "An"})
    assert r.status_code == 201, r.text
    return c


def _image(fmt: str, w: int = 900, h: int = 600, alpha: bool = False) -> bytes:
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, w, h), alpha)
    pix.clear_with(180)
    return pix.tobytes(fmt)


# ---------- Tên và giới thiệu ----------

def test_profile_requires_login():
    c = TestClient(app)
    assert c.get("/api/auth/profile").status_code == 401
    assert c.put("/api/auth/profile", json={"name": "x"}).status_code == 401
    assert c.get("/api/auth/avatar").status_code == 401


def test_update_name_and_profile():
    c = logged_in()
    assert c.get("/api/auth/profile").json() == {"about": "", "goals": "", "career_direction": "", "pending_email": None}
    r = c.put("/api/auth/profile", json={"name": "  Lê   Thành Danh ", "about": " Sinh viên CNTT\r\nthích dữ liệu ",
                                         "goals": "Thực tập AI", "career_direction": "Data Analyst → ML Engineer"})
    assert r.status_code == 200, r.text
    assert r.json()["about"] == "Sinh viên CNTT\nthích dữ liệu"
    assert c.get("/api/auth/me").json()["name"] == "Lê Thành Danh"
    assert c.get("/api/auth/profile").json()["career_direction"] == "Data Analyst → ML Engineer"
    # Ghi lại lần hai (cập nhật, không tạo bản ghi mới)
    assert c.put("/api/auth/profile", json={"name": "Danh", "about": "", "goals": "", "career_direction": ""}).status_code == 200
    assert c.get("/api/auth/profile").json()["goals"] == ""


def test_profile_too_long():
    c = logged_in()
    assert c.put("/api/auth/profile", json={"name": "A", "about": "x" * 2001}).status_code == 400
    assert c.put("/api/auth/profile", json={"name": "A" * 101}).status_code == 400


# ---------- Ảnh đại diện ----------

@pytest.mark.parametrize("fmt", ["png", "jpg"])
def test_avatar_upload_is_reencoded_square(fmt):
    c = logged_in()
    assert c.get("/api/auth/me").json()["avatar_version"] is None
    r = c.put("/api/auth/avatar", files={"file": (f"a.{fmt}", _image(fmt), "image/png")})
    assert r.status_code == 200, r.text
    assert r.json()["avatar_version"] is not None
    img = c.get("/api/auth/avatar")
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"
    assert "immutable" in img.headers["cache-control"]
    pix = pymupdf.Pixmap(img.content)
    assert (pix.width, pix.height) == (512, 512)

    assert c.delete("/api/auth/avatar").json()["avatar_version"] is None
    assert c.get("/api/auth/avatar").status_code == 404


def test_avatar_with_alpha_and_small_image():
    c = logged_in()
    r = c.put("/api/auth/avatar", files={"file": ("a.png", _image("png", 120, 300, alpha=True), "image/png")})
    assert r.status_code == 200, r.text
    assert pymupdf.Pixmap(c.get("/api/auth/avatar").content).width == 120


def test_avatar_rejects_non_images():
    c = logged_in()
    assert c.put("/api/auth/avatar", files={"file": ("a.gif", b"GIF89a" + b"0" * 50, "image/gif")}).status_code == 400
    assert c.put("/api/auth/avatar", files={"file": ("a.png", b"\x89PNG\r\n\x1a\n" + b"rac", "image/png")}).status_code == 400
    assert c.put("/api/auth/avatar", files={"file": ("a.jpg", b"", "image/jpeg")}).status_code == 400


def test_avatar_is_private_per_user():
    a = logged_in()
    a.put("/api/auth/avatar", files={"file": ("a.png", _image("png"), "image/png")})
    b = logged_in("binh@example.com")
    assert b.get("/api/auth/avatar").status_code == 404


# ---------- Đổi email ----------

def test_change_email_flow(mails):
    c = logged_in()
    other = TestClient(app)  # phiên trên thiết bị khác
    assert other.post("/api/auth/login", json={"email": OLD, "password": PASSWORD}).status_code == 200

    r = c.post("/api/auth/email/request", json={"new_email": " An.Moi@Example.com ", "password": PASSWORD})
    assert r.status_code == 200, r.text
    assert r.json()["pending_email"] == NEW
    assert mails == [(NEW, mails[0][1])]                 # mã gửi tới email MỚI (chứng minh sở hữu)
    assert sent_notices == [(OLD, NEW)]                  # email cũ chỉ nhận thư báo, không có mã
    code = mails[0][1]

    wrong = "000000" if code != "000000" else "111111"
    assert c.post("/api/auth/email/confirm", json={"code": wrong}).status_code == 400
    r = c.post("/api/auth/email/confirm", json={"code": code})
    assert r.status_code == 200, r.text
    assert r.json()["email"] == NEW
    assert c.get("/api/auth/me").json()["email"] == NEW          # phiên hiện tại vẫn đăng nhập
    assert other.get("/api/auth/me").json() is None               # thiết bị khác bị đăng xuất
    assert c.get("/api/auth/profile").json()["pending_email"] is None

    # Lần sau: đăng nhập bằng email mới, email cũ không dùng được nữa
    fresh = TestClient(app)
    assert fresh.post("/api/auth/login", json={"email": OLD, "password": PASSWORD}).status_code == 401
    assert fresh.post("/api/auth/login", json={"email": NEW, "password": PASSWORD}).status_code == 200
    # Mã đã dùng không dùng lại được
    assert c.post("/api/auth/email/confirm", json={"code": code}).status_code == 400


def test_change_email_checks(mails):
    c = logged_in()
    logged_in("binh@example.com")
    req = lambda email, pw=PASSWORD: c.post("/api/auth/email/request", json={"new_email": email, "password": pw})  # noqa: E731
    assert req(NEW, "sai-mat-khau-123").status_code == 400
    assert req("khong-hop-le").status_code == 400
    assert req(OLD).status_code == 400
    assert mails == []
    # Email mới đã có tài khoản: trả lời y hệt email chưa dùng (không dò được) nhưng không gửi mã; xác nhận không được
    taken = req("binh@example.com")
    assert taken.status_code == 200 and taken.json()["pending_email"] == "binh@example.com" and mails == []
    for guess in ("123456", "654321"):
        assert c.post("/api/auth/email/confirm", json={"code": guess}).status_code == 400
    assert c.get("/api/auth/me").json()["email"] == OLD


def test_change_email_code_attempts_limited(mails):
    c = logged_in()
    c.post("/api/auth/email/request", json={"new_email": NEW, "password": PASSWORD})
    code = mails[-1][1]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert c.post("/api/auth/email/confirm", json={"code": wrong}).status_code == 400
    # Hết lượt thử → mã bị huỷ, nhập đúng cũng không được
    assert c.post("/api/auth/email/confirm", json={"code": code}).status_code == 400
    assert c.get("/api/auth/me").json()["email"] == OLD


def test_change_email_cancel_and_resend_replaces_code(mails):
    c = logged_in()
    c.post("/api/auth/email/request", json={"new_email": NEW, "password": PASSWORD})
    first = mails[-1][1]
    c.post("/api/auth/email/request", json={"new_email": "an.khac@example.com", "password": PASSWORD})
    second = mails[-1][1]
    if first != second:  # mã của yêu cầu cũ không còn dùng được
        assert c.post("/api/auth/email/confirm", json={"code": first}).status_code == 400
    assert c.delete("/api/auth/email/request").status_code == 204
    assert c.post("/api/auth/email/confirm", json={"code": second}).status_code == 400
    assert c.get("/api/auth/me").json()["email"] == OLD


def test_change_email_mail_failure_cancels(monkeypatch):
    def boom(*_):
        raise RuntimeError("brevo down")
    monkeypatch.setattr(mailer, "send_email_change_code", boom)
    c = logged_in()
    r = c.post("/api/auth/email/request", json={"new_email": NEW, "password": PASSWORD})
    assert r.status_code == 502
    assert c.get("/api/auth/profile").json()["pending_email"] is None


def test_delete_account_removes_profile(mails):
    c = logged_in()
    c.put("/api/auth/profile", json={"name": "An", "about": "abc"})
    c.put("/api/auth/avatar", files={"file": ("a.png", _image("png"), "image/png")})
    c.post("/api/auth/email/request", json={"new_email": NEW, "password": PASSWORD})
    assert c.post("/api/auth/me/delete", json={"password": "mat-khau-du-dai-1"}).status_code == 204
    c2 = logged_in()  # đăng ký lại cùng email → hồ sơ trống
    assert c2.get("/api/auth/profile").json()["about"] == ""
    assert c2.get("/api/auth/avatar").status_code == 404
