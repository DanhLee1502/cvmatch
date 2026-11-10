"""Nhà cung cấp "tương thích OpenAI" (LLM_PROVIDER=groq) — mặc định Groq; cũng dùng được với Ollama, OpenRouter…

- JSON: response_format json_schema (không strict, vì schema Pydantic có trường mặc định) + schema trong system
  prompt; máy chủ không nhận json_schema (400) → chuyển sang json_object. Kết quả luôn tự validate bằng Pydantic;
  sai cấu trúc → gửi lỗi lại cho model sửa đúng 1 lần.
- Model gpt-oss (suy luận): truyền reasoning_effort theo `effort` của lời gọi.
- OCR: chỉ khi COMPAT_MODEL_OCR có giá trị (model đọc được ảnh); PDF được chuyển từng trang thành PNG.
- Lỗi tạm thời (429/5xx/timeout) → thử lại rồi chuyển sang model dự phòng; model vừa lỗi được tạm bỏ qua.
"""

import asyncio
import base64
import json
import logging
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import settings

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_client = None
_sleep = asyncio.sleep  # tách riêng để test thay được mà không ảnh hưởng asyncio toàn cục
_BACKOFF = (2.0, 6.0)
COOLDOWN_S = 120
_cooldown: dict[str, float] = {}
_json_schema_unsupported = False  # máy chủ đã từ chối json_schema → dùng json_object cho các lần sau
OCR_MAX_PAGES = 10
OCR_DPI = 150


def _errors():
    from app.services.llm.client import LLMError, no_key_message
    return LLMError, no_key_message


def api_key() -> str:
    return settings.groq_api_key or os.environ.get("GROQ_API_KEY", "")


def has_vision() -> bool:
    return bool(settings.compat_model_ocr)


def get_client():
    global _client
    LLMError, no_key_message = _errors()
    if not api_key():
        raise LLMError(no_key_message(), 503)
    if _client is None:
        import openai
        _client = openai.AsyncOpenAI(api_key=api_key(), base_url=settings.compat_base_url,
                                     timeout=settings.compat_timeout_s, max_retries=0)
    return _client


def _body_text(e) -> str:
    body = getattr(e, "body", None)
    return json.dumps(body, ensure_ascii=False) if isinstance(body, (dict, list)) else str(body or e)


def _is_daily_limit(e) -> bool:
    """Groq: hết hạn mức theo ngày (requests/tokens per day) — thử lại trong vài giây là vô ích."""
    text = _body_text(e).lower()
    return getattr(e, "status_code", None) == 429 and ("per day" in text or "(rpd)" in text or "(tpd)" in text)


def _is_transient(e) -> bool:
    import openai
    if isinstance(e, (openai.APITimeoutError, openai.APIConnectionError)):
        return True
    return isinstance(e, openai.APIStatusError) and e.status_code in (429, 500, 502, 503, 504)


@contextmanager
def api_errors(action: str = "xử lý") -> Iterator[None]:
    import openai

    LLMError, _ = _errors()
    try:
        yield
    except openai.AuthenticationError as e:
        raise LLMError("GROQ_API_KEY không hợp lệ. Kiểm tra lại key trong backend/.env (tạo key ở console.groq.com).",
                       503) from e
    except openai.APIStatusError as e:
        if e.status_code == 429:
            if _is_daily_limit(e):
                raise LLMError("Đã dùng hết hạn mức Groq miễn phí của hôm nay. Vui lòng thử lại vào ngày mai.",
                               503) from e
            raise LLMError("Đã chạm giới hạn lượt gọi mỗi phút của Groq. Vui lòng thử lại sau ít phút.", 503) from e
        if e.status_code == 404:
            log.error("Model not found: %s", _body_text(e))
            raise LLMError("Không tìm thấy model đã cấu hình. Kiểm tra COMPAT_MODEL_MAIN trong backend/.env.",
                           503) from e
        if e.status_code in (400, 413, 422):
            log.error("Bad request %s: %s", e.status_code, _body_text(e))
            raise LLMError(f"Không {action} được nội dung này.", 422) from e
        log.error("AI error %s: %s", e.status_code, _body_text(e))
        if e.status_code in (503, 504):
            raise LLMError("Dịch vụ AI đang quá tải (kể cả model dự phòng). Vui lòng thử lại sau ít phút.", 503) from e
        raise LLMError("Dịch vụ AI gặp lỗi, vui lòng thử lại.", 502) from e
    except openai.APITimeoutError as e:
        raise LLMError("Dịch vụ AI phản hồi quá lâu. Vui lòng thử lại sau.", 504) from e
    except openai.APIConnectionError as e:
        raise LLMError("Không kết nối được dịch vụ AI.", 503) from e


