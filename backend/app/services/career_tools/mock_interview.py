"""Phỏng vấn thử bằng giọng nói.

Tối ưu cho gói AI miễn phí:
- Giọng nói → chữ mặc định do TRÌNH DUYỆT làm (không tốn hạn mức). Máy chủ (Groq Whisper) chỉ dùng cho trình duyệt
  không hỗ trợ — xem `transcribe`.
- Chấm CẢ PHIÊN trong MỘT lần gọi AI (thay vì mỗi câu một lần), JD/CV được rút gọn, ưu tiên Gemini.
- Chỉ số cách nói (tốc độ, từ đệm, độ dài) đo bằng code — `speaking_metrics`.
- Video (nếu bật camera) chỉ ghi trên máy người dùng, không bao giờ gửi lên máy chủ.
"""

import re
import unicodedata

from app.core.config import settings
from app.schemas.interview import (
    SessionAnswerIn,
    SessionAnswerResult,
    SessionGradeOutput,
    SessionGradeResponse,
    SpeakingMetrics,
)
from app.services.career_tools.text_checks import detect_language
from app.services.llm import client as llm
from app.services.llm.prompts import load_prompt
from app.services.parsing.text_utils import normalize_text

CONTEXT_CHARS = 3000      # JD/CV gửi kèm khi chấm được rút gọn — đủ để biết vị trí, tiết kiệm token
ANSWER_CHARS = 3000       # mỗi câu trả lời tối đa (khoảng 3 phút nói)

# Tốc độ nói "dễ nghe" khi phỏng vấn — chỉ để tham khảo. Tiếng Việt đếm theo âm tiết (mỗi chữ cách nhau dấu cách).
PACE = {"vi": (110, 230), "en": (100, 180)}
MIN_TIMED_WORDS, MIN_TIMED_SECONDS = 10, 15
SHORT_SECONDS, LONG_SECONDS = 25, 180
SHORT_WORDS = {"vi": 60, "en": 40}
LONG_WORDS = {"vi": 450, "en": 300}

_FILLERS = {
    "vi": ["ờ", "ừ", "ừm", "ờm", "à", "ơ", "kiểu như", "thì là", "nói chung là", "đại loại là", "các thứ",
           "vân vân", "nói thật là", "đúng không"],
    "en": ["um", "uh", "erm", "hmm", "you know", "i mean", "sort of", "kind of", "basically"],
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).lower()).strip()


def count_words(text: str) -> int:
    return len(re.findall(r"[^\W_]+(?:['’][^\W_]+)?", text))


def speaking_metrics(answer: str, mode: str, duration_s: float | None, language: str) -> SpeakingMetrics:
    lang = language if language in PACE else "vi"
    words = count_words(answer)
    m = SpeakingMetrics(words=words, duration_s=round(duration_s, 1) if duration_s else None)
    if words == 0:
        m.length = "empty"
        m.notes.append("Bỏ qua câu này.")
        return m

    text = f" {_norm(answer)} "
    for f in _FILLERS[lang]:
        n = len(re.findall(rf"(?<![\w]){re.escape(f)}(?![\w])", text))
        if n:
            m.fillers[f] = n
    m.filler_count = sum(m.fillers.values())

    if mode == "voice" and duration_s and duration_s >= MIN_TIMED_SECONDS and words >= MIN_TIMED_WORDS:
        wpm = words / (duration_s / 60)
        m.words_per_min = round(wpm)
        lo, hi = PACE[lang]
        m.pace = "slow" if wpm < lo else "fast" if wpm > hi else "ok"
        if m.pace == "slow":
            m.notes.append("Nói hơi chậm hoặc ngập ngừng nhiều — chuẩn bị ý chính trước khi nói sẽ trôi chảy hơn.")
        elif m.pace == "fast":
            m.notes.append("Nói hơi nhanh — chậm lại một chút và ngắt nghỉ giữa các ý để người nghe kịp theo.")

    if mode == "voice" and duration_s:
        m.length = "short" if duration_s < SHORT_SECONDS else "long" if duration_s > LONG_SECONDS else "ok"
    else:
        m.length = "short" if words < SHORT_WORDS[lang] else "long" if words > LONG_WORDS[lang] else "ok"
    if m.length == "short":
        m.notes.append("Câu trả lời ngắn — nên nói khoảng 1–2 phút, kèm một ví dụ cụ thể.")
    elif m.length == "long":
        m.notes.append("Câu trả lời dài — nên gói gọn trong khoảng 2 phút, đi thẳng vào ý chính.")

    if m.filler_count >= 3 and m.filler_count / words >= 0.03:
        top = ", ".join(f"“{k}” ({v})" for k, v in sorted(m.fillers.items(), key=lambda kv: -kv[1])[:3])
        m.notes.append(f"Dùng khá nhiều từ đệm: {top}. Thay bằng một khoảng ngừng ngắn sẽ nghe tự tin hơn.")
    return m


