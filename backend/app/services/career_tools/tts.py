"""Đọc câu hỏi phỏng vấn thành tiếng ở máy chủ — dự phòng cho trình duyệt không có giọng đọc đúng ngôn ngữ
(vd Chrome trên Windows không có giọng tiếng Việt).

Thứ tự thử (settings.tts_providers):
1. "edge"   — giọng Neural của Microsoft Edge qua thư viện `edge-tts`. Miễn phí, không cần key, giọng tự nhiên,
              nhưng là API KHÔNG chính thức: Microsoft có thể đổi/chặn bất cứ lúc nào → luôn có dự phòng.
2. "gemini" — Gemini TTS (API chính thức, cần GEMINI_API_KEY). Gói miễn phí giới hạn lượt/ngày rất thấp và dùng
              chung hạn mức với các chức năng AI khác → chỉ gọi khi edge lỗi, và có trần lượt/ngày riêng cho cả máy chủ.

Âm thanh được nhớ trong bộ nhớ (LRU theo tổng dung lượng): cùng câu hỏi đọc lại / người khác hỏi trùng không tốn lượt.
Luôn tạo ở tốc độ thường; chế độ "Chậm" do trình duyệt chỉnh khi phát (playbackRate) nên một bản dùng được cho cả hai.
"""

import asyncio
import hashlib
import io
import logging
import re
import time
import wave
from collections import OrderedDict

from app.core.config import settings
from app.services.llm.client import LLMError

log = logging.getLogger(__name__)

EDGE_VOICES = {"vi": "vi-VN-HoaiMyNeural", "en": "en-US-AvaNeural"}
GEMINI_VOICE = "Kore"
EDGE_TIMEOUT_S = 15
EDGE_RETRY_DELAYS_S = (0.4, 1.2)  # Microsoft có lúc trả kết nối rỗng ("No audio was received") → thử lại 2 lần
CACHE_MAX_BYTES = 16 * 1024 * 1024
DAY_S = 86400
GEMINI_GLOBAL_KEY = "tts-gemini:global"

_tts_client = None  # client Gemini riêng cho TTS (API v1beta), xem _gemini_client()
_cache: OrderedDict[str, tuple[bytes, str]] = OrderedDict()
_cache_bytes = 0


def _key(text: str, language: str) -> str:
    return hashlib.sha256(f"{language}|{text}".encode()).hexdigest()


def _cache_get(key: str) -> tuple[bytes, str] | None:
    hit = _cache.get(key)
    if hit:
        _cache.move_to_end(key)
    return hit


def _cache_put(key: str, value: tuple[bytes, str]) -> None:
    global _cache_bytes
    if key in _cache:
        return
    _cache[key] = value
    _cache_bytes += len(value[0])
    while _cache_bytes > CACHE_MAX_BYTES and _cache:
        _, (old, _) = _cache.popitem(last=False)
        _cache_bytes -= len(old)


def cached(text: str, language: str) -> tuple[bytes, str] | None:
    return _cache_get(_key(text, language))


def _edge_enabled() -> bool:
    if "edge" not in settings.tts_providers:
        return False
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        return False
    return True


def _gemini_enabled() -> bool:
    from app.services.llm import gemini
    return "gemini" in settings.tts_providers and bool(gemini.api_key()) and settings.tts_gemini_per_day > 0


def available() -> bool:
    return _edge_enabled() or _gemini_enabled()


async def _edge(text: str, language: str) -> tuple[bytes, str]:
    import edge_tts

    audio = bytearray()

    async def run() -> None:
        stream = edge_tts.Communicate(text, EDGE_VOICES[language]).stream()
        async for chunk in stream:
            if chunk.get("type") == "audio":
                audio.extend(chunk["data"])

    for attempt, delay in enumerate((*EDGE_RETRY_DELAYS_S, None)):
        audio.clear()
        try:
            await asyncio.wait_for(run(), EDGE_TIMEOUT_S)
            if audio:
                return bytes(audio), "audio/mpeg"
            err: Exception = RuntimeError("edge-tts returned no audio")
        except asyncio.TimeoutError as e:
            raise RuntimeError("edge-tts timed out") from e  # chậm thì không thử lại (người dùng đang chờ)
        except Exception as e:  # noqa: BLE001 — NoAudioReceived, lỗi WebSocket… → thử lại
            err = e
        if delay is None:
            raise err
        log.info("edge-tts attempt %d failed (%s), retrying", attempt + 1, err)
        await asyncio.sleep(delay)
    raise RuntimeError("unreachable")


