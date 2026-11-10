"""Mục 8 — giới hạn lượt dùng theo IP, log chi phí AI, API thống kê quản trị."""

import json
import sqlite3
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.schemas.analysis import AssessmentOutput
from app.schemas.jd import StructuredJD
from app.services.llm import client as llm
from app.services.llm import openai_compat
from app.services.usage import store

JD = {"title": "Backend", "level": "mid", "domain": "IT", "min_years_experience": None, "required_skills": ["Python"],
      "nice_to_have_skills": [], "responsibilities": [], "education_requirements": [], "keywords": ["Python"]}
CV = "Nguyễn An\nan@example.com 0912345678\nKinh nghiệm\n- Python developer 3 năm\nHọc vấn\n- ĐH\nKỹ năng\n- Python"
BODY = {"cv_text": CV, "jd_text": "Tuyển Backend Python " * 10}


@pytest.fixture
def fake_groq_ok(monkeypatch):
    """Nhà cung cấp Groq giả: trả JD/đánh giá hợp lệ và có số token để kiểm tra log chi phí."""
    calls = []

    class Completions:
        async def create(self, **kwargs):
            calls.append(kwargs)
            schema_name = kwargs["response_format"]["json_schema"]["name"]
            if schema_name == "StructuredJD":
                content = json.dumps(JD)
            else:
                content = json.dumps({"judgements": [{"id": 0, "status": "met", "evidence": ["Python developer 3 năm"],
                                                      "note": ""}], "relevant_years": 3, "cv_level": "mid",
                                      "summary": "Phù hợp."})
            return NS(choices=[NS(message=NS(content=content), finish_reason="stop")],
                      usage=NS(prompt_tokens=1000, completion_tokens=200))

    monkeypatch.setattr(settings, "groq_api_key", "test")
    monkeypatch.setattr(settings, "llm_provider", "groq")
    monkeypatch.setattr(openai_compat, "_client", NS(chat=NS(completions=Completions())))
    return calls


client = TestClient(app)


def post(ip: str = "1.1.1.1", path: str = "/api/analyze", body=BODY):
    # TestClient luôn có IP "testclient" → dùng X-Forwarded-For (bật trust_proxy_headers) để giả lập nhiều người
    return client.post(path, json=body, headers={"X-Forwarded-For": ip})


@pytest.fixture
def limits(monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(settings, "trust_proxy_headers", True)
    monkeypatch.setattr(settings, "rate_limit_per_minute", 3)
    monkeypatch.setattr(settings, "rate_limit_per_day", 5)


def test_per_minute_limit_with_retry_after(fake_groq_ok, limits):
    assert [post().status_code for _ in range(3)] == [200, 200, 200]
    r = post()
    assert r.status_code == 429 and "thao tác hơi nhanh" in r.json()["detail"]
    assert 1 <= int(r.headers["Retry-After"]) <= 60
    assert post(ip="2.2.2.2").status_code == 200  # người khác không bị ảnh hưởng


def test_daily_limit(fake_groq_ok, limits, monkeypatch):
    old = __import__("time").time() - 120  # 5 lượt cách đây 2 phút: không tính vào giới hạn phút, vẫn tính theo ngày
    user = store.hash_ip("3.3.3.3")
    for _ in range(5):
        store.record_request(user, "analyze", 1, ts=old)
    r = post(ip="3.3.3.3")
    assert r.status_code == 429 and "hết 5 lượt" in r.json()["detail"]
    assert int(r.headers["Retry-After"]) > 3600


def test_rank_costs_more_units(limits, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_per_minute", 100)
    user = store.hash_ip("4.4.4.4")
    store.record_request(user, "analyze", 1)  # đã dùng 1/5
    # Phí theo số CV: 12 CV = 1 (JD) + 4 (cứ 3 CV một đơn vị) > 4 đơn vị còn lại
    many = [{"label": f"cv{i}", "cv_text": "x"} for i in range(12)]
    r = post(ip="4.4.4.4", path="/api/rank", body={"jd_text": "JD", "candidates": many})
    assert r.status_code == 429


def test_disabled_limit_still_records(fake_groq_ok):
    for _ in range(4):
        assert post().status_code == 200
    used, _ = store.used_since(store.hash_ip("testclient"), 0)
    assert used == 4


def test_llm_tokens_logged_with_user_and_feature(fake_groq_ok, limits):
    assert post(ip="5.5.5.5").status_code == 200
    with sqlite3.connect(settings.usage_db_path) as db:
        rows = db.execute("SELECT user, feature, provider, model, input_tokens, output_tokens FROM llm_calls").fetchall()
    assert len(rows) == 2  # cấu trúc hoá JD + đánh giá CV
    assert all(r[0] == store.hash_ip("5.5.5.5") and r[1] == "analyze" and r[2] == "groq" for r in rows)
    assert {r[4] for r in rows} == {1000} and {r[5] for r in rows} == {200}
    assert "5.5.5.5" not in open(settings.usage_db_path, "rb").read().decode("latin-1")  # IP không lưu nguyên văn


def test_llm_call_outside_request_is_logged_as_local(fake_groq_ok):
    import asyncio
    asyncio.run(llm.complete_json(system="s", user="u", schema=StructuredJD))
    with sqlite3.connect(settings.usage_db_path) as db:
        assert db.execute("SELECT user, feature FROM llm_calls").fetchall() == [("local", "local")]


def test_admin_usage_endpoint(fake_groq_ok, monkeypatch):
    assert client.get("/api/admin/usage").status_code == 404  # chưa đặt ADMIN_TOKEN → ẩn hoàn toàn
    monkeypatch.setattr(settings, "admin_token", "s3cret")
    assert client.get("/api/admin/usage").status_code == 401
    assert client.get("/api/admin/usage", headers={"Authorization": "Bearer wrong"}).status_code == 401
    post()
    r = client.get("/api/admin/usage?days=1", headers={"Authorization": "Bearer s3cret"})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["distinct_users"] == 1
    assert data["requests"] == [{"feature": "analyze", "requests": 1, "units": 1, "users": 1}]
    assert data["llm_calls"][0]["calls"] == 2 and data["llm_calls"][0]["input_tokens"] == 2000


def test_extract_text_is_not_limited(limits):
    for _ in range(6):
        r = client.post("/api/extract/cv/text", json={"text": CV}, headers={"X-Forwarded-For": "6.6.6.6"})
        assert r.status_code == 200


def test_purge_old_rows(monkeypatch):
    """Chính sách quyền riêng tư: requests giữ 2 ngày, llm_calls giữ USAGE_RETENTION_DAYS ngày."""
    import time

    monkeypatch.setattr(settings, "usage_retention_days", 30)
    now = time.time()
    store.record_request("u", "analyze", 1, ts=now - 3 * 86400)
    store.record_request("u", "analyze", 1, ts=now - 3600)
    store.record_llm_call("groq", "m", 10, 5)
    db = store._db()
    db.execute("INSERT INTO llm_calls(ts, user, feature, provider, model, input_tokens, output_tokens) "
               "VALUES (?, 'u', 'analyze', 'groq', 'm', 1, 1)", (now - 31 * 86400,))
    db.commit()
    store.purge_old(now)
    assert db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 1
    assert db.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0] == 1