def delivery_summary(results: list[SessionAnswerResult], language: str) -> list[str]:
    """Nhận xét chung về cách nói, tổng hợp từ chỉ số từng câu."""
    out: list[str] = []
    answered = [r for r in results if r.metrics.length != "empty"]
    skipped = len(results) - len(answered)
    if skipped:
        out.append(f"Bỏ qua {skipped}/{len(results)} câu. Khi phỏng vấn thật, hãy luôn trả lời — kể cả khi chưa chắc, "
                   "nói cách bạn sẽ tìm hiểu hoặc xử lý.")
    timed = [r.metrics.words_per_min for r in answered if r.metrics.words_per_min]
    if timed:
        avg = round(sum(timed) / len(timed))
        lo, hi = PACE.get(language, PACE["vi"])
        unit = "âm tiết/phút" if language == "vi" else "từ/phút"
        verdict = "hơi chậm" if avg < lo else "hơi nhanh" if avg > hi else "vừa phải"
        out.append(f"Tốc độ nói trung bình khoảng {avg} {unit} — {verdict} (dễ nghe khoảng {lo}–{hi}).")
    short = sum(r.metrics.length == "short" for r in answered)
    if answered and short >= max(2, len(answered) // 2):
        out.append(f"{short}/{len(answered)} câu trả lời khá ngắn. Mỗi câu nên có bối cảnh, việc bạn làm và kết quả.")
    fillers = sum(r.metrics.filler_count for r in answered)
    words = sum(r.metrics.words for r in answered)
    if words and fillers >= 5 and fillers / words >= 0.02:
        out.append(f"Dùng {fillers} từ đệm trong cả buổi. Luyện nói chậm lại và ngừng ngắn thay cho “ờ”, “à”.")
    return out


def _cut(text: str | None, limit: int) -> str | None:
    if not text or not text.strip():
        return None
    text = normalize_text(text)
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " …"


async def grade_session(answers: list[SessionAnswerIn], jd_text: str | None, cv_text: str | None) -> SessionGradeResponse:
    jd = _cut(jd_text, CONTEXT_CHARS)
    cv = _cut(cv_text, CONTEXT_CHARS)
    language = detect_language(jd or " ".join(a.question for a in answers))

    items = [(a, normalize_text(a.answer)[:ANSWER_CHARS]) for a in answers]
    if all(not text for _, text in items):
        raise llm.LLMError("Bạn chưa trả lời câu nào nên chưa có gì để chấm.", 422)

    lines = []
    for i, (a, text) in enumerate(items, start=1):
        lines.append(f"Q{i} [{a.category or 'unknown'}]: {normalize_text(a.question)}\nA{i}: {text or '(skipped)'}")
    parts = [llm.wrap_data("options", f"language: {language}"), llm.wrap_data("answers", "\n\n".join(lines))]
    if jd:
        parts.append(llm.wrap_data("jd", jd))
    if cv:
        parts.append(llm.wrap_data("cv", cv))

    out = await llm.complete_json(
        system=load_prompt("interview_session"),
        user="\n\n".join(parts) + "\n\nGrade every answer (index = the number after Q).",
        schema=SessionGradeOutput,
        effort="low",
        max_tokens=6000,
        prefer=settings.mock_interview_provider,
    )
    by_index = {g.index: g for g in out.answers}
    clean = lambda xs, n: [x.strip() for x in xs if x and x.strip()][:n]  # noqa: E731

    results: list[SessionAnswerResult] = []
    for i, (a, text) in enumerate(items, start=1):
        g = by_index.get(i)
        metrics = speaking_metrics(text, a.mode, a.duration_s, language)
        if not text:
            score, verdict = 0, "Bỏ qua câu này."
            tip = g.tip.strip() if g and g.tip.strip() else "Hãy thử trả lời câu này ở lần luyện sau."
        elif g is None:
            score, verdict, tip = 0, "Chưa chấm được câu này.", "Bạn có thể bấm “Xem câu trả lời mẫu” để được nhận xét riêng."
        else:
            score, verdict, tip = max(0, min(10, int(g.score))), g.verdict.strip(), g.tip.strip()
        results.append(SessionAnswerResult(question=a.question, category=a.category, answer=text, mode=a.mode,
                                           score=score, verdict=verdict, tip=tip, metrics=metrics))

    overall = round(sum(r.score for r in results) / len(results) * 10)
    return SessionGradeResponse(
        overall_score=overall,
        summary=out.summary.strip(),
        strengths=clean(out.strengths, 3),
        improvements=clean(out.improvements, 4),
        delivery=delivery_summary(results, language),
        answers=results,
    )


# ---------- Giọng nói → chữ trên máy chủ (dự phòng) ----------

AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/wav", "audio/x-wav", "audio/m4a",
               "audio/x-m4a", "audio/aac", "video/webm", "video/mp4"}
