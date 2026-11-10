"""Theo dõi đơn ứng tuyển (mount tại /api/applications). Chỉ người đã đăng nhập, chỉ thấy đơn của chính mình."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, field_validator

from app.core.auth import require_user
from app.services.accounts import applications
from app.services.accounts.auth import User

router = APIRouter()

Status = Literal["saved", "applied", "interview", "offer", "rejected"]


def _clean_url(v: str | None) -> str | None:
    """Chỉ nhận link http(s) — link này được hiện thành thẻ <a> ở trình duyệt (không cho javascript:…)."""
    v = (v or "").strip()
    if not v:
        return None
    if not v.lower().startswith(("http://", "https://")):
        raise ValueError("Link tin tuyển dụng phải bắt đầu bằng http:// hoặc https://")
    return v


class ApplicationIn(BaseModel):
    company: str = Field("", max_length=150)
    position: str = Field(..., min_length=1, max_length=150)
    job_url: str | None = Field(None, max_length=1000)
    status: Status = "applied"
    applied_on: date | None = None
    notes: str = Field("", max_length=2000)
    analysis_id: int | None = None
    score: float | None = Field(None, ge=0, le=100)

    _url = field_validator("job_url")(lambda cls, v: _clean_url(v))


class ApplicationPatch(BaseModel):
    company: str | None = Field(None, max_length=150)
    position: str | None = Field(None, min_length=1, max_length=150)
    job_url: str | None = Field(None, max_length=1000)
    status: Status | None = None
    applied_on: date | None = None
    notes: str | None = Field(None, max_length=2000)

    _url = field_validator("job_url")(lambda cls, v: _clean_url(v))


class ApplicationOut(BaseModel):
    id: int
    company: str
    position: str
    job_url: str | None
    status: Status
    applied_on: str | None
    notes: str
    analysis_id: int | None
    score: float | None
    created_at: float
    updated_at: float


def _store(data: dict) -> dict:
    if data.get("applied_on") is not None:
        data["applied_on"] = data["applied_on"].isoformat()
    for k in ("company", "position", "notes"):
        if isinstance(data.get(k), str):
            data[k] = data[k].strip()
    return data


@router.get("", response_model=list[ApplicationOut])
def list_applications(user: User = Depends(require_user)) -> list[ApplicationOut]:
    return [ApplicationOut(**a) for a in applications.list_for_user(user.id)]


@router.post("", response_model=ApplicationOut, status_code=201)
def create_application(body: ApplicationIn, user: User = Depends(require_user)) -> ApplicationOut:
    if not body.position.strip():
        raise HTTPException(422, "Hãy nhập vị trí ứng tuyển.")
    try:
        return ApplicationOut(**applications.create(user.id, _store(body.model_dump())))
    except applications.ApplicationLimitError as e:
        raise HTTPException(409, str(e)) from None


@router.patch("/{app_id}", response_model=ApplicationOut)
def update_application(app_id: int, body: ApplicationPatch, user: User = Depends(require_user)) -> ApplicationOut:
    changes = _store(body.model_dump(exclude_unset=True))
    if "position" in changes and not changes["position"]:
        raise HTTPException(422, "Hãy nhập vị trí ứng tuyển.")
    item = applications.update(user.id, app_id, changes)
    if item is None:
        raise HTTPException(404, "Không tìm thấy đơn ứng tuyển này.")
    return ApplicationOut(**item)


@router.delete("/{app_id}", status_code=204)
def delete_application(app_id: int, user: User = Depends(require_user)) -> Response:
    if not applications.delete(user.id, app_id):
        raise HTTPException(404, "Không tìm thấy đơn ứng tuyển này.")
    return Response(status_code=204)
