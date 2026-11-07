"""Chuyển nhà cung cấp dự phòng: Gemini hết lượt/quá tải → Groq. Không gọi AI thật."""

import asyncio

import pytest
from pydantic import BaseModel

from app.core.config import settings
from app.services.llm import client, gemini, openai_compat
from app.services.llm.client import LLMError


class Out(BaseModel):
    ok: bool


@pytest.fixture
def two_providers(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "g")
    monkeypatch.setattr(settings, "groq_api_key", "q")
    monkeypatch.setattr(settings, "llm_fallback_providers", ["groq"])
    calls = []

    def make(name, fail):
        async def complete_json(**kw):
            calls.append((name, kw["model"]))
            if fail[name]:
                raise fail[name]
            return Out(ok=True)

        async def stream_text(system, messages, max_tokens=2000):
            calls.append((name, None))
            if fail[name] == "mid":
                yield "Một nửa"
                raise LLMError("Gemini đang quá tải", 503)
            if fail[name]:
                raise fail[name]
            yield f"từ {name}"
        return complete_json, stream_text

    fail = {"gemini": None, "groq": None}
    for mod, name in ((gemini, "gemini"), (openai_compat, "groq")):
        cj, st = make(name, fail)
        monkeypatch.setattr(mod, "complete_json", cj)
        monkeypatch.setattr(mod, "stream_text", st)
    return fail, calls


def run_json():
    return asyncio.run(client.complete_json(system="s", user="u", schema=Out, model="gemini-x"))


def run_stream():
    async def go():
        return [t async for t in client.stream_text("s", [{"role": "user", "content": "hi"}])]
    return asyncio.run(go())


def test_primary_ok_no_fallback(two_providers):
    fail, calls = two_providers
    assert run_json().ok and calls == [("gemini", "gemini-x")]


def test_daily_quota_falls_back_and_cools_down(two_providers):
    fail, calls = two_providers
    fail["gemini"] = LLMError("Đã dùng hết lượt gọi Gemini miễn phí của hôm nay", 503)
    assert run_json().ok
    assert calls == [("gemini", "gemini-x"), ("groq", None)]  # model của Gemini không gửi sang Groq
    calls.clear()
    assert run_json().ok and calls == [("groq", None)]       # Gemini đang nghỉ → đi thẳng Groq
    assert client._cooldown["gemini"] - client._cooldown.get("groq", 0) > settings.llm_fallback_cooldown_s


def test_content_error_does_not_fall_back(two_providers):
    fail, calls = two_providers
    fail["gemini"] = LLMError("Gemini từ chối", 422)
    with pytest.raises(LLMError):
        run_json()
    assert calls == [("gemini", "gemini-x")]


def test_both_fail_raises_last_error(two_providers):
    fail, _ = two_providers
    fail["gemini"] = LLMError("Gemini quá tải", 503)
    fail["groq"] = LLMError("Groq hết hạn mức hôm nay", 503)
    with pytest.raises(LLMError, match="Groq"):
        run_json()


def test_fallback_without_key_is_skipped(two_providers, monkeypatch):
    fail, _ = two_providers
    monkeypatch.setattr(settings, "groq_api_key", "")
    fail["gemini"] = LLMError("Gemini quá tải", 503)
    with pytest.raises(LLMError, match="Gemini"):
        run_json()


def test_stream_falls_back_before_first_text(two_providers):
    fail, _ = two_providers
    fail["gemini"] = LLMError("Gemini quá tải", 503)
    assert run_stream() == ["từ groq"]


def test_stream_never_mixes_answers(two_providers):
    fail, calls = two_providers
    fail["gemini"] = "mid"
    with pytest.raises(LLMError):
        run_stream()
    assert [c[0] for c in calls] == ["gemini"]