_EXT = {"audio/webm": "webm", "video/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "video/mp4": "mp4",
        "audio/m4a": "m4a", "audio/x-m4a": "m4a", "audio/aac": "m4a", "audio/mpeg": "mp3", "audio/wav": "wav",
        "audio/x-wav": "wav"}


def server_transcribe_available() -> bool:
    from app.services.llm import openai_compat
    return bool(openai_compat.api_key()) and "groq.com" in settings.compat_base_url


async def transcribe(data: bytes, content_type: str, language: str) -> tuple[str, float | None]:
    """Groq Whisper. Không lưu âm thanh: dữ liệu chỉ nằm trong bộ nhớ của request rồi bị bỏ."""
    from app.services.llm import openai_compat
    from app.services.usage import store

    if not server_transcribe_available():
        raise llm.LLMError("Máy chủ chưa hỗ trợ chuyển giọng nói thành chữ. Hãy dùng Chrome/Edge hoặc gõ câu trả lời.", 503)
    mime = (content_type or "").split(";")[0].strip().lower()
    if mime not in AUDIO_TYPES:
        raise llm.LLMError("Định dạng ghi âm không được hỗ trợ.", 415)
    client = openai_compat.get_client()
    with openai_compat.api_errors("chuyển giọng nói thành chữ"):
        resp = await client.audio.transcriptions.create(
            model=settings.whisper_model,
            file=(f"answer.{_EXT.get(mime, 'webm')}", data, mime),
            language="en" if language == "en" else "vi",
            response_format="verbose_json",
            temperature=0,
        )
    text = (getattr(resp, "text", "") or "").strip()
    duration = getattr(resp, "duration", None)
    duration = float(duration) if isinstance(duration, (int, float)) else None
    # Ghi vào log chi phí: số giây âm thanh đặt ở cột input (Whisper tính hạn mức theo giây âm thanh)
    store.record_llm_call("groq", settings.whisper_model, int(round(duration or 0)), 0)
    return text, duration
