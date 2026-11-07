from fastapi import APIRouter

from app.db.database import db

router = APIRouter()


@router.get("/health")
@router.get("/api/health")
def health() -> dict:
    """Dùng cho healthcheck của Docker/nền tảng: kiểm tra cả CSDL đọc/ghi được."""
    with db() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}
