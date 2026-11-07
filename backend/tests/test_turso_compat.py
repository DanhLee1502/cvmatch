"""Nhánh CSDL Turso (libsql): giả lập bằng file libsql cục bộ, chạy luồng tài khoản/lịch sử/giới hạn lượt thật."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

libsql = pytest.importorskip("libsql")

from app.core.config import settings  # noqa: E402
from app.db import connection  # noqa: E402
from app.main import app  # noqa: E402
from app.services.usage import store  # noqa: E402


@pytest.fixture
def turso(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "turso_database_url", "libsql://test.turso.io")
    monkeypatch.setattr(connection, "_open_turso",
                        lambda row_objects: connection.CompatConnection(libsql.connect(str(tmp_path / "t.db")),
                                                                        row_objects))


def test_row_behaves_like_sqlite_row():
    r = connection.Row((1, "a@x.vn"), ("id", "email"))
    assert r["email"] == "a@x.vn" and r[0] == 1 and dict(r) == {"id": 1, "email": "a@x.vn"}
    assert dict([connection.Row(("helpful", 2), ("rating", "n"))]) == {"helpful": 2}


def test_unique_violation_maps_to_integrity_error(turso):
    conn = connection.open_db("", "CREATE TABLE IF NOT EXISTS t(e TEXT UNIQUE);", row_objects=True)
    conn.execute("INSERT INTO t VALUES (?)", ("a",))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO t VALUES (?)", ("a",))


def test_account_flow_on_turso(turso):
    c = TestClient(app)
    body = {"email": "a@example.com", "password": "mat-khau-du-dai-1"}
    assert c.post("/api/auth/register", json=body).status_code == 201
    assert c.post("/api/auth/register", json=body).status_code == 409   # trùng email
    assert c.get("/api/auth/me").json()["email"] == "a@example.com"
    assert c.post("/api/auth/logout").status_code in (200, 204)
    assert c.post("/api/auth/login", json=body).status_code == 200
    assert c.get("/api/history").json()["total"] == 0
    assert c.post("/api/feedback", json={"rating": "helpful"}).status_code in (200, 201)
    assert c.delete("/api/auth/me").status_code in (200, 204)
    assert c.post("/api/auth/login", json=body).status_code == 401


def test_usage_store_on_turso(turso):
    store.record_request("u1", "analyze", 2)
    used, oldest = store.used_since("u1", 0)
    assert used == 2 and oldest is not None
    store.record_llm_call("groq", "m", 10, 5)
    s = store.summary(1)
    assert s["distinct_users"] == 1 and s["days"] == 1
