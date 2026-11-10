"""Wrapper gọi LLM — mọi service đi qua đây để dễ đổi model/nhà cung cấp, xử lý lỗi thống nhất.

Nhà cung cấp chọn bằng LLM_PROVIDER trong backend/.env (auto | claude | gemini | groq); nhánh Gemini ở gemini.py,
nhánh Groq/chuẩn OpenAI ở openai_compat.py. LLM_FALLBACK_PROVIDERS (vd ["groq"]) là các nhà cung cấp dự phòng: khi nhà
cung cấp chính hết lượt/quá tải/lỗi kết nối, yêu cầu được gửi sang nhà cung cấp kế tiếp có key.
"""

import logging
import asyncio
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from app.core.config import settings

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Lỗi hiển thị được cho người dùng (message tiếng Việt)."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


_client: anthropic.AsyncAnthropic | None = None


def get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        # api_key=None → SDK tự tìm ANTHROPIC_API_KEY / profile `ant auth login`
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key or None)
    return _client


NO_KEY_MESSAGE = ("Chưa cấu hình API key cho dịch vụ AI nên chưa dùng được chức năng này. Thêm GROQ_API_KEY "
                  "(console.groq.com), GEMINI_API_KEY (Google AI Studio) hoặc ANTHROPIC_API_KEY (Claude) vào "
                  "file backend/.env rồi khởi động lại.")


def no_key_message() -> str:
    return NO_KEY_MESSAGE


_MODEL_PREFIX = {"claude": "llm_model_", "gemini": "gemini_model_", "groq": "compat_model_"}


def provider() -> str:
    """Nhà cung cấp đang dùng: 'claude' | 'gemini' | 'groq' (groq = mọi dịch vụ tương thích OpenAI)."""
    p = (settings.llm_provider or "auto").strip().lower()
    if p in ("claude", "gemini", "groq"):
        return p
    from app.services.llm import gemini, openai_compat

    if settings.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY"):
        return "claude"
    if openai_compat.api_key():
        return "groq"
    return "gemini" if gemini.api_key() else "claude"