async def _create(client, model: str, **kwargs):
    """chat.completions.create có thử lại khi lỗi tạm thời rồi chuyển sang model dự phòng."""
    import openai

    models = [model] + [m for m in settings.compat_fallback_models if m != model]
    now = time.monotonic()
    ready = [m for m in models if _cooldown.get(m, 0) <= now]
    if ready and ready != models:
        models = ready
    last: Exception | None = None
    for i, m in enumerate(models):
        overloaded = False
        attempt = waits = 0
        while True:
            try:
                async with _semaphore():
                    resp = await client.chat.completions.create(model=m, **_model_kwargs(m, kwargs))
                _record_usage(m, resp)
                return resp
            except Exception as e:  # noqa: BLE001 — chỉ nuốt lỗi tạm thời / model dự phòng không tồn tại
                if m != model and isinstance(e, openai.NotFoundError):
                    log.warning("Fallback model %s not found, skipping", m)
                    last = last or e
                    break
                if not _is_transient(e):
                    raise
                last = e
                if _is_daily_limit(e):
                    log.warning("%s daily limit reached", m)
                    _cooldown[m] = time.monotonic() + 3600
                    break
                wait = _retry_after(e)
                if wait is not None and waits < settings.compat_rate_limit_waits:
                    # Giới hạn token/phút: chờ đúng thời gian máy chủ yêu cầu rồi thử lại CÙNG model
                    waits += 1
                    log.warning("%s rate limited, waiting %.0fs (%d/%d)", m, wait, waits,
                                settings.compat_rate_limit_waits)
                    await _sleep(wait)
                    continue
                overloaded = True
                attempt += 1
                log.warning("%s transient error (%s), attempt %d", m, getattr(e, "status_code", type(e).__name__),
                            attempt)
                if attempt > settings.compat_retries:
                    break
                await _sleep(_BACKOFF[min(attempt - 1, len(_BACKOFF) - 1)])
        if overloaded:
            _cooldown[m] = time.monotonic() + COOLDOWN_S
        if i + 1 < len(models):
            log.warning("Falling back from %s to %s", m, models[i + 1])
    raise last  # type: ignore[misc]


def _record_usage(model: str, resp) -> None:
    """Mục 8 — ghi token của một lần gọi vào log chi phí."""
    from app.services.usage import store

    u = getattr(resp, "usage", None)
    if u is None:  # stream: số token đến ở chunk cuối — stream_text tự ghi
        return
    store.record_llm_call("groq", model, getattr(u, "prompt_tokens", 0), getattr(u, "completion_tokens", 0))


MAX_WAIT_S = 60.0
_sem: asyncio.Semaphore | None = None
_sem_loop = None


def _semaphore() -> asyncio.Semaphore:
    """Giới hạn số yêu cầu đồng thời (theo event loop đang chạy)."""
    global _sem, _sem_loop
    loop = asyncio.get_running_loop()
    if _sem is None or _sem_loop is not loop:
        _sem, _sem_loop = asyncio.Semaphore(max(1, settings.compat_max_concurrency)), loop
    return _sem


