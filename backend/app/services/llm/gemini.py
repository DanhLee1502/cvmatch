"""Gọi Gemini (Google AI Studio, SDK `google-genai`) — cùng giao diện với nhánh Claude trong client.py.

- JSON có cấu trúc: generate_content + response_mime_type="application/json" + response_json_schema
  (schema Pydantic), rồi tự validate bằng Pydantic (Gemini không ép các ràng buộc như min/max length).
- Gói miễn phí: Google có thể dùng nội dung gửi lên để cải thiện sản phẩm — chỉ dùng với CV mẫu / CV của chính mình.
"""

import asyncio
import logging
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import settings

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_client = None

# Lý do dừng nghĩa là nội dung bị bộ lọc của Gemini chặn
_BLOCKED = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION", "IMAGE_SAFETY",
            "IMAGE_PROHIBITED_CONTENT", "LANGUAGE"}


def _errors():
    from app.services.llm.client import LLMError, no_key_message
    return LLMError, no_key_message


def api_key() -> str:
    return settings.gemini_api_key or os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GOOGLE_API_KEY", "")


def get_client():
    global _client
    LLMError, no_key_message = _errors()
    if not api_key():
        raise LLMError(no_key_message(), 503)
    if _client is None:
        from google import genai
        from google.genai import types
        _client = genai.Client(api_key=api_key(),
                               http_options=types.HttpOptions(timeout=settings.gemini_timeout_s * 1000))
    return _client


@contextmanager
def api_errors(action: str = "xử lý") -> Iterator[None]:
    from google.genai import errors

    LLMError, no_key_message = _errors()
    try:
        yield
    except errors.ClientError as e:
        code = getattr(e, "code", 400)
        if code in (401, 403):
            raise LLMError("GEMINI_API_KEY không hợp lệ hoặc chưa được bật Gemini API. Kiểm tra lại key trong "
                           "backend/.env (tạo key ở aistudio.google.com).", 503) from e
        if code == 429:
            if _is_daily_quota(e):
                raise LLMError("Đã dùng hết lượt gọi Gemini miễn phí của hôm nay (mỗi model 20 lượt/ngày). Lượt mới "
                               "có lại vào khoảng 15:00 (giờ Việt Nam), hoặc bật thanh toán cho project trong "
                               "Google AI Studio để có hạn mức cao hơn.", 503) from e
            raise LLMError("Đã chạm giới hạn lượt gọi của Gemini (gói miễn phí giới hạn theo phút/ngày). "
                           "Vui lòng thử lại sau ít phút.", 503) from e
        if code == 404:
            log.error("Gemini model not found: %s", e)
            raise LLMError("Không tìm thấy model Gemini đã cấu hình. Kiểm tra GEMINI_MODEL_MAIN trong backend/.env.",
                           503) from e
        log.error("Gemini bad request %s: %s", code, e)
        raise LLMError(f"Không {action} được nội dung này.", 422) from e
    except errors.ServerError as e:
        log.error("Gemini server error: %s", e)
        if getattr(e, "code", None) in (503, 504):
            raise LLMError("Gemini đang quá tải (kể cả các model dự phòng). Vui lòng thử lại sau ít phút.", 503) from e
        raise LLMError("Dịch vụ AI gặp lỗi, vui lòng thử lại.", 502) from e
    except errors.APIError as e:
        log.error("Gemini API error: %s", e)
        raise LLMError("Dịch vụ AI gặp lỗi, vui lòng thử lại.", 502) from e
    except httpx.TimeoutException as e:
        raise LLMError("Gemini phản hồi quá lâu (kể cả các model dự phòng). Vui lòng thử lại sau.", 504) from e
    except httpx.ConnectError as e:
        raise LLMError("Không kết nối được dịch vụ AI.", 503) from e


_TRANSIENT = {429, 500, 503, 504}
_BACKOFF = (2.0, 6.0, 12.0)
COOLDOWN_S = 120
_cooldown: dict[str, float] = {}  # model → thời điểm (monotonic) được thử lại


