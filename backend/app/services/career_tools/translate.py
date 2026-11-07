"""5.5 — Dịch CV Việt ↔ Anh, giữ nguyên sự kiện và số liệu."""

from app.schemas.career import Language, TranslatedCV, TranslationOutput
from app.services.career_tools.text_checks import numbers_not_in
from app.services.llm import client as llm
from app.services.llm.prompts import load_prompt
from app.services.parsing.text_utils import normalize_text


async def translate_cv(cv_text: str, target_language: Language) -> TranslatedCV:
    cv_text = normalize_text(cv_text)
    user = "\n\n".join([llm.wrap_data("options", f"target_language: {target_language}"), llm.wrap_data("cv", cv_text)])
    out = await llm.complete_json(
        system=load_prompt("translate_cv"), user=user, schema=TranslationOutput, effort="low"
    )
    text = out.text.strip()
    if not text:
        raise llm.LLMError("Không dịch được CV, vui lòng thử lại.", 502)

    warnings = [
        f"Số “{n}” trong CV gốc không có trong bản dịch — hãy kiểm tra lại."
        for n in numbers_not_in(cv_text, text)
    ]
    extra = numbers_not_in(text, cv_text)
    if extra:
        warnings.append(f"Bản dịch có số không có trong CV gốc: {', '.join(extra)} — hãy kiểm tra lại.")
    return TranslatedCV(text=text, warnings=warnings)
