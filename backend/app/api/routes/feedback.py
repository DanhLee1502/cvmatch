"""Mục 8 — nhận phản hồi "kết quả có hữu ích không?" (mount tại /api/feedback). Khách cũng gửi được."""

import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.core.auth import current_user
from app.core.config import settings
from app.core.rate_limit import client_ip
from app.services.accounts import feedback
from app.services.accounts.auth import User
from app.services.usage import store

router = APIRouter()


class FeedbackIn(BaseModel):
    rating: Literal["helpful", "not_helpful"]
    comment: str = Field("", max_length=1000)
    page: str = Field("", max_length=100)
    analysis_id: int | None = None


@router.post("", status_code=201)
def send_feedback(body: FeedbackIn, request: Request, user: User | None = Depends(current_user)) -> dict:
    # Chống spam nhẹ: tối đa N phản hồi / giờ / người gửi (không dùng hạn mức AI)
    key = f"feedback:user:{user.id}" if user else "feedback:" + store.hash_ip(client_ip(request))
    used, _ = store.used_since(key, time.time() - 3600)
    if used >= settings.feedback_per_hour:
        raise HTTPException(429, "Bạn đã gửi nhiều phản hồi, vui lòng thử lại sau.")
    store.record_request(key, "feedback", 1)
    fid = feedback.add(body.rating, body.comment, body.page, user.id if user else None, body.analysis_id)
    return {"id": fid}
