"""Mục 4 — chatbot (mount tại /api/chat), trả lời dạng stream (Server-Sent Events).

Sự kiện (mỗi dòng `data: {...}`):
- {"type": "sources", "sources": [...], "has_context": bool}  — gửi đầu tiên
- {"type": "delta", "text": "..."}                            — từng đoạn câu trả lời
- {"type": "done"}                                            — kết thúc
- {"type": "error", "message": "..."}                         — lỗi (tiếng Việt), stream dừng
"""

import json
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.core.auth import current_user
from app.schemas.chat import ChatRequest
from app.services.accounts import history
from app.services.accounts.auth import User
from app.services.chatbot import chat_service
from app.services.llm.client import LLMError

router = APIRouter()
log = logging.getLogger(__name__)


def _event(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("")
async def chat(req: ChatRequest, user: User | None = Depends(current_user)) -> StreamingResponse:
    cv_text = jd_text = ""
    analysis = None
    if req.analysis_id is not None:
        if user is None:
            raise HTTPException(401, "Đăng nhập để hỏi về một lần phân tích đã lưu.")
        item = await run_in_threadpool(history.get, user.id, req.analysis_id)
        if item is None:
            raise HTTPException(404, "Không tìm thấy lần phân tích này.")
        cv_text, jd_text, analysis = item["cv_text"], item["jd_text"], item["result"]
    elif req.context is not None:
        cv_text, jd_text, analysis = req.context.cv_text, req.context.jd_text, req.context.analysis

    prepared = chat_service.prepare(req, cv_text, jd_text, analysis)

    async def events() -> AsyncIterator[str]:
        yield _event({"type": "sources", "sources": prepared.sources, "has_context": prepared.has_context})
        try:
            async for text in chat_service.stream_answer(prepared):
                yield _event({"type": "delta", "text": text})
            yield _event({"type": "done"})
        except LLMError as e:
            yield _event({"type": "error", "message": e.message})
        except Exception:  # noqa: BLE001 — luôn kết thúc stream bằng thông báo dễ hiểu
            log.exception("Chat stream failed")
            yield _event({"type": "error", "message": "Chatbot gặp lỗi, vui lòng thử lại."})

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
