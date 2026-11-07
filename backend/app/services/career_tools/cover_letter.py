"""5.1 — Viết thư xin việc dựa trên CV + JD, không bịa thông tin."""

from app.schemas.career import CoverLetter, CoverLetterOutput, Language, Tone
from app.services.career_tools.text_checks import numbers_not_in, word_count
from app.services.llm import client as llm
from app.services.llm.prompts import load_prompt
from app.services.parsing.text_utils import normalize_text

MIN_WORDS, MAX_WORDS = 250, 400


async def write_cover_letter(
    cv_text: str,
    jd_text: str,
    language: Language = "vi",
    tone: Tone = "professional",
    company_name: str | None = None,
) -> CoverLetter:
    cv_text, jd_text = normalize_text(cv_text), normalize_text(jd_text)
    company = (company_name or "").strip()
    options = f"language: {language}\ntone: {tone}\ncompany_name: {company or '(not provided)'}"
    user = "\n\n".join([llm.wrap_data("options", options), llm.wrap_data("cv", cv_text), llm.wrap_data("jd", jd_text)])

    out = await llm.complete_json(
        system=load_prompt("cover_letter"), user=user, schema=CoverLetterOutput, effort="medium", max_tokens=4000
    )
    letter = out.letter.strip()
    if not letter:
        raise llm.LLMError("Không tạo được thư xin việc, vui lòng thử lại.", 502)

    warnings = [
        f"Thư có số liệu “{n}” không có trong CV hoặc JD — hãy kiểm tra lại, đừng gửi thông tin không đúng sự thật."
        for n in numbers_not_in(letter, cv_text, jd_text, company)
    ]
    count = word_count(letter)
    if count < MIN_WORDS:
        warnings.append(f"Thư hơi ngắn ({count} từ, nên 250–400 từ).")
    elif count > MAX_WORDS:
        warnings.append(f"Thư hơi dài ({count} từ, nên 250–400 từ).")
    if "[" in letter:
        warnings.append("Thư còn chỗ trống dạng [ ... ] — hãy điền thông tin thật trước khi gửi.")
    return CoverLetter(letter=letter, word_count=count, warnings=warnings)
