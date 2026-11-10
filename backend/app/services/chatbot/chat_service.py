"""Mục 4 — điều phối chatbot: ngữ cảnh (CV/JD/kết quả phân tích) + kho kiến thức → một lượt gọi AI dạng stream.

Không gọi thêm AI để phân loại câu hỏi (tiết kiệm hạn mức): prompt tự xử lý câu hỏi ngoài phạm vi.
Giữ phần gửi cho AI gọn để vừa giới hạn token của gói miễn phí:
- CV ≤ 6.000 ký tự, JD ≤ 3.000 ký tự, kết quả phân tích chỉ giữ phần tóm tắt;
- lịch sử hội thoại: 8 lượt gần nhất, mỗi lượt ≤ 1.500 ký tự.
Dòng chèn lệnh trong CV bị loại như khi chấm điểm.
"""

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass

from app.schemas.analysis import AnalysisResult
from app.schemas.chat import ChatRequest
from app.services.chatbot import rag
from app.services.llm import client as llm
from app.services.llm.prompts import load_prompt
from app.services.matching.injection import strip_injection

CV_LIMIT, JD_LIMIT = 6000, 3000
HISTORY_TURNS, TURN_LIMIT = 8, 1500
MAX_ANSWER_TOKENS = 1500


@dataclass
class Prepared:
    system: str
    messages: list[dict]
    sources: list[str]
    has_context: bool


def _cut(text: str, limit: int) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[:limit].rstrip() + "\n[…đã rút gọn]"


CRITERIA_VI = {
    "required_skills": "Kỹ năng bắt buộc", "experience": "Kinh nghiệm", "nice_to_have": "Kỹ năng ưu tiên",
    "education": "Học vấn & chứng chỉ", "keywords_ats": "Từ khoá (ATS)", "presentation": "Trình bày",
}


def analysis_digest(a: AnalysisResult) -> str:
    """Tóm tắt kết quả phân tích cho AI: điểm, đánh giá, từng tiêu chí KÈM lời giải thích (để AI không tự đoán
    nguyên nhân), yêu cầu theo trạng thái, từ khoá thiếu, cảnh báo."""
    by = {s: [r.requirement for r in a.requirements if r.status == s] for s in ("met", "partial", "missing")}
    criteria = [
        {"name": CRITERIA_VI.get(k, k), "score_out_of_100": round(v.score) if v.score is not None else None,
         "weight_percent": round(v.weight * 100), "why": v.details}
        for k, v in a.breakdown if v.score is not None
    ]
    return json.dumps({
        "job_title": a.job_title, "overall_score": a.overall_score, "verdict": a.verdict, "summary": a.summary,
        "criteria": criteria, "requirements_met": by["met"], "requirements_partial": by["partial"],
        "requirements_missing": by["missing"], "missing_keywords": a.keywords.missing,
        "experience": {"jd_years": a.experience_fit.required_years, "cv_relevant_years": a.experience_fit.relevant_years,
                       "jd_level": a.experience_fit.jd_level, "cv_level": a.experience_fit.cv_level},
        "soft_skills_valued_by_jd": a.soft_skills, "warnings": a.ats_warnings,
        # Phân tích bổ sung (không tính điểm) — có thể rỗng với kết quả cũ trong lịch sử
        "strengths": a.strengths,
        "should_apply": a.recommendation.model_dump() if a.recommendation else None,
        "gaps_by_severity": [g.model_dump() for g in a.gaps[:10]],
        "keywords_to_improve": [{"keyword": d.keyword, "importance": d.importance, "tip": d.tip}
                                for d in a.keyword_details if d.tip][:10],
        "jd_points_to_ask_about": [{"category": f.category, "phrase": f.phrase, "note": f.note} for f in a.jd_red_flags],
    }, ensure_ascii=False)


def prepare(req: ChatRequest, cv_text: str = "", jd_text: str = "", analysis: AnalysisResult | None = None) -> Prepared:
    parts = [load_prompt("chat_system")]
    has_context = bool(cv_text or jd_text or analysis)
    if cv_text:
        cleaned, _ = strip_injection(cv_text)
        parts.append(llm.wrap_data("cv", _cut(cleaned, CV_LIMIT)))
    if jd_text:
        parts.append(llm.wrap_data("jd", _cut(jd_text, JD_LIMIT)))
    if analysis is not None:
        parts.append(llm.wrap_data("analysis", analysis_digest(analysis)))
    if not has_context:
        parts.append("The user has not attached a CV/JD analysis. If they ask about \"my CV\", suggest analysing "
                     "it on the Phân tích CV page first, then asking again from the result page.")

    docs = rag.retrieve(req.message)
    if docs:
        kb = "\n\n".join(f"[{d['source']}]\n{d['text']}" for d in docs)
        parts.append(llm.wrap_data("knowledge", kb))

    history = [{"role": m.role, "content": _cut(m.content, TURN_LIMIT)} for m in req.history[-HISTORY_TURNS * 2:]]
    # API yêu cầu tin nhắn đầu là của người dùng
    while history and history[0]["role"] != "user":
        history.pop(0)
    messages = [*history, {"role": "user", "content": req.message.strip()}]
    return Prepared(system="\n\n".join(parts), messages=messages, sources=[d["source"] for d in docs],
                    has_context=has_context)


def stream_answer(p: Prepared) -> AsyncIterator[str]:
    return llm.stream_text(p.system, p.messages, MAX_ANSWER_TOKENS)