def _retry_after(e) -> float | None:
    """Số giây cần chờ khi bị giới hạn theo phút (429 có header retry-after); None nếu không phải trường hợp này."""
    if getattr(e, "status_code", None) != 429:
        return None
    headers = getattr(getattr(e, "response", None), "headers", None) or {}
    try:
        value = float(headers.get("retry-after", "") or 0)
    except ValueError:
        value = 0
    return min(MAX_WAIT_S, value if value > 0 else 15.0)


def _model_kwargs(model: str, kwargs: dict) -> dict:
    """reasoning_effort chỉ hợp lệ với model suy luận gpt-oss; bỏ đi với model khác."""
    out = dict(kwargs)
    effort = out.pop("_effort", None)
    if effort and "gpt-oss" in model:
        out["reasoning_effort"] = effort
    return out


def _content(resp) -> tuple[str, str | None]:
    choice = resp.choices[0] if resp.choices else None
    if choice is None:
        return "", None
    return (choice.message.content or ""), choice.finish_reason


def _schema_prompt(system: str, schema: type[BaseModel]) -> str:
    return (f"{system}\n\nReturn ONLY one JSON object (no markdown, no code fences) that conforms to this JSON "
            f"Schema:\n{json.dumps(schema.model_json_schema(), ensure_ascii=False)}")


def _use_json_schema() -> bool:
    return settings.compat_json_mode != "json_object" and not _json_schema_unsupported


def _response_format(schema: type[BaseModel], json_schema: bool) -> dict:
    if not json_schema:
        return {"type": "json_object"}
    return {"type": "json_schema",
            "json_schema": {"name": schema.__name__, "schema": schema.model_json_schema(), "strict": False}}


def _system_message(system: str, schema: type[BaseModel], json_schema: bool) -> str:
    # Ở chế độ json_schema, schema đã nằm trong response_format → không chép lại vào prompt (tiết kiệm token/phút)
    return f"{system}\n\nReturn ONLY one JSON object." if json_schema else _schema_prompt(system, schema)


def _is_json_generation_failure(e) -> bool:
    """Groq tự kiểm tra JSON phía máy chủ: model sinh JSON hỏng → 400 'Failed to generate JSON'."""
    text = _body_text(e).lower()
    return "failed to generate json" in text or "json_validate_failed" in text


async def complete_json(*, system: str, user: str, schema: type[T], model: str | None = None,
                        effort: str = "medium", max_tokens: int = 16000) -> T:
    import openai

    global _json_schema_unsupported
    LLMError, _ = _errors()
    client = get_client()
    model = model or settings.compat_model_main
    max_tokens = min(max_tokens, settings.compat_max_tokens)
    json_schema = _use_json_schema()
    repair: list[dict] = []  # lượt sửa lỗi gửi kèm ở lần thử thứ 2
    for attempt in range(2):
        messages = [{"role": "system", "content": _system_message(system, schema, json_schema)},
                    {"role": "user", "content": user}, *repair]
        text, finish = "", None
        with api_errors("phân tích"):
            try:
                resp = await _create(client, model, messages=messages, max_tokens=max_tokens, _effort=effort,
                                     response_format=_response_format(schema, json_schema))
                text, finish = _content(resp)
            except openai.BadRequestError as e:
                body = _body_text(e).lower()
                if _is_json_generation_failure(e):
                    log.warning("Model failed to produce valid JSON (attempt %d)", attempt + 1)
                    if attempt == 1:
                        raise LLMError("Kết quả phân tích bị lỗi, vui lòng thử lại.", 502) from e
                    json_schema = False  # lần thử sau: JSON thường, schema nằm trong prompt
                    continue
                if json_schema and ("response_format" in body or "json_schema" in body):
                    log.warning("Server rejected json_schema, switching to json_object: %s", _body_text(e)[:300])
                    _json_schema_unsupported = True
                    json_schema = False
                    resp = await _create(client, model, max_tokens=max_tokens, _effort=effort,
                                         response_format=_response_format(schema, False),
                                         messages=[{"role": "system", "content": _system_message(system, schema, False)},
                                                   {"role": "user", "content": user}])
                    text, finish = _content(resp)
                else:
                    raise
        if finish == "content_filter":
            raise LLMError("AI từ chối phân tích nội dung này (bộ lọc an toàn).", 422)
        try:
            return schema.model_validate_json(text)
        except ValidationError as e:
            log.warning("Output invalid (attempt %d, finish=%s): %d errors, types=%s", attempt + 1, finish,
                        e.error_count(), sorted({err["type"] for err in e.errors()}))
            if attempt == 1 or finish == "length":
                raise LLMError("Kết quả phân tích bị lỗi, vui lòng thử lại.", 502) from e
            # Cho model sửa đúng 1 lần, kèm lỗi validate (không lặp lại dữ liệu người dùng)
            repair = [{"role": "assistant", "content": text[:20000]},
                      {"role": "user", "content": "Your JSON does not match the schema. Errors:\n"
                       f"{e.errors(include_input=False)}\nReturn the corrected JSON object only."}]
    raise LLMError("Kết quả phân tích bị lỗi, vui lòng thử lại.", 502)  # không tới được


