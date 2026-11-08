"""Mở kết nối CSDL: file SQLite trên máy (mặc định) hoặc Turso (SQLite trên mạng, gói miễn phí) khi đặt
TURSO_DATABASE_URL + TURSO_AUTH_TOKEN — dùng khi chạy trên nền tảng không giữ file (vd Render miễn phí xoá ổ đĩa
mỗi lần khởi động lại).

Kết nối Turso (HTTP, có giới hạn thời gian chờ) được bọc lại để dùng giống sqlite3: truy cập cột theo tên (row["email"]),
dict(row), lastrowid/rowcount, lỗi trùng khoá → sqlite3.IntegrityError. Nhờ vậy code tài khoản/lịch sử không đổi.
"""

import base64
import logging
import sqlite3
from pathlib import Path

import httpx

from app.core.config import settings

log = logging.getLogger(__name__)


def use_turso() -> bool:
    return bool(settings.turso_database_url.strip())


class Row(tuple):
    """Giống sqlite3.Row: truy cập theo vị trí hoặc tên cột, dict(row) cho ra {cột: giá trị}."""

    _names: tuple[str, ...] = ()

    def __new__(cls, values, names):
        row = super().__new__(cls, values)
        row._names = names
        return row

    def keys(self) -> list[str]:
        return list(self._names)

    def __getitem__(self, key):
        if isinstance(key, str):
            try:
                return tuple.__getitem__(self, self._names.index(key))
            except ValueError:
                raise IndexError(f"No item with that key: {key}") from None
        return tuple.__getitem__(self, key)


def _translate(e: Exception) -> Exception:
    msg = str(e)
    if "UNIQUE constraint failed" in msg or "FOREIGN KEY constraint failed" in msg or "constraint failed" in msg:
        return sqlite3.IntegrityError(msg)
    return sqlite3.OperationalError(msg)


class _Result:
    """Kết quả một câu lệnh — giao diện giống cursor của sqlite3 (fetchone/fetchall/lastrowid/rowcount)."""

    def __init__(self, cols: tuple[str, ...], rows: list[tuple], lastrowid, rowcount: int, row_objects: bool):
        self._rows = [Row(r, cols) if row_objects else r for r in rows]
        self.lastrowid = lastrowid
        self.rowcount = rowcount

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)

    def __iter__(self):
        return iter(self.fetchall())


def _encode(v) -> dict:
    if v is None:
        return {"type": "null"}
    if isinstance(v, bool):
        return {"type": "integer", "value": str(int(v))}
    if isinstance(v, int):
        return {"type": "integer", "value": str(v)}
    if isinstance(v, float):
        return {"type": "float", "value": v}
    if isinstance(v, (bytes, bytearray)):
        return {"type": "blob", "base64": base64.b64encode(bytes(v)).decode().rstrip("=")}
    return {"type": "text", "value": str(v)}


def _decode(v: dict):
    t = v.get("type")
    if t == "null":
        return None
    if t == "integer":
        return int(v["value"])
    if t == "float":
        return float(v["value"])
    if t == "blob":
        b64 = v.get("base64", "")
        return base64.b64decode(b64 + "=" * (-len(b64) % 4))
    return v.get("value")


class TursoHTTPConnection:
    """Turso qua HTTP (giao thức Hrana, POST /v2/pipeline): mỗi câu lệnh là một request độc lập, tự commit.

    Không giữ kết nối lâu dài (kết nối cũ bị đóng sau khi máy chủ "ngủ" không làm treo app) và luôn có giới hạn
    thời gian chờ — lỗi mạng thành sqlite3.OperationalError thay vì treo cả backend.
    """

    TIMEOUT = httpx.Timeout(10.0, connect=5.0)
    RETRIES = 1

    def __init__(self, url: str, token: str, row_objects: bool, transport: httpx.BaseTransport | None = None):
        base = url.strip().rstrip("/")
        for prefix in ("libsql://", "turso://", "wss://", "ws://"):
            if base.startswith(prefix):
                base = "https://" + base[len(prefix):]
        self._url = base + "/v2/pipeline"
        self._headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.row_objects = row_objects
        self._client = httpx.Client(timeout=self.TIMEOUT, transport=transport)

    def _pipeline(self, stmts: list[tuple[str, tuple]]) -> list[dict]:
        body = {"requests": [{"type": "execute", "stmt": {"sql": sql, "args": [_encode(a) for a in args]}}
                             for sql, args in stmts] + [{"type": "close"}]}
        last_error: Exception | None = None
        for attempt in range(self.RETRIES + 1):
            try:
                r = self._client.post(self._url, json=body, headers=self._headers)
            except httpx.HTTPError as e:  # mạng/timeout: thử lại một lần
                last_error = e
                log.warning("Turso request failed (attempt %d): %s", attempt + 1, e)
                continue
            if r.status_code >= 500:
                last_error = RuntimeError(f"HTTP {r.status_code}")
                continue
            if r.status_code != 200:
                raise sqlite3.OperationalError(f"Turso HTTP {r.status_code}: {r.text[:200]}")
            results = r.json().get("results", [])
            out = []
            for res in results[:len(stmts)]:
                if res.get("type") == "error":
                    err = res.get("error") or {}
                    raise _translate(Exception(f"{err.get('code', '')} {err.get('message', '')}".strip()))
                out.append(res["response"]["result"])
            return out
        raise sqlite3.OperationalError(f"Không kết nối được CSDL Turso: {last_error}")

    def execute(self, sql: str, params=()) -> _Result:
        res = self._pipeline([(sql, tuple(params))])[0]
        cols = tuple(c.get("name") or "" for c in res.get("cols", []))
        rows = [tuple(_decode(v) for v in row) for row in res.get("rows", [])]
        lastrowid = res.get("last_insert_rowid")
        return _Result(cols, rows, int(lastrowid) if lastrowid is not None else None,
                       int(res.get("affected_row_count") or 0), self.row_objects)

    def executescript(self, script: str) -> None:
        stmts = [s.strip() for s in _strip_comments(script).split(";") if s.strip()]
        if stmts:
            self._pipeline([(s, ()) for s in stmts])

    def commit(self) -> None:  # mỗi câu lệnh đã tự commit
        pass

    def rollback(self) -> None:
        pass

    def close(self) -> None:
        self._client.close()


def _strip_comments(script: str) -> str:
    return "\n".join(line.split("--", 1)[0] for line in script.splitlines())


def _open_turso(row_objects: bool) -> TursoHTTPConnection:
    return TursoHTTPConnection(settings.turso_database_url, settings.turso_auth_token, row_objects)


def open_db(path: str, schema: str, *, row_objects: bool):
    """Kết nối + tạo bảng nếu chưa có. row_objects=True: hàng truy cập được theo tên cột (như sqlite3.Row)."""
    if use_turso():
        conn = _open_turso(row_objects)
        conn.executescript(schema)
        conn.commit()
        return conn
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False, timeout=5)
    if row_objects:
        conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(schema)
    return conn


def connection_key(path: str) -> str:
    """Đổi khoá này → mở kết nối mới (test đổi đường dẫn file; Turso dùng URL)."""
    return f"turso:{settings.turso_database_url}" if use_turso() else path
