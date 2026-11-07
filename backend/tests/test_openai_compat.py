"""Nhà cung cấp tương thích OpenAI (Groq) — dùng client giả, không gọi API thật."""

import asyncio
import json
from types import SimpleNamespace as NS

import httpx
import openai
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.schemas.jd import StructuredJD
from app.services.llm import client as llm
from app.services.llm import gemini, openai_compat

JD = {"title": "Backend", "level": "mid", "domain": "IT", "min_years_experience": 2, "required_skills": ["Python"],
      "nice_to_have_skills": [], "responsibilities": ["API"], "education_requirements": [], "keywords": ["Python"]}


def reply(text: str, finish: str = "stop"):
    return NS(choices=[NS(message=NS(content=text), finish_reason=finish)], usage=None)


def err(cls, code: int, body=None):
    resp = httpx.Response(code, request=httpx.Request("POST", "http://test"))
    return cls("error", response=resp, body=body or {"error": {"message": "x"}})


class FakeCompletions:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def fake_groq(monkeypatch):
    async def instant(_):
        return None

    def install(*replies):
        comp = FakeCompletions(replies)
        monkeypatch.setattr(settings, "groq_api_key", "test-key")
        monkeypatch.setattr(settings, "anthropic_api_key", "")
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        monkeypatch.setattr(settings, "compat_retries", 0)
        monkeypatch.setattr(settings, "compat_fallback_models", [])
        monkeypatch.setattr(settings, "compat_rate_limit_waits", 0)  # test riêng bật lại việc chờ
        monkeypatch.setattr(openai_compat, "_client", NS(chat=NS(completions=comp)))
        monkeypatch.setattr(openai_compat, "_sleep", instant)
        return comp
    return install


def run(coro):
    return asyncio.run(coro)