def pdf_to_png_pages(content: bytes) -> list[bytes]:
    import pymupdf as fitz

    with fitz.open(stream=content, filetype="pdf") as doc:
        return [page.get_pixmap(dpi=OCR_DPI).tobytes("png") for page in list(doc)[:OCR_MAX_PAGES]]


async def ocr(content: bytes, media_type: str, system: str) -> tuple[str, bool]:
    """Trả về (text, bị cắt do quá dài). Chỉ gọi khi has_vision()."""
    LLMError, _ = _errors()
    client = get_client()
    if media_type == "application/pdf":
        images = [(png, "image/png") for png in pdf_to_png_pages(content)]
    else:
        images = [(content, media_type)]
    parts = [{"type": "image_url",
              "image_url": {"url": f"data:{mt};base64,{base64.standard_b64encode(data).decode()}"}}
             for data, mt in images]
    parts.append({"type": "text", "text": "Transcribe this CV."})
    with api_errors("đọc"):
        resp = await _create(client, settings.compat_model_ocr, max_tokens=16000,
                             messages=[{"role": "system", "content": system}, {"role": "user", "content": parts}])
    text, finish = _content(resp)
    if finish == "content_filter":
        raise LLMError("AI từ chối đọc nội dung này (bộ lọc an toàn).", 422)
    return text.strip(), finish == "length"


async def stream_text(system: str, messages: list[dict], max_tokens: int = 2000):
    """Mục 4 — trả lời dạng stream (từng đoạn chữ). Lỗi trước chữ đầu tiên → thử lại/chuyển model như thường."""
    client = get_client()
    with api_errors("trả lời"):
        stream = await _create(client, settings.compat_model_main, stream=True, max_tokens=min(max_tokens, settings.compat_max_tokens),
                               _effort="low", messages=[{"role": "system", "content": system}, *messages])
        usage, model = None, settings.compat_model_main
        async for chunk in stream:
            model = getattr(chunk, "model", None) or model  # model thật đã trả lời (có thể là model dự phòng)
            # Groq gửi số token ở chunk cuối (usage hoặc x_groq.usage)
            x_groq = getattr(chunk, "x_groq", None)
            x_usage = x_groq.get("usage") if isinstance(x_groq, dict) else getattr(x_groq, "usage", None)
            usage = getattr(chunk, "usage", None) or x_usage or usage
            if chunk.choices:
                text = chunk.choices[0].delta.content
                if text:
                    yield text
    from app.services.usage import store

    get = (lambda o, k: o.get(k, 0)) if isinstance(usage, dict) else (lambda o, k: getattr(o, k, 0))
    store.record_llm_call("groq", model, get(usage, "prompt_tokens") if usage else 0,
                          get(usage, "completion_tokens") if usage else 0)
