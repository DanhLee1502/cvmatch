"""Kết nối CSDL dùng chung cho tài khoản/lịch sử: file SQLite, hoặc Turso khi có TURSO_DATABASE_URL
(mở lại nếu đường dẫn đổi — vd test dùng thư mục tạm)."""

import threading
from collections.abc import Iterator
from contextlib import contextmanager

from app.core.config import settings
from app.db.connection import connection_key, open_db
from app.db.models import SCHEMA

_lock = threading.RLock()
_conn = None
_conn_key: str | None = None


def _connect():
    global _conn, _conn_key
    key = connection_key(settings.app_db_path)
    if _conn is None or _conn_key != key:
        if _conn is not None:
            _conn.close()
        _conn = open_db(settings.app_db_path, SCHEMA, row_objects=True)
        _conn_key = key
    return _conn


@contextmanager
def db() -> Iterator:
    """Giao dịch: tự commit khi thành công, rollback khi lỗi. Khoá để an toàn khi gọi từ nhiều luồng."""
    with _lock:
        conn = _connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