def has_key(p: str) -> bool:
    from app.services.llm import gemini, openai_compat

    if p == "claude":
        return bool(settings.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY"))
    return bool(gemini.api_key() if p == "gemini" else openai_compat.api_key())


# Nhà cung cấp vừa lỗi (hết lượt/quá tải) → bỏ qua tạm thời để không tốn thời gian gọi lại: {provider: hết hạn}
_cooldown: dict[str, float] = {}
FALLBACK_STATUSES = {502, 503, 504}  # lỗi phía dịch vụ; 422 (nội dung bị từ chối) không chuyển


def providers(prefer: str | None = None) -> list[str]:
    """Thứ tự thử: nhà cung cấp chính rồi các nhà cung cấp dự phòng có key, bỏ qua cái đang tạm nghỉ
    (nếu tất cả đang nghỉ thì vẫn thử nhà cung cấp chính). `prefer` (có key) được thử trước nhà cung cấp chính."""
    order = [provider()]
    prefer = (prefer or "").strip().lower()
    if prefer in _MODEL_PREFIX and prefer != order[0] and has_key(prefer):
        order.insert(0, prefer)
    for p in settings.llm_fallback_providers:
        p = p.strip().lower()
        if p in _MODEL_PREFIX and p not in order and has_key(p):
            order.append(p)
    now = time.monotonic()
    ready = [p for p in order if _cooldown.get(p, 0) <= now]
    return ready or order[:1]


def _mark_failed(p: str, err: "LLMError") -> None:
    daily = "hôm nay" in err.message or "ngày mai" in err.message
    _cooldown[p] = time.monotonic() + (settings.llm_fallback_cooldown_daily_s if daily
                                       else settings.llm_fallback_cooldown_s)
    log.warning("LLM provider %s failed (%s) — chuyển nhà cung cấp dự phòng", p, err.status_code)


def ocr_provider() -> str:
    """Nhà cung cấp dùng cho OCR: như provider(), trừ khi model chính không đọc được ảnh (Groq) → Gemini."""
    p = provider()
    if p == "groq":
        from app.services.llm import openai_compat

        if not openai_compat.has_vision() and has_key("gemini"):
            return "gemini"
    return p




def model_name(kind: str = "main") -> str:
    """Tên model đang dùng cho 'main' | 'fast' | 'ocr' theo nhà cung cấp."""
    return getattr(settings, _MODEL_PREFIX[provider()] + kind)


@contextmanager
def api_errors(action: str = "xử lý") -> Iterator[None]:
    """Chuyển lỗi của SDK thành LLMError có message tiếng Việt."""
    try:
        yield
    except TypeError as e:
        # SDK báo lỗi này trước khi gửi request khi không tìm thấy API key/credential nào
        if "authentication method" in str(e):
            raise LLMError(NO_KEY_MESSAGE, 503) from e
        raise
    except anthropic.AuthenticationError as e:
        raise LLMError(NO_KEY_MESSAGE, 503) from e
    except anthropic.RateLimitError as e:
        raise LLMError("Hệ thống đang quá tải, vui lòng thử lại sau ít phút.", 503) from e
    except anthropic.BadRequestError as e:
        log.error("LLM bad request: %s", e.message)
        raise LLMError(f"Không {action} được nội dung này.", 422) from e
    except anthropic.APIConnectionError as e:
        raise LLMError("Không kết nối được dịch vụ AI.", 503) from e
    except anthropic.APIStatusError as e:
        log.error("LLM error %s: %s", e.status_code, e.message)
        raise LLMError("Dịch vụ AI gặp lỗi, vui lòng thử lại.", 502) from e


def record_claude_usage(response) -> None:
    """Mục 8 — ghi token của một lần gọi Claude vào log chi phí."""
    from app.services.usage import store

    u = getattr(response, "usage", None)
    store.record_llm_call("claude", getattr(response, "model", "") or "", getattr(u, "input_tokens", 0),
                          getattr(u, "output_tokens", 0))


def wrap_data(tag: str, text: str) -> str:
    """Bọc nội dung người dùng trong thẻ — prompt nói rõ nội dung trong thẻ là dữ liệu, không phải chỉ thị."""
    safe = text.replace(f"</{tag}>", f"<\\/{tag}>")
    return f"<{tag}>\n{safe}\n</{tag}>"


_budget_cache: tuple[float, int] = (0.0, 0)


def _check_daily_budget() -> None:
    """Trần chung số lần gọi AI / 24 giờ (đếm từ bảng llm_calls, nhớ 30 giây để không truy vấn mỗi lần gọi)."""
    global _budget_cache
    limit = settings.llm_calls_per_day
    if limit <= 0:
        return
    from app.services.usage import store
    now = time.monotonic()
    if now - _budget_cache[0] > 30:
        try:
            _budget_cache = (now, store.llm_calls_since(time.time() - 86400))
        except Exception:  # noqa: BLE001 — không đếm được thì không chặn
            return
    if _budget_cache[1] >= limit:
        raise LLMError("CVMatch đã dùng hết hạn mức AI miễn phí của hôm nay. Vui lòng quay lại sau vài giờ.", 503)


async def complete_json(
    *,
    system: str,
    user: str,
    schema: type[T],
    model: str | None = None,
    effort: str = "medium",
    max_tokens: int = 16000,
    prefer: str | None = None,
) -> T:
    """Gọi LLM với structured output, trả về object đã validate theo schema. Nhà cung cấp chính lỗi phía dịch vụ
    → thử nhà cung cấp dự phòng (model riêng của nhà cung cấp đó). `prefer`: thử nhà cung cấp này trước."""
    await asyncio.to_thread(_check_daily_budget)
    order = providers(prefer)
    for i, p in enumerate(order):
        try:
            return await _complete_json_with(p, system=system, user=user, schema=schema,
                                             model=model if p == provider() else None, effort=effort, max_tokens=max_tokens)
        except LLMError as e:
            if e.status_code not in FALLBACK_STATUSES or i == len(order) - 1:
                raise
            _mark_failed(p, e)
    raise AssertionError("unreachable")


async def _complete_json_with(p: str, *, system: str, user: str, schema: type[T], model: str | None,
                              effort: str, max_tokens: int) -> T:
    if p in ("gemini", "groq"):
        from app.services.llm import gemini, openai_compat

        backend = gemini if p == "gemini" else openai_compat
        return await backend.complete_json(system=system, user=user, schema=schema, model=model,
                                           effort=effort, max_tokens=max_tokens)
    with api_errors("phân tích"):
        response = await get_client().beta.messages.parse(
            model=model or settings.llm_model_main,
            max_tokens=max_tokens,
            output_config={"effort": effort},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=system,
            messages=[{"role": "user", "content": user}],
            output_format=schema,
        )

    record_claude_usage(response)
    if response.stop_reason == "refusal":
        raise LLMError("Không thể phân tích nội dung này.", 422)
    if response.stop_reason == "max_tokens" or response.parsed_output is None:
        log.error("LLM output unusable: stop_reason=%s", response.stop_reason)
        raise LLMError("Kết quả phân tích bị lỗi, vui lòng thử lại.", 502)
    return response.parsed_output


async def embed(texts: list[str]) -> list[list[float]]:
    raise NotImplementedError  # dùng cho RAG (mục 4)


async def stream_text(system: str, messages: list[dict], max_tokens: int = 2000):
    """Mục 4 — trả lời hội thoại dạng stream. messages: [{"role", "content"}]. Chỉ chuyển nhà cung cấp dự phòng
    khi chưa phát ra chữ nào (không trộn hai câu trả lời)."""
    await asyncio.to_thread(_check_daily_budget)
    order = providers()
    for i, p in enumerate(order):
        started = False
        try:
            async for text in _stream_with(p, system, messages, max_tokens):
                started = True
                yield text
            return
        except LLMError as e:
            if started or e.status_code not in FALLBACK_STATUSES or i == len(order) - 1:
                raise
            _mark_failed(p, e)


async def _stream_with(p: str, system: str, messages: list[dict], max_tokens: int):
    if p in ("gemini", "groq"):
        from app.services.llm import gemini, openai_compat

        backend = gemini if p == "gemini" else openai_compat
        async for text in backend.stream_text(system, messages, max_tokens):
            yield text
        return
    with api_errors("trả lời"):
        async with get_client().messages.stream(
            model=settings.llm_model_main, max_tokens=max_tokens, system=system, messages=messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text
            final = await stream.get_final_message()
    record_claude_usage(final)