def _pcm_to_wav(pcm: bytes, rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)  # PCM 16-bit
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def _gemini_client():
    """google-genai 3.x mặc định gọi API v1, nơi chưa có `speechConfig` (lỗi 400 "Unknown name speechConfig") —
    TTS phải đi qua v1beta. Dùng client riêng để không đổi phiên bản API của các chức năng Gemini khác."""
    global _tts_client
    from app.services.llm import gemini

    if _tts_client is None:
        gemini.get_client()  # kiểm tra có key (ném LLMError như các chức năng khác)
        from google import genai
        from google.genai import types
        _tts_client = genai.Client(api_key=gemini.api_key(), http_options=types.HttpOptions(
            timeout=settings.gemini_timeout_s * 1000, api_version="v1beta"))
    return _tts_client


def _gemini_reserve() -> int | None:
    from app.services.usage import store
    row, _, _ = store.reserve(GEMINI_GLOBAL_KEY, "tts_gemini", 1, [(settings.tts_gemini_per_day, time.time() - DAY_S)])
    return row


async def _gemini(text: str, language: str) -> tuple[bytes, str]:
    from app.services.usage import store

    reserved = await asyncio.to_thread(_gemini_reserve)  # giữ chỗ trong trần chung (nguyên tử)
    if reserved is None:
        raise LLMError("Đã hết lượt đọc câu hỏi bằng Gemini của hôm nay.", 503)
    try:
        return await _gemini_call(text)
    except BaseException:
        await asyncio.to_thread(store.release, reserved)
        raise


async def _gemini_call(text: str) -> tuple[bytes, str]:
    from google.genai import types

    from app.services.llm import gemini

    # Chỉ gửi đúng câu hỏi: đã thử thêm câu dẫn kiểu "Đọc chậm rãi: …" thì model đọc to luôn cả câu dẫn.
    # Ngôn ngữ do model tự nhận từ chữ.
    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=GEMINI_VOICE))),
    )
    client = _gemini_client()
    last: Exception | None = None
    for model in settings.tts_gemini_models:
        try:
            with gemini.api_errors("đọc câu hỏi"):
                resp = await client.aio.models.generate_content(model=model, contents=text, config=config)
        except LLMError as e:
            last = e
            # Ghi cả lỗi gốc của Gemini (thông báo LLMError là câu tiếng Việt chung chung cho người dùng)
            log.warning("Gemini TTS %s failed: %s | cause: %r", model, e.message, e.__cause__)
            continue
        gemini._record_usage(model, resp)  # noqa: SLF001 — ghi log chi phí như các lần gọi Gemini khác
        part = next((p for c in (resp.candidates or []) for p in ((c.content.parts if c.content else None) or [])
                     if getattr(p, "inline_data", None) and p.inline_data.data), None)
        if part is None:
            last = RuntimeError("Gemini TTS returned no audio")
            continue
        data, mime = part.inline_data.data, (part.inline_data.mime_type or "").lower()
        if "wav" in mime or "mpeg" in mime or "mp3" in mime or "ogg" in mime:
            return data, mime.split(";")[0]
        # Mặc định: PCM 16-bit mono, "audio/L16;codec=pcm;rate=24000" → bọc thành WAV để trình duyệt phát được
        m = re.search(r"rate=(\d+)", mime)
        return _pcm_to_wav(data, int(m.group(1)) if m else 24000), "audio/wav"
    raise last or RuntimeError("Gemini TTS unavailable")


async def synthesize(text: str, language: str) -> tuple[bytes, str, bool]:
    """Trả về (âm thanh, kiểu MIME, lấy từ bộ nhớ đệm?). Mọi cách đều lỗi → LLMError 503."""
    language = "en" if language == "en" else "vi"
    key = _key(text, language)
    hit = _cache_get(key)
    if hit:
        return hit[0], hit[1], True
    providers = [("edge", _edge, _edge_enabled()), ("gemini", _gemini, _gemini_enabled())]
    order = {name: i for i, name in enumerate(settings.tts_providers)}
    for name, fn, enabled in sorted(providers, key=lambda p: order.get(p[0], 99)):
        if not enabled:
            continue
        try:
            data, mime = await fn(text, language)
        except Exception as e:  # noqa: BLE001 — thử cách tiếp theo
            log.warning("TTS provider %s failed: %s", name, e)
            continue
        _cache_put(key, (data, mime))
        return data, mime, False
    raise LLMError("Máy chủ tạm thời không tạo được giọng đọc. Câu hỏi vẫn hiện bằng chữ — bạn có thể bấm "
                   "\"Đọc lại\" sau ít phút hoặc dùng Microsoft Edge.", 503)
