"""Đọc câu hỏi phỏng vấn ở máy chủ: edge-tts trước, Gemini TTS dự phòng, bộ nhớ đệm, hạn mức. Không gọi mạng thật."""

import asyncio
import io
import wave
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services.career_tools import tts
from app.services.llm.client import LLMError

Q = "Hãy kể về một dự án bạn tự hào nhất."


@pytest.fixture
def calls(monkeypatch):
    log: list[str] = []

    async def edge(text, language):
        log.append(f"edge:{language}")
        return b"MP3" + text.encode(), "audio/mpeg"

    async def gem(text, language):
        log.append("gemini")
        return b"WAV", "audio/wav"

    monkeypatch.setattr(tts, "_edge", edge)
    monkeypatch.setattr(tts, "_gemini", gem)
    monkeypatch.setattr(tts, "_edge_enabled", lambda: "edge" in settings.tts_providers)
    monkeypatch.setattr(tts, "_gemini_enabled", lambda: "gemini" in settings.tts_providers)
    monkeypatch.setattr(settings, "tts_providers", ["edge", "gemini"])
    return log


def test_edge_first_then_cache(calls):
    data, mime, hit = asyncio.run(tts.synthesize(Q, "vi"))
    assert mime == "audio/mpeg" and not hit and calls == ["edge:vi"]
    _, _, hit = asyncio.run(tts.synthesize(Q, "vi"))
    assert hit and calls == ["edge:vi"]          # lần 2 lấy từ bộ nhớ đệm
    asyncio.run(tts.synthesize(Q, "en"))
    assert calls[-1] == "edge:en"                      # khác ngôn ngữ là bản khác


def test_falls_back_to_gemini_when_edge_fails(calls, monkeypatch):
    async def broken(*_):
        raise RuntimeError("blocked by Microsoft")
    monkeypatch.setattr(tts, "_edge", broken)
    data, mime, _ = asyncio.run(tts.synthesize(Q, "vi"))
    assert mime == "audio/wav" and calls == ["gemini"]


def test_all_fail_raises_503(calls, monkeypatch):
    async def broken(*_):
        raise RuntimeError("down")
    monkeypatch.setattr(tts, "_edge", broken)
    monkeypatch.setattr(tts, "_gemini", broken)
    with pytest.raises(LLMError) as e:
        asyncio.run(tts.synthesize(Q, "vi"))
    assert e.value.status_code == 503


def test_cache_evicts_by_size(monkeypatch):
    monkeypatch.setattr(tts, "CACHE_MAX_BYTES", 10)
    tts._cache_put("a", (b"123456", "x"))
    tts._cache_put("b", (b"123456", "x"))
    assert "a" not in tts._cache and "b" in tts._cache and tts._cache_bytes == 6


def test_pcm_wrapped_as_wav():
    wav = tts._pcm_to_wav(b"\x00\x00" * 2400, 24000)
    with wave.open(io.BytesIO(wav)) as w:
        assert w.getframerate() == 24000 and w.getnframes() == 2400 and w.getsampwidth() == 2


def test_gemini_parses_pcm_and_respects_global_cap(monkeypatch):
    from app.services.llm import gemini

    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(settings, "tts_gemini_per_day", 1)
    monkeypatch.setattr(settings, "tts_gemini_models", ["tts-model"])
    seen = {}

    class Models:
        async def generate_content(self, model, contents, config):
            seen["model"], seen["contents"] = model, contents
            part = SimpleNamespace(inline_data=SimpleNamespace(data=b"\x00\x00" * 100, mime_type="audio/L16;codec=pcm;rate=24000"))
            return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[part]))], usage_metadata=None)

    monkeypatch.setattr(tts, "_gemini_client", lambda: SimpleNamespace(aio=SimpleNamespace(models=Models())))
    monkeypatch.setattr(gemini, "_record_usage", lambda *_: None)
    data, mime = asyncio.run(tts._gemini(Q, "vi"))
    assert mime == "audio/wav" and data[:4] == b"RIFF" and seen["model"] == "tts-model" and seen["contents"] == Q
    with pytest.raises(LLMError):                     # trần 1 lượt/ngày cho cả máy chủ
        asyncio.run(tts._gemini(Q + "?", "vi"))


def test_route_returns_audio_and_counts_quota(calls, monkeypatch):
    monkeypatch.setattr(settings, "tts_per_day", 2)
    c = TestClient(app)
    assert c.get("/api/interview/quota").json()["server_tts"] is True
    r = c.post("/api/interview/tts", json={"text": Q, "language": "vi"})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/mpeg" and r.content.startswith(b"MP3")
    assert c.post("/api/interview/tts", json={"text": Q, "language": "vi"}).status_code == 200   # đệm: không tính
    assert c.post("/api/interview/tts", json={"text": "Câu hai?", "language": "vi"}).status_code == 200
    r = c.post("/api/interview/tts", json={"text": "Câu ba?", "language": "vi"})
    assert r.status_code == 429 and "Edge" in r.json()["detail"]
    assert calls.count("edge:vi") == 2


def test_route_validates_input(calls):
    c = TestClient(app)
    assert c.post("/api/interview/tts", json={"text": "x" * 601}).status_code == 422
    assert c.post("/api/interview/tts", json={"text": "hi", "language": "fr"}).status_code == 422
    assert c.post("/api/interview/tts", json={"text": "   "}).status_code == 400


def test_quota_reports_no_tts_when_disabled():
    assert TestClient(app).get("/api/interview/quota").json()["server_tts"] is False


def test_edge_retries_when_microsoft_returns_no_audio(monkeypatch):
    """Render: Microsoft có lúc trả kết nối rỗng ("No audio was received") → thử lại rồi mới bỏ cuộc."""
    import sys
    attempts = []

    class Communicate:
        def __init__(self, text, voice):
            self.voice = voice

        async def stream(self):
            attempts.append(self.voice)
            if len(attempts) < 3:
                raise RuntimeError("No audio was received. Please verify that your parameters are correct.")
            yield {"type": "audio", "data": b"MP3"}

    monkeypatch.setitem(sys.modules, "edge_tts", SimpleNamespace(Communicate=Communicate))
    monkeypatch.setattr(tts, "EDGE_RETRY_DELAYS_S", (0, 0))
    assert asyncio.run(tts._edge(Q, "vi")) == (b"MP3", "audio/mpeg")
    assert attempts == ["vi-VN-HoaiMyNeural"] * 3

    attempts.clear()

    class AlwaysEmpty(Communicate):
        async def stream(self):
            attempts.append(self.voice)
            return
            yield  # noqa: unreachable — biến hàm thành async generator

    monkeypatch.setitem(sys.modules, "edge_tts", SimpleNamespace(Communicate=AlwaysEmpty))
    with pytest.raises(RuntimeError, match="no audio"):
        asyncio.run(tts._edge(Q, "vi"))
    assert len(attempts) == 3


def test_gemini_tts_client_uses_v1beta(monkeypatch):
    """google-genai 3.x gọi API v1 mặc định → speechConfig bị từ chối; client TTS phải chỉ định v1beta."""
    from app.services.llm import gemini

    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(tts, "_tts_client", None)
    monkeypatch.setattr(gemini, "_client", None)
    client = tts._gemini_client()
    assert client._api_client._http_options.api_version == "v1beta"
    assert gemini.get_client() is not client          # client chung của các chức năng khác không bị đổi
