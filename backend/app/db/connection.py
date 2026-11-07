"""Mở kết nối CSDL: file SQLite trên máy (mặc định) hoặc Turso (SQLite trên mạng, gói miễn phí) khi đặt
TURSO_DATABASE_URL + TURSO_AUTH_TOKEN — dùng khi chạy trên nền tảng không giữ file (vd Render miễn phí xoá ổ đĩa
mỗi lần khởi động lại).

Kết nối Turso (thư viện libsql) được bọc lại để dùng giống sqlite3: truy cập cột theo tên (row["email"]),
dict(row), lastrowid/rowcount, lỗi trùng khoá → sqlite3.IntegrityError. Nhờ vậy code tài khoản/lịch sử không đổi.
"""

import logging
import sqlite3
from pathlib import Path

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


class _Cursor:
    def __init__(self, cur, row_objects: bool):
        self._cur = cur
        self._names = tuple(d[0] for d in (cur.description or ()))
        self._row_objects = row_objects

    def _wrap(self, r):
        if r is None or not self._row_objects:
            return r
        return Row(r, self._names)

    def fetchone(self):
        return self._wrap(self._cur.fetchone())

    def fetchall(self):
        return [self._wrap(r) for r in self._cur.fetchall()]

    def __iter__(self):
        return iter(self.fetchall())

    @property
    def lastrowid(self):
        return self._cur.lastrowid

    @property
    def rowcount(self):
        return self._cur.rowcount


class CompatConnection:
    """Bọc kết nối libsql cho giống sqlite3.Connection ở những chỗ app dùng."""

    def __init__(self, conn, row_objects: bool):
        self._conn = conn
        self.row_objects = row_objects

    def execute(self, sql: str, params=()):
        try:
            return _Cursor(self._conn.execute(sql, tuple(params)), self.row_objects)
        except ValueError as e:  # libsql báo lỗi SQL bằng ValueError
            raise _translate(e) from e

    def executescript(self, script: str) -> None:
        try:
            self._conn.executescript(script)
        except ValueError as e:
            raise _translate(e) from e

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        try:
            self._conn.rollback()
        except ValueError:
            pass

    def close(self) -> None:
        self._conn.close()


def _open_turso(row_objects: bool) -> CompatConnection:
    import libsql

    conn = libsql.connect(database=settings.turso_database_url.strip(), auth_token=settings.turso_auth_token)
    return CompatConnection(conn, row_objects)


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