DAILY_QUOTA_COOLDOWN_S = 3600


def _is_daily_quota(e: Exception) -> bool:
    """429 do hết hạn mức theo NGÀY (vd GenerateRequestsPerDayPerProjectPerModel-FreeTier)."""
    return getattr(e, "code", None) == 429 and "PerDay" in str(getattr(e, "details", "") or e)


def _is_transient(e: Exception) -> bool:
    from google.genai import errors

    if isinstance(e, httpx.TimeoutException):
        return True
    return isinstance(e, errors.APIError) and getattr(e, "code", None) in _TRANSIENT


async def _generate(client, model: str, **kwargs):
    """generate_content có thử lại khi lỗi tạm thời (quá tải/hết lượt), rồi chuyển sang model dự phòng.

    Lỗi khác (400, 403…) ném ra ngay. Hết mọi lựa chọn → ném lỗi tạm thời cuối cùng.
    """
    models = [model] + [m for m in settings.gemini_fallback_models if m != model]
    # Model vừa quá tải → tạm bỏ qua trong COOLDOWN_S giây (nếu mọi model đều đang nghỉ thì vẫn thử hết)
    now = time.monotonic()
    ready = [m for m in models if _cooldown.get(m, 0) <= now]
    if ready and ready != models:
        log.info("Gemini skipping cooling-down models: %s", [m for m in models if m not in ready])
        models = ready
    last: Exception | None = None
    for i, m in enumerate(models):
        overloaded = False
        for attempt in range(settings.gemini_retries + 1):
            try:
                resp = await client.aio.models.generate_content(model=m, **kwargs)
                _record_usage(m, resp)
                return resp
            except Exception as e:  # noqa: BLE001 — chỉ nuốt lỗi tạm thời
                if m != model and getattr(e, "code", None) == 404:
                    log.warning("Gemini fallback model %s not found (retired?), skipping", m)
                    last = last or e
                    break  # model dự phòng đã bị ngừng → thử model kế tiếp
                if not _is_transient(e):
                    raise
                last, overloaded = e, True
                if _is_daily_quota(e):
                    # Hết lượt trong ngày (gói miễn phí) → thử lại vô ích; nghỉ lâu và chuyển model ngay
                    log.warning("Gemini %s daily quota exhausted", m)
                    _cooldown[m] = time.monotonic() + DAILY_QUOTA_COOLDOWN_S
                    overloaded = False
                    break
                log.warning("Gemini %s transient error %s (attempt %d)", m, getattr(e, "code", "?"), attempt + 1)
                if attempt < settings.gemini_retries:
                    await asyncio.sleep(_BACKOFF[min(attempt, len(_BACKOFF) - 1)])
        if overloaded:
            _cooldown[m] = time.monotonic() + COOLDOWN_S
        if i + 1 < len(models):
            log.warning("Gemini falling back from %s to %s", m, models[i + 1])
    raise last  # type: ignore[misc]  # luôn khác None: vòng lặp chỉ thoát khi mọi model đều lỗi


def _record_usage(model: str, resp) -> None:
    """Mục 8 — ghi token (kể cả token suy nghĩ) của một lần gọi Gemini vào log chi phí."""
    from app.services.usage import store

    u = getattr(resp, "usage_metadata", None)
    out = (getattr(u, "candidates_token_count", 0) or 0) + (getattr(u, "thoughts_token_count", 0) or 0)
    store.record_llm_call("gemini", model, getattr(u, "prompt_token_count", 0), out)


def _check_blocked(response, action: str) -> str | None:
    """Trả về finish_reason (chuỗi) và ném LLMError nếu nội dung bị chặn."""
    LLMError, _ = _errors()
    feedback = getattr(response, "prompt_feedback", None)
    if feedback is not None and getattr(feedback, "block_reason", None):
        log.warning("Gemini blocked prompt: %s", feedback.block_reason)
        raise LLMError(f"Gemini từ chối {action} nội dung này (bộ lọc an toàn).", 422)
    cands = getattr(response, "candidates", None) or []
    reason = getattr(cands[0], "finish_reason", None) if cands else None
    reason = getattr(reason, "name", reason)
    if reason in _BLOCKED:
        log.warning("Gemini stopped with finish_reason=%s", reason)
        hint = " (Gemini cho rằng có thông tin cá nhân nhạy cảm)" if reason == "SPII" else ""
        raise LLMError(f"Gemini từ chối {action} nội dung này{hint}.", 422)
    return reason


