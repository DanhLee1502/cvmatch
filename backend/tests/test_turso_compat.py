"""CSDL Turso qua HTTP (giao thức Hrana /v2/pipeline): giả lập máy chủ Turso bằng sqlite3 trong bộ nhớ, chạy luồng
tài khoản/lịch sử/giới hạn lượt thật; lỗi mạng phải thành lỗi nhanh, không treo."""

import base64
import json
import sqlite3

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db import connection
from app.main import app
from app.services.usage import store


def _val(v):
    if v is None:
        return {"type": "null"}
    if isinstance(v, int):
        return {"type": "integer", "value": str(v)}
    if isinstance(v, float):
        return {"type": "float", "value": v}
    if isinstance(v, bytes):
        return {"type": "blob", "base64": base64.b64encode(v).decode()}
    return {"type": "text", "value": v}


def _arg(a):
    return connection._decode(a)


class FakeTurso:
    """Máy chủ Hrana tối giản: mỗi pipeline chạy trên cùng một CSDL sqlite3, tự commit."""

    def __init__(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.requests: list[dict] = []
        self.fail_network = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.fail_network:
            raise httpx.ConnectTimeout("timeout", request=request)
        assert request.url.path == "/v2/pipeline" and request.headers["authorization"] == "Bearer tok"
        body = json.loads(request.content)
        self.requests.append(body)
        results = []
        for req in body["requests"]:
            if req["type"] == "close":
                results.append({"type": "ok", "response": {"type": "close"}})
                continue
            stmt = req["stmt"]
            try:
                cur = self.db.execute(stmt["sql"], [_arg(a) for a in stmt.get("args", [])])
                rows = cur.fetchall()
                self.db.commit()
            except sqlite3.Error as e:
                results.append({"type": "error", "error": {"message": f"SQLite error: {e}", "code": "SQLITE_CONSTRAINT"}})
                continue
            results.append({"type": "ok", "response": {"type": "execute", "result": {
                "cols": [{"name": d[0], "decltype": None} for d in (cur.description or [])],
                "rows": [[_val(v) for v in r] for r in rows],
                "affected_row_count": cur.rowcount if cur.rowcount > 0 else 0,
                "last_insert_rowid": str(cur.lastrowid) if cur.lastrowid else None}}})
        return httpx.Response(200, json={"baton": None, "base_url": None, "results": results})


@pytest.fixture
def turso(monkeypatch):
    fake = FakeTurso()
    monkeypatch.setattr(settings, "turso_database_url", "libsql://cvmatch-test.turso.io")
    monkeypatch.setattr(settings, "turso_auth_token", "tok")
    monkeypatch.setattr(connection, "_open_turso", lambda row_objects: connection.TursoHTTPConnection(
        settings.turso_database_url, "tok", row_objects, transport=httpx.MockTransport(fake.handler)))
    monkeypatch.setattr(store, "use_turso", lambda: False)  # ghi log AI đồng bộ cho dễ kiểm tra
    return fake


def test_row_behaves_like_sqlite_row():
    r = connection.Row((1, "a@x.vn"), ("id", "email"))
    assert r["email"] == "a@x.vn" and r[0] == 1 and dict(r) == {"id": 1, "email": "a@x.vn"}
    assert dict([connection.Row(("helpful", 2), ("rating", "n"))]) == {"helpful": 2}


def test_value_encoding_roundtrip(turso):
    conn = connection.open_db("", "CREATE TABLE IF NOT EXISTS t(a, b, c, d); -- ghi chú; có dấu chấm phẩy",
                              row_objects=True)
    conn.execute("INSERT INTO t VALUES (?, ?, ?, ?)", (7, 1.5, "chữ", None))
    assert tuple(conn.execute("SELECT * FROM t").fetchone()) == (7, 1.5, "chữ", None)
    assert turso.requests[-2]["requests"][0]["stmt"]["args"][0] == {"type": "integer", "value": "7"}


def test_unique_violation_maps_to_integrity_error(turso):
    conn = connection.open_db("", "CREATE TABLE IF NOT EXISTS u(e TEXT UNIQUE);", row_objects=True)
    assert conn.execute("INSERT INTO u VALUES (?)", ("a",)).lastrowid == 1
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO u VALUES (?)", ("a",))


def test_network_failure_raises_fast_not_hang(turso):
    conn = connection.open_db("", "CREATE TABLE IF NOT EXISTS t(a);", row_objects=True)
    turso.fail_network = True
    with pytest.raises(sqlite3.OperationalError, match="Turso"):
        conn.execute("SELECT 1")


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
    assert c.post("/api/auth/me/delete", json={"password": "mat-khau-du-dai-1"}).status_code in (200, 204)
    assert c.post("/api/auth/login", json=body).status_code == 401


def test_usage_store_on_turso(turso):
    store.record_request("u1", "analyze", 2)
    used, oldest = store.used_since("u1", 0)
    assert used == 2 and oldest is not None
    store.record_llm_call("groq", "m", 10, 5)
    assert store.summary(1)["distinct_users"] == 1
