"""Thống kê truy cập ẩn danh: phân loại nguồn/thiết bị, bỏ bot, muối theo ngày, tổng hợp cho trang quản trị."""

import sqlite3
from datetime import datetime

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services.usage import traffic

CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"


def ts(day: str, hour: int) -> float:
    return datetime.fromisoformat(f"{day}T{hour:02d}:30:00+07:00").timestamp()


def test_classifiers():
    assert traffic.source_of("https://www.google.com.vn/search?q=cv") == "Google"
    assert traffic.source_of("https://l.facebook.com/l.php?u=x") == "Facebook"
    assert traffic.source_of("https://zalo.me/g/abc") == "Zalo"
    assert traffic.source_of("") == "Trực tiếp"
    assert traffic.source_of("", "facebook") == "Facebook"
    assert traffic.source_of("https://www.example.edu.vn/bai-viet/123?email=a@b.c") == "example.edu.vn"  # chỉ giữ tên miền
    assert traffic.device_of(IPHONE) == "mobile" and traffic.device_of(CHROME) == "desktop"
    assert traffic.device_of("Mozilla/5.0 (iPad; CPU OS 17_0)") == "tablet"
    assert traffic.normalize_path("/history/123?x=1") == "/history/[id]"
    assert traffic.normalize_path("") == "/"
    assert traffic.is_bot("Googlebot/2.1") and traffic.is_bot("Mozilla/5.0 HeadlessChrome/120") and traffic.is_bot("")
    assert not traffic.is_bot(CHROME)
    assert traffic.country_of("vn", "") == "VN"
    assert traffic.country_of("", "Asia/Ho_Chi_Minh") == "VN"
    assert traffic.country_of("XX", "") == ""
    assert traffic.country_of("", "Asia/Bangkok", "vi-VN") == "VN"  # Windows VN hay đặt múi giờ Bangkok
    assert traffic.country_of("", "Asia/Bangkok", "en-US") == "TH"


def test_record_summary_and_funnel(monkeypatch):
    day = traffic.now_vn().strftime("%Y-%m-%d")
    t9, t21 = ts(day, 9), ts(day, 21)
    # Khách A (máy tính, từ Google): xem trang chủ, /analyze, rồi phân tích
    for path in ("/", "/analyze"):
        traffic.record("view", ip="1.1.1.1", user_agent=CHROME, path=path, referrer="https://www.google.com/", ts=t9)
    traffic.record("analyze", ip="1.1.1.1", user_agent=CHROME, ts=t9)
    # Khách B (điện thoại, trực tiếp): xem /analyze nhưng không phân tích
    traffic.record("view", ip="2.2.2.2", user_agent=IPHONE, path="/analyze", tz="Asia/Ho_Chi_Minh", ts=t21)
    # Lượt xem sau trong cùng tab (entry=False) không tính lại nguồn
    traffic.record("view", ip="1.1.1.1", user_agent=CHROME, path="/tools", entry=False, ts=t9)
    # Bot không được tính
    assert not traffic.record("view", ip="3.3.3.3", user_agent="Googlebot/2.1", path="/", ts=t21)

    s = traffic.summary(7)
    assert s["totals"] == {"views": 4, "visitors": 2}
    assert len(s["daily"]) == 7 and s["daily"][-1] == {"day": day, "views": 4, "visitors": 2}
    assert s["hourly"][9] == {"hour": 9, "views": 3, "visitors": 1} and s["hourly"][21]["visitors"] == 1
    assert s["pages"][0] == {"path": "/analyze", "views": 2, "visitors": 2}
    assert {x["name"]: x["visitors"] for x in s["sources"]} == {"Google": 1, "Trực tiếp": 1}
    assert {x["name"]: x["visitors"] for x in s["devices"]} == {"desktop": 1, "mobile": 1}
    assert {"code": "VN", "visitors": 1} in s["countries"]
    assert s["funnel"] == {"analyze_viewers": 2, "analyze_runners": 1, "analyze_runs": 1, "rate": 0.5}


def test_no_raw_ip_stored_and_old_salts_deleted():
    traffic.record("view", ip="203.0.113.7", user_agent=CHROME, path="/", ts=ts("2026-01-01", 10))
    old = traffic.visitor_id("203.0.113.7", CHROME, "2026-01-01")
    traffic.visitor_id("203.0.113.7", CHROME, "2026-01-02")  # sang ngày mới → muối ngày cũ bị xoá
    with sqlite3.connect(settings.usage_db_path) as db:
        dump = "\n".join(db.iterdump())
        days = [r[0] for r in db.execute("SELECT day FROM traffic_salts")]
    assert "203.0.113.7" not in dump
    assert days == ["2026-01-02"]
    # Muối cũ đã mất: cùng IP + trình duyệt cho ra mã khác (không nối được qua ngày)
    assert traffic.visitor_id("203.0.113.7", CHROME, "2026-01-01") != old


def test_track_endpoint_and_admin(monkeypatch):
    c = TestClient(app, headers={"user-agent": CHROME})
    assert c.post("/api/track", json={"path": "/tools", "referrer": "https://zalo.me/x"}).status_code == 204
    assert c.post("/api/track", json={"path": "/admin"}).status_code == 204  # trang quản trị không tính
    assert c.post("/api/track", json={"path": "x" * 301}).status_code == 422
    assert TestClient(app, headers={"user-agent": "curl/8.0"}).post("/api/track", json={"path": "/"}).status_code == 204

    assert c.get("/api/admin/traffic").status_code == 404  # chưa bật quản trị
    monkeypatch.setattr(settings, "admin_token", "t" * 32)
    r = c.get("/api/admin/traffic?days=1", headers={"Authorization": "Bearer " + "t" * 32})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["totals"] == {"views": 1, "visitors": 1}
    assert body["pages"] == [{"path": "/tools", "views": 1, "visitors": 1}]
    assert body["sources"] == [{"name": "Zalo", "visitors": 1}]
    # Quốc gia do frontend/src/proxy.ts chép từ Vercel được ưu tiên hơn đoán theo múi giờ
    c.post("/api/track", json={"path": "/", "tz": "Asia/Tokyo"}, headers={"x-cvmatch-country": "vn"})
    r = c.get("/api/admin/traffic?days=1", headers={"Authorization": "Bearer " + "t" * 32})
    assert {"code": "VN", "visitors": 1} in r.json()["countries"]


def test_disabled(monkeypatch):
    monkeypatch.setattr(settings, "traffic_enabled", False)
    assert not traffic.record("view", ip="1.1.1.1", user_agent=CHROME, path="/")
    assert traffic.summary(1)["totals"]["views"] == 0