def test_provider_auto_prefers_groq_over_gemini(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(settings, "anthropic_api_key", "")
    monkeypatch.setattr(settings, "gemini_api_key", "g")
    monkeypatch.setattr(settings, "groq_api_key", "q")
    assert llm.provider() == "groq" and llm.model_name() == settings.compat_model_main
    assert llm.ocr_provider() == "gemini"  # model Groq không đọc ảnh → OCR dùng Gemini
    monkeypatch.setattr(settings, "gemini_api_key", "")
    assert llm.ocr_provider() == "groq"


def test_success_uses_json_schema_and_reasoning_effort(fake_groq):
    comp = fake_groq(reply(json.dumps(JD)))
    jd = run(llm.complete_json(system="SYS", user="USER", schema=StructuredJD, effort="low"))
    assert jd.title == "Backend"
    call = comp.calls[0]
    assert call["model"] == settings.compat_model_main
    assert call["response_format"]["type"] == "json_schema" and call["response_format"]["json_schema"]["strict"] is False
    assert call["reasoning_effort"] == "low"  # gpt-oss
    assert call["max_tokens"] == settings.compat_max_tokens
    # Schema đã nằm trong response_format → không chép lại vào prompt (tiết kiệm token/phút)
    assert "SYS" in call["messages"][0]["content"] and "JSON Schema" not in call["messages"][0]["content"]


def test_reasoning_effort_not_sent_to_other_models(fake_groq, monkeypatch):
    comp = fake_groq(reply(json.dumps(JD)))
    run(llm.complete_json(system="s", user="u", schema=StructuredJD, model="qwen/qwen3.8-27b"))
    assert "reasoning_effort" not in comp.calls[0]


def test_json_schema_rejected_switches_to_json_object(fake_groq):
    comp = fake_groq(err(openai.BadRequestError, 400, {"error": {"message": "response_format json_schema not supported"}}),
                     reply(json.dumps(JD)), reply(json.dumps(JD)))
    run(llm.complete_json(system="s", user="u", schema=StructuredJD))
    assert comp.calls[1]["response_format"] == {"type": "json_object"}
    assert "JSON Schema" in comp.calls[1]["messages"][0]["content"]  # json_object → schema nằm trong prompt
    run(llm.complete_json(system="s", user="u", schema=StructuredJD))  # lần sau dùng luôn json_object
    assert comp.calls[2]["response_format"] == {"type": "json_object"}


def test_server_side_json_failure_retries_in_json_object_mode(fake_groq):
    failed = err(openai.BadRequestError, 400, {"error": {"message": "Failed to generate JSON. Please adjust your "
                                                         "prompt.", "code": "json_validate_failed"}})
    comp = fake_groq(failed, reply(json.dumps(JD)))
    assert run(llm.complete_json(system="s", user="u", schema=StructuredJD)).title == "Backend"
    assert comp.calls[1]["response_format"] == {"type": "json_object"}
    assert openai_compat._json_schema_unsupported is False  # chỉ đổi cho lần thử này


def test_server_side_json_failure_twice_gives_clear_error(fake_groq):
    failed = err(openai.BadRequestError, 400, {"error": {"message": "Failed to generate JSON"}})
    fake_groq(failed, failed)
    with pytest.raises(llm.LLMError) as e:
        run(llm.complete_json(system="s", user="u", schema=StructuredJD))
    assert e.value.status_code == 502 and "Kết quả phân tích bị lỗi" in e.value.message


def rate_limited(retry_after: str | None):
    headers = {"retry-after": retry_after} if retry_after else {}
    resp = httpx.Response(429, headers=headers, request=httpx.Request("POST", "http://test"))
    return openai.RateLimitError("rate", response=resp, body={"error": {"message": "tokens per minute (TPM)"}})


def test_per_minute_limit_waits_retry_after_then_same_model(fake_groq, monkeypatch):
    waited = []

    async def record(seconds):
        waited.append(seconds)

    comp = fake_groq(rate_limited("7"), rate_limited("200"), reply(json.dumps(JD)))
    monkeypatch.setattr(openai_compat, "_sleep", record)
    monkeypatch.setattr(settings, "compat_fallback_models", ["backup"])
    monkeypatch.setattr(settings, "compat_rate_limit_waits", 4)
    run(llm.complete_json(system="s", user="u", schema=StructuredJD))
    assert waited == [7.0, openai_compat.MAX_WAIT_S]  # retry-after quá dài bị giới hạn
    assert [c["model"] for c in comp.calls] == [settings.compat_model_main] * 3  # không chuyển sang model yếu hơn


def test_invalid_json_is_repaired_once(fake_groq):
    comp = fake_groq(reply('{"title": "x"}'), reply(json.dumps(JD)))
    assert run(llm.complete_json(system="s", user="u", schema=StructuredJD)).title == "Backend"
    assert "does not match the schema" in comp.calls[1]["messages"][-1]["content"]


def test_invalid_json_twice_gives_clear_error(fake_groq):
    fake_groq(reply("not json"), reply("still not json"))
    with pytest.raises(llm.LLMError) as e:
        run(llm.complete_json(system="s", user="u", schema=StructuredJD))
    assert e.value.status_code == 502


def test_rate_limit_falls_back_and_cools_down(fake_groq, monkeypatch):
    comp = fake_groq(err(openai.RateLimitError, 429), reply(json.dumps(JD)), reply(json.dumps(JD)))
    monkeypatch.setattr(settings, "compat_fallback_models", ["backup"])
    monkeypatch.setattr(settings, "compat_rate_limit_waits", 0)  # hết lượt chờ → chuyển model dự phòng
    run(llm.complete_json(system="s", user="u", schema=StructuredJD))
    run(llm.complete_json(system="s", user="u", schema=StructuredJD))
    assert [c["model"] for c in comp.calls] == [settings.compat_model_main, "backup", "backup"]


def test_requests_are_serialized(fake_groq, monkeypatch):
    """compat_max_concurrency=1: các lời gọi song song (vd xếp hạng nhiều CV) được gửi lần lượt."""
    active = {"now": 0, "max": 0}

    class Slow:
        async def create(self, **kwargs):
            active["now"] += 1
            active["max"] = max(active["max"], active["now"])
            await asyncio.sleep(0.01)
            active["now"] -= 1
            return reply(json.dumps(JD))

    fake_groq()
    monkeypatch.setattr(openai_compat, "_client", NS(chat=NS(completions=Slow())))

    async def many():
        await asyncio.gather(*(llm.complete_json(system="s", user="u", schema=StructuredJD) for _ in range(4)))

    run(many())
    assert active["max"] == 1


@pytest.mark.parametrize(("exc", "status", "text"), [
    (err(openai.AuthenticationError, 401), 503, "GROQ_API_KEY không hợp lệ"),
    (err(openai.RateLimitError, 429, {"error": {"message": "Rate limit reached ... tokens per day (TPD)"}}), 503,
     "hết hạn mức Groq miễn phí của hôm nay"),
    (rate_limited(None), 503, "giới hạn lượt gọi mỗi phút"),
    (err(openai.NotFoundError, 404), 503, "COMPAT_MODEL_MAIN"),
    (err(openai.InternalServerError, 503), 503, "quá tải"),
])
def test_errors_are_vietnamese(fake_groq, exc, status, text):
    fake_groq(exc)
    with pytest.raises(llm.LLMError) as e:
        run(llm.complete_json(system="s", user="u", schema=StructuredJD))
    assert e.value.status_code == status and text in e.value.message


def test_ocr_with_groq_and_no_gemini_key_explains(fake_groq):
    fake_groq()
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    r = TestClient(app).post("/api/extract/cv/file", files={"file": ("cv.png", png, "image/png")})
    assert r.status_code == 503 and "không đọc được ảnh" in r.json()["detail"]


def test_ocr_with_groq_uses_gemini_when_available(fake_groq, monkeypatch):
    fake_groq()
    calls = []

    async def fake_ocr(content, media_type, system):
        calls.append(media_type)
        return "NGUYỄN VĂN AN\n- Lập trình viên Python 3 năm kinh nghiệm xây dựng API cho ngân hàng và ví điện tử", False

    monkeypatch.setattr(settings, "gemini_api_key", "g")
    monkeypatch.setattr(gemini, "ocr", fake_ocr)
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    r = TestClient(app).post("/api/extract/cv/file", files={"file": ("cv.png", png, "image/png")})
    assert r.status_code == 200 and calls == ["image/png"]


def test_pdf_to_png_pages():
    import pymupdf as fitz

    doc = fitz.open()
    for _ in range(2):
        doc.new_page().insert_text((50, 50), "Hello")
    pages = openai_compat.pdf_to_png_pages(doc.tobytes())
    assert len(pages) == 2 and all(p.startswith(b"\x89PNG") for p in pages)
