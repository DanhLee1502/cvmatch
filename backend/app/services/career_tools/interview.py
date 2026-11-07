"""5.2 — Sinh câu hỏi phỏng vấn dự kiến (kèm câu hỏi về điểm yếu nếu có CV)."""

from app.schemas.career import InterviewQuestion, InterviewQuestionsOutput
from app.services.career_tools.text_checks import detect_language
from app.services.llm import client as llm
from app.services.llm.prompts import load_prompt
from app.services.parsing.text_utils import normalize_text

MIN_COUNT, MAX_COUNT = 3, 20


async def generate_interview_questions(
    jd_text: str, cv_text: str | None = None, count: int = 10
) -> list[InterviewQuestion]:
    count = max(MIN_COUNT, min(MAX_COUNT, int(count)))
    jd_text = normalize_text(jd_text)
    cv_text = normalize_text(cv_text) if cv_text and cv_text.strip() else None
    language = detect_language(jd_text)  # tiếng Việt trừ khi JD viết bằng tiếng Anh

    options = f"number_of_questions: {count}\nlanguage: {language}\ncv_provided: {'yes' if cv_text else 'no'}"
    parts = [llm.wrap_data("options", options), llm.wrap_data("jd", jd_text)]
    if cv_text:
        parts.append(llm.wrap_data("cv", cv_text))

    out = await llm.complete_json(
        system=load_prompt("interview_questions"),
        user="\n\n".join(parts),
        schema=InterviewQuestionsOutput,
        effort="low",
        max_tokens=8000,
    )
    questions = [q for q in out.questions if q.question.strip()]
    if not cv_text:  # không có CV thì không thể có câu hỏi về khoảng trống
        questions = [q for q in questions if q.category != "gap"]
    if not questions:
        raise llm.LLMError("Không tạo được câu hỏi phỏng vấn, vui lòng thử lại.", 502)
    return questions[:count]
