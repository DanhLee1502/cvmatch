"""Phỏng vấn thử bằng giọng nói (mount tại /api/interview).

Hạn mức riêng (ngoài "đơn vị" chung của rate_limit) vì mỗi phiên chấm tốn nhiều token và Whisper tính theo giây
âm thanh: khách / người đăng nhập có số phiên chấm và số đoạn ghi âm máy chủ chuyển chữ khác nhau mỗi 24 giờ.
"""

import asyncio
import time

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from app.core.auth import current_user
from app.core.config import settings
from app.core.rate_limit import client_ip, rate_limit, window_limit
from app.schemas.interview import QuotaResponse, SessionGradeRequest, SessionGradeResponse, TranscribeResponse, TtsRequest
from app.services.career_tools import mock_interview, tts
from app.services.usage import store

router = APIRouter()
DAY_S = 86400
# Mỗi đoạn ghi âm tới 4MB + bản sao trong SDK: giới hạn số lần chuyển chữ chạy cùng lúc (máy chủ 512MB)
_TRANSCRIBE_SLOTS = asyncio.Semaphore(2)


async def _reserve(key: str, feature: str, limit: int) -> tuple[int | None, float | None]:
    """Giữ chỗ một lượt TRƯỚC khi gọi AI (kiểm tra + ghi nguyên tử). Trước đây ghi sau khi AI trả lời → gửi nhiều
    request song song thì tất cả cùng lọt qua (vd 2 phiên/ngày thành 6+, 25 đoạn ghi âm thành 100)."""
    row, _, oldest = await run_in_threadpool(store.reserve, key, feature, 1, [(limit, time.time() - DAY_S)])
    return row, oldest


def _subject(request: Request) -> tuple[str, bool]:
    account = current_user(request)
    return (f"user:{account.id}", True) if account else (store.hash_ip(client_ip(request)), False)


def _left(key: str, limit: int) -> tuple[int, float | None]:
    used, oldest = store.used_since(key, time.time() - DAY_S)
    return max(0, limit - used), oldest


def _limits(logged_in: bool) -> tuple[int, int]:
    return ((settings.mock_sessions_per_day_user, settings.transcribe_per_day_user) if logged_in
            else (settings.mock_sessions_per_day, settings.transcribe_per_day))


def _wait_text(oldest: float | None) -> str:
    hours = max(1, round(((oldest or time.time()) + DAY_S - time.time()) / 3600))
    return f"khoảng {hours} giờ nữa"


@router.get("/quota", response_model=QuotaResponse)
def quota(request: Request) -> QuotaResponse:
    subject, logged_in = _subject(request)
    sessions, stt = _limits(logged_in)
    return QuotaResponse(
        sessions_left=_left(f"mock:{subject}", sessions)[0],
        sessions_per_day=sessions,
        transcribe_left=_left(f"stt:{subject}", stt)[0],
        server_transcribe=mock_interview.server_transcribe_available(),
        server_tts=tts.available(),
    )


@router.post("/grade", response_model=SessionGradeResponse, dependencies=[Depends(rate_limit("interview"))])
async def grade(req: SessionGradeRequest, request: Request) -> SessionGradeResponse:
    """Chấm cả phiên trong một lần gọi AI. Chỉ trừ lượt khi chấm thành công."""
    subject, logged_in = await run_in_threadpool(_subject, request)
    limit = _limits(logged_in)[0]
    key = f"mock:{subject}"
    row, oldest = await _reserve(key, "mock_interview", limit)
    if row is None:
        hint = "" if logged_in else " Đăng nhập để có thêm lượt."
        raise HTTPException(429, f"Bạn đã dùng hết {limit} phiên phỏng vấn thử được chấm hôm nay. "
                                 f"Thử lại sau {_wait_text(oldest)}.{hint}")
    try:
        result = await mock_interview.grade_session(req.answers, req.jd_text, req.cv_text)
    except BaseException:
        await run_in_threadpool(store.release, row)  # chấm lỗi → không trừ lượt
        raise
    result.remaining_sessions = (await run_in_threadpool(_left, key, limit))[0]
    return result


@router.post("/transcribe", response_model=TranscribeResponse, dependencies=[Depends(rate_limit("interview_stt"))])
async def transcribe(request: Request, file: UploadFile = File(...), language: str = Form("vi")) -> TranscribeResponse:
    """Dự phòng cho trình duyệt không tự nhận giọng nói được (Safari, Firefox). Âm thanh không được lưu."""
    subject, logged_in = await run_in_threadpool(_subject, request)
    limit = _limits(logged_in)[1]
    key = f"stt:{subject}"
    row, oldest = await _reserve(key, "transcribe", limit)
    if row is None:
        raise HTTPException(429, f"Đã hết lượt chuyển giọng nói thành chữ hôm nay ({limit} đoạn). Bạn có thể gõ câu "
                                 f"trả lời, hoặc dùng Chrome/Edge (tự nhận giọng nói, không giới hạn). Thử lại sau "
                                 f"{_wait_text(oldest)}.")
    try:
        max_bytes = int(settings.transcribe_max_mb * 1024 * 1024)
        data = await file.read(max_bytes + 1)
        if not data:
            raise HTTPException(400, "Không nhận được âm thanh.")
        if len(data) > max_bytes:
            raise HTTPException(413, "Đoạn ghi âm quá dài. Mỗi câu trả lời nên dưới 3 phút.")
        async with _TRANSCRIBE_SLOTS:
            text, duration = await mock_interview.transcribe(data, file.content_type or "", language)
    except BaseException:
        await run_in_threadpool(store.release, row)
        raise
    return TranscribeResponse(text=text, duration_s=duration)


@router.post("/tts", dependencies=[Depends(rate_limit("interview_tts", cost=0)), Depends(window_limit(
    "tts_min", "tts_per_minute", 60, "Bạn yêu cầu đọc câu hỏi quá nhanh. Vui lòng thử lại sau ít phút."))])
async def speak(req: TtsRequest, request: Request) -> Response:
    """Đọc câu hỏi thành tiếng cho trình duyệt không có giọng đúng ngôn ngữ. Câu đã có trong bộ nhớ đệm không tính lượt."""
    text = " ".join(req.text.split())[: settings.tts_max_chars]
    if not text:
        raise HTTPException(400, "Không có nội dung để đọc.")
    hit = tts.cached(text, req.language)
    if hit is None:
        subject, logged_in = await run_in_threadpool(_subject, request)
        limit = settings.tts_per_day_user if logged_in else settings.tts_per_day
        key = f"tts:{subject}"
        row, oldest = await _reserve(key, "tts", limit)
        if row is None:
            raise HTTPException(429, f"Đã hết lượt đọc câu hỏi bằng máy chủ hôm nay ({limit} câu). Câu hỏi vẫn hiện "
                                     f"bằng chữ; Microsoft Edge có sẵn giọng đọc không giới hạn. Thử lại sau "
                                     f"{_wait_text(oldest)}.")
        try:
            data, mime, from_cache = await tts.synthesize(text, req.language)
        except BaseException:
            await run_in_threadpool(store.release, row)
            raise
        if from_cache:  # vừa có người khác tạo xong câu này → không tính lượt
            await run_in_threadpool(store.release, row)
    else:
        data, mime = hit
    return Response(content=data, media_type=mime)