async def complete_json(*, system: str, user: str, schema: type[T], model: str | None = None,
                        effort: str = "medium", max_tokens: int = 16000) -> T:
    from google.genai import errors, types

    LLMError, _ = _errors()
    client = get_client()
    base = dict(system_instruction=system, response_mime_type="application/json", max_output_tokens=max_tokens)
    with api_errors("phân tích"):
        try:
            response = await _generate(
                client, model or settings.gemini_model_main, contents=user,
                config=types.GenerateContentConfig(**base, response_json_schema=schema.model_json_schema()),
            )
        except errors.ClientError as e:
            if getattr(e, "code", None) != 400:
                raise
            # Một số phiên bản API không nhận JSON Schema đầy đủ ($defs, title…) → để SDK tự chuyển schema Pydantic
            log.warning("Gemini rejected response_json_schema, retrying with response_schema: %s", e)
            response = await _generate(
                client, model or settings.gemini_model_main, contents=user,
                config=types.GenerateContentConfig(**base, response_schema=schema),
            )

    reason = _check_blocked(response, "phân tích")
    text = response.text or ""
    try:
        return schema.model_validate_json(text)
    except ValidationError as e:
        # Không ghi chi tiết lỗi (chứa giá trị đầu vào = câu trích từ CV) — chỉ số lỗi và loại lỗi
        log.error("Gemini output invalid (finish_reason=%s): %d errors, types=%s", reason, e.error_count(),
                  sorted({err["type"] for err in e.errors()}))
        raise LLMError("Kết quả phân tích bị lỗi, vui lòng thử lại.", 502) from e


async def ocr(content: bytes, media_type: str, system: str) -> tuple[str, bool]:
    """Trả về (text, bị cắt do quá dài)."""
    from google.genai import types

    client = get_client()
    with api_errors("đọc"):
        response = await _generate(
            client, settings.gemini_model_ocr,
            contents=[types.Part.from_bytes(data=content, mime_type=media_type), "Transcribe this CV."],
            config=types.GenerateContentConfig(system_instruction=system, max_output_tokens=16000),
        )
    reason = _check_blocked(response, "đọc")
    return (response.text or "").strip(), reason == "MAX_TOKENS"


async def stream_text(system: str, messages: list[dict], max_tokens: int = 2000):
    """Mục 4 — trả lời dạng stream. Lỗi tạm thời trước chữ đầu tiên → chuyển sang model dự phòng."""
    from google.genai import types

    client = get_client()
    contents = [types.Content(role="model" if m["role"] == "assistant" else "user", parts=[types.Part(text=m["content"])])
                for m in messages]
    config = types.GenerateContentConfig(system_instruction=system, max_output_tokens=max_tokens)
    models = [settings.gemini_model_main] + [m for m in settings.gemini_fallback_models if m != settings.gemini_model_main]
    now = time.monotonic()
    models = [m for m in models if _cooldown.get(m, 0) <= now] or models
    with api_errors("trả lời"):
        last: Exception | None = None
        for m in models:
            try:
                stream = await client.aio.models.generate_content_stream(model=m, contents=contents, config=config)
            except Exception as e:  # noqa: BLE001
                if not _is_transient(e):
                    raise
                last = e
                _cooldown[m] = time.monotonic() + (DAILY_QUOTA_COOLDOWN_S if _is_daily_quota(e) else COOLDOWN_S)
                continue
            final = None
            async for chunk in stream:
                final = chunk
                _check_blocked(chunk, "trả lời")
                if chunk.text:
                    yield chunk.text
            if final is not None:
                _record_usage(m, final)
            return
        raise last  # type: ignore[misc]
