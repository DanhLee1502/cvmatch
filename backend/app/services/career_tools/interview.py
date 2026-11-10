"""5.2 — Sinh câu hỏi phỏng vấn dự kiến (kèm câu hỏi về điểm yếu nếu có CV)."""

from app.schemas.career import (
    InterviewAnswerFeedback,
    InterviewAnswerOutput,
    InterviewQuestion,
    InterviewQuestionsOutput,
    QuestionCategory,
)
from app.services.career_tools.text_checks import detect_language, numbers_not_in, word_count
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


# Câu trả lời quá ngắn thì không đủ để chấm chi tiết — vẫn chấm nhưng nhắc người dùng viết đầy đủ hơn
MIN_ANSWER_WORDS = 15


async def grade_interview_answer(
    question: str,
    answer: str,
    *,
    category: QuestionCategory | None = None,
    jd_text: str | None = None,
    cv_text: str | None = None,
) -> InterviewAnswerFeedback:
    """5.2b — Nhận xét câu trả lời phỏng vấn của người dùng: điểm 0-10, điểm mạnh, cần cải thiện, bản viết lại.

    Bản viết lại chỉ được dùng thông tin có trong câu trả lời/CV; số liệu không có nguồn bị cảnh báo bằng code."""
    question = normalize_text(question)
    answer = normalize_text(answer)
    jd_text = normalize_text(jd_text) if jd_text and jd_text.strip() else None
    cv_text = normalize_text(cv_text) if cv_text and cv_text.strip() else None
    language = detect_language(question + "\n" + answer)

    options = f"language: {language}\nquestion_category: {category or 'unknown'}"
    parts = [llm.wrap_data("options", options), llm.wrap_data("question", question), llm.wrap_data("answer", answer)]
    if jd_text:
        parts.append(llm.wrap_data("jd", jd_text))
    if cv_text:
        parts.append(llm.wrap_data("cv", cv_text))

    out = await llm.complete_json(
        system=load_prompt("interview_feedback"),
        user="\n\n".join(parts),
        schema=InterviewAnswerOutput,
        effort="low",
        max_tokens=4000,
    )
    if not out.verdict.strip() and not out.strengths and not out.improvements:
        raise llm.LLMError("Không nhận xét được câu trả lời, vui lòng thử lại.", 502)

    warnings: list[str] = []
    invented = numbers_not_in(out.improved_answer, answer, cv_text or "", question)
    if invented:
        warnings.append(
            "Câu trả lời mẫu có số liệu không thấy trong câu trả lời hay CV của bạn: " + ", ".join(invented[:8])
            + ". Hãy thay bằng số thật của bạn hoặc bỏ đi."
        )
    if word_count(answer) < MIN_ANSWER_WORDS:
        warnings.append("Câu trả lời khá ngắn nên nhận xét chỉ mang tính tham khảo. "
                        "Khi phỏng vấn thật, hãy trả lời khoảng 1-2 phút kèm ví dụ cụ thể.")

    clean = lambda xs: [x.strip() for x in xs if x and x.strip()][:6]  # noqa: E731
    return InterviewAnswerFeedback(
        score=max(0, min(10, int(out.score))),
        verdict=out.verdict.strip(),
        strengths=clean(out.strengths),
        improvements=clean(out.improvements),
        improved_answer=out.improved_answer.strip(),
        warnings=warnings,
    )
