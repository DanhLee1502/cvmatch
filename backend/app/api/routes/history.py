"""Mục 6 — lịch sử phân tích của người dùng đã đăng nhập (mount tại /api/history)."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel

from app.core.auth import require_user
from app.schemas.analysis import AnalysisResult
from app.services.accounts import history
from app.services.accounts.auth import User

router = APIRouter()


class HistoryItem(BaseModel):
    id: int
    created_at: float
    job_title: str
    overall_score: float
    verdict: str
    jd_preview: str


class HistoryList(BaseModel):
    items: list[HistoryItem]
    total: int


class HistoryDetail(BaseModel):
    id: int
    created_at: float
    cv_text: str
    jd_text: str
    result: AnalysisResult


@router.get("", response_model=HistoryList)
def list_history(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                       user: User = Depends(require_user)) -> HistoryList:
    items, total = history.list_for_user(user.id, limit, offset)
    return HistoryList(items=[HistoryItem(**i) for i in items], total=total)


@router.get("/{analysis_id}", response_model=HistoryDetail)
def get_history(analysis_id: int, user: User = Depends(require_user)) -> HistoryDetail:
    item = history.get(user.id, analysis_id)
    if item is None:
        raise HTTPException(404, "Không tìm thấy lần phân tích này.")
    return HistoryDetail(**item)


@router.delete("/{analysis_id}", status_code=204)
def delete_history(analysis_id: int, user: User = Depends(require_user)) -> Response:
    if not history.delete(user.id, analysis_id):
        raise HTTPException(404, "Không tìm thấy lần phân tích này.")
    return Response(status_code=204)


@router.delete("", status_code=204)
def delete_all_history(user: User = Depends(require_user)) -> Response:
    history.delete_all(user.id)
    return Response(status_code=204)
