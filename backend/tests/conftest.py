"""Test không bao giờ gọi API thật: bỏ key Gemini/Groq và mặc định dùng nhánh Claude (các test tự giả lập LLM)."""

import pytest

from app.core.config import settings
from app.services.llm import client, gemini, openai_compat


@pytest.fixture(autouse=True)
def _isolated_usage_db(monkeypatch, tmp_path):
    """Log lượt dùng ghi vào thư mục tạm của từng test; giới hạn lượt tắt (test riêng bật lại)."""
    monkeypatch.setattr(settings, "usage_db_path", str(tmp_path / "usage.db"))
    monkeypatch.setattr(settings, "app_db_path", str(tmp_path / "app.db"))
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    monkeypatch.setattr(settings, "admin_token", "")
    monkeypatch.setattr(settings, "admin_emails", [])
    monkeypatch.setattr(settings, "require_consent", False)  # test riêng (test_consent_password) bật lại
    monkeypatch.setattr(settings, "brevo_api_key", "")       # test không bao giờ gửi email thật
    # Đăng ký thẳng (không chờ mã email) cho các test cũ; test_register_verification bật lại
    monkeypatch.setattr(settings, "register_email_verification", False)


@pytest.fixture(autouse=True)
def _no_real_ai(monkeypatch):
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(settings, "gemini_api_key", "")
    monkeypatch.setattr(settings, "groq_api_key", "")
    monkeypatch.setattr(settings, "llm_provider", "auto")
    for mod in (gemini, openai_compat):
        monkeypatch.setattr(mod, "_client", None)
        monkeypatch.setattr(mod, "_cooldown", {})
    monkeypatch.setattr(openai_compat, "_json_schema_unsupported", False)
    monkeypatch.setattr(settings, "llm_fallback_providers", [])
    monkeypatch.setattr(client, "_cooldown", {})
    # Không gọi giọng đọc thật (edge-tts ra mạng); test TTS tự bật lại và giả lập
    from app.services.career_tools import tts
    monkeypatch.setattr(settings, "tts_providers", [])
    tts._cache.clear()
    monkeypatch.setattr(tts, "_tts_client", None)
    monkeypatch.setattr(tts, "_cache_bytes", 0)
