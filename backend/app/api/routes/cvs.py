"""CV đã lưu trong tài khoản để dùng lại (mount tại /api/cvs). Chỉ người đã đăng nhập."""

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app.core.auth import require_user
from app.services.accounts import saved_cvs
from app.services.accounts.auth import User

router = APIRouter()


class SavedCvItem(BaseModel):
    id: int
    name: str
    char_count: int
    created_at: float
    updated_at: float


class SavedCvDetail(SavedCvItem):
    cv_text: str


class SaveCvIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    cv_text: str = Field(..., min_length=1, max_length=50_000)


@router.get("", response_model=list[SavedCvItem])
def list_cvs(user: User = Depends(require_user)) -> list[SavedCvItem]:
    return [SavedCvItem(**i) for i in saved_cvs.list_for_user(user.id)]


@router.get("/{cv_id}", response_model=SavedCvDetail)
def get_cv(cv_id: int, user: User = Depends(require_user)) -> SavedCvDetail:
    item = saved_cvs.get(user.id, cv_id)
    if item is None:
        raise HTTPException(404, "Không tìm thấy CV này.")
    return SavedCvDetail(**item)


@router.post("", response_model=SavedCvDetail, status_code=201)
def save_cv(body: SaveCvIn, user: User = Depends(require_user)) -> SavedCvDetail:
    if not body.name.strip() or not body.cv_text.strip():
        raise HTTPException(422, "Tên và nội dung CV không được để trống.")
    try:
        return SavedCvDetail(**saved_cvs.save(user.id, body.name, body.cv_text))
    except saved_cvs.SavedCvLimitError as e:
        raise HTTPException(409, str(e)) from None


@router.delete("/{cv_id}", status_code=204)
def delete_cv(cv_id: int, user: User = Depends(require_user)) -> Response:
    if not saved_cvs.delete(user.id, cv_id):
        raise HTTPException(404, "Không tìm thấy CV này.")
    return Response(status_code=204)
