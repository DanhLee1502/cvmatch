"""⑤ Sinh gợi ý chỉnh sửa CV (mục 3). Nguyên tắc: không bịa kinh nghiệm hay số liệu.

LLM đề xuất; code kiểm tra lại:
- `before` phải trích nguyên văn từ CV (verify_quotes), nếu không → None (bỏ hẳn nếu là gợi ý viết lại bullet).
- `after` chứa số liệu không có trong CV, placeholder [..] hoặc từ khoá CV chưa có → bắt buộc hỏi lại người dùng.
"""

import json
import re

from app.schemas.analysis import AnalysisResult, Suggestion
from app.schemas.suggestion import SuggestionDraft, SuggestionOutput
from app.services.llm import client as llm
from app.services.llm.prompts import load_prompt
from app.services.matching.evidence import normalize_for_match, verify_quotes
from app.services.parsing.text_utils import normalize_text

MAX_SUGGESTIONS = 12
MAX_WEAK_BULLETS = 30
_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

_BULLET = re.compile(r"^\s*[-+*•●▪◦‣–]\s+(\S.*)$")
_HAS_DIGIT = re.compile(r"\d")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_PLACEHOLDER = re.compile(r"\[[^\[\]]+\]")


# ---------- Chuẩn bị đầu vào ----------

def weak_bullets(cv_text: str) -> list[str]:
    """Các dòng gạch đầu dòng không có con số nào (ứng viên để viết lại theo STAR/XYZ)."""
    out: list[str] = []
    for line in cv_text.splitlines():
        m = _BULLET.match(line)
        if m and not _HAS_DIGIT.search(line):
            text = m.group(1).strip()
            if len(text.split()) >= 3 and text not in out:
                out.append(text)
    return out[:MAX_WEAK_BULLETS]


def _build_user_message(cv_text: str, analysis: AnalysisResult, bullets: list[str]) -> str:
    partial = [{"requirement": r.requirement, "category": r.category, "note": r.note}
               for r in analysis.requirements if r.status == "partial"]
    missing = [{"requirement": r.requirement, "category": r.category, "note": r.note}
               for r in analysis.requirements if r.status == "missing"]
    dump = lambda x: json.dumps(x, ensure_ascii=False, indent=1)  # noqa: E731
    context = f"Target job: {analysis.job_title or 'n/a'}"
    return "\n\n".join([
        context,
        llm.wrap_data("partial_requirements", dump(partial)),
        llm.wrap_data("missing_requirements", dump(missing)),
        llm.wrap_data("missing_keywords", dump(analysis.keywords.missing)),
        llm.wrap_data("jd_soft_skills", dump(analysis.soft_skills)),
        llm.wrap_data("weak_bullets", "\n".join(f"- {b}" for b in bullets)),
        llm.wrap_data("cv", cv_text),
        "Write the suggestions.",
    ])


# ---------- Chống bịa ----------

def _numbers(text: str) -> set[str]:
    out: set[str] = set()
    for n in _NUMBER.findall(text):
        out.add(n)
        out.add(re.sub(r"[.,]", "", n))  # 1.000 ≈ 1,000 ≈ 1000
    return out


def fabricated_numbers(after: str, cv_text: str) -> list[str]:
    """Các con số trong `after` không xuất hiện trong CV (bỏ qua số nằm trong placeholder [..])."""
    cv_nums = _numbers(cv_text)
    found: list[str] = []
    for n in _NUMBER.findall(_PLACEHOLDER.sub(" ", after)):
        if n not in cv_nums and re.sub(r"[.,]", "", n) not in cv_nums and n not in found:
            found.append(n)
    return found


def mask_numbers(after: str, fake: list[str]) -> str:
    """Thay số liệu bịa bằng [?] để người dùng không chép nhầm số giả vào CV (giữ nguyên placeholder sẵn có)."""
    fake_set = set(fake)
    parts = re.split(r"(\[[^\[\]]+\])", after)
    return "".join(
        p if _PLACEHOLDER.fullmatch(p) else _NUMBER.sub(lambda m: "[?]" if m.group(0) in fake_set else m.group(0), p)
        for p in parts
    )


def _contains_term(term: str, text_norm: str) -> bool:
    t = normalize_for_match(term)
    return bool(t) and re.search(rf"(?<![\w]){re.escape(t)}(?![\w])", text_norm) is not None


def _new_keywords(after: str, keywords: list[str], cv_norm: str) -> list[str]:
    after_norm = normalize_for_match(after)
    return [k for k in keywords if _contains_term(k, after_norm) and not _contains_term(k, cv_norm)]


def _sanitize(d: SuggestionDraft, cv_text: str, cv_norm: str, missing_keywords: list[str]) -> Suggestion | None:
    issue = (d.issue or "").strip()
    before = (d.before or "").strip() or None
    after = (d.after or "").strip() or None
    question = (d.question_for_user or "").strip() or None
    needs_input = d.needs_user_input

    if before is not None:
        verified = verify_quotes([before], cv_norm)
        if verified:
            before = verified[0]
        else:
            if d.kind == "rewrite_bullet":
                return None  # viết lại một dòng không có trong CV → không có ý nghĩa
            before = None

    if not issue and not after:
        return None
    if before and after and normalize_for_match(before) == normalize_for_match(after):
        after = None  # "viết lại" mà không đổi gì
        if not issue:
            return None

    if after:
        placeholders = _PLACEHOLDER.findall(after)
        fake_nums = fabricated_numbers(after, cv_text)
        new_kw = _new_keywords(after, missing_keywords, cv_norm)
        model_flagged = needs_input and question
        if fake_nums:
            needs_input = True
            after = mask_numbers(after, fake_nums)
            if not model_flagged:
                question = (f"Gợi ý cần số liệu thật ở vị trí [?] (AI đã đề xuất {', '.join(fake_nums)} nhưng CV "
                            "không có) — hãy điền con số thật của bạn, hoặc bỏ đi nếu không có.")
        if placeholders:
            needs_input = True
            if not question:
                question = f"Bạn hãy điền số liệu/thông tin thật cho {', '.join(dict.fromkeys(placeholders))}."
        if new_kw:
            needs_input = True
            if not question:
                question = (f"Bạn có thực sự có kinh nghiệm với {', '.join(new_kw)} không? "
                            "Chỉ thêm vào CV nếu đúng.")

    if needs_input and not question:
        question = "Bạn hãy bổ sung thông tin thật (số liệu, kết quả cụ thể) để hoàn thiện gợi ý này."
    if not needs_input:
        question = None

    return Suggestion(
        section=(d.section or "").strip() or "Chung",
        issue=issue,
        before=before,
        after=after,
        priority=d.priority,
        needs_user_input=needs_input,
        question_for_user=question,
    )


def postprocess(drafts: list[SuggestionDraft], cv_text: str, analysis: AnalysisResult) -> list[Suggestion]:
    cv_norm = normalize_for_match(cv_text)
    cleaned = [s for d in drafts if (s := _sanitize(d, cv_text, cv_norm, analysis.keywords.missing))]
    cleaned.sort(key=lambda s: _PRIORITY_ORDER[s.priority])  # sort ổn định: giữ thứ tự LLM trong cùng mức

    result: list[Suggestion] = []
    seen_before: set[str] = set()
    seen_content: set[tuple[str, str]] = set()
    for s in cleaned:
        key_before = normalize_for_match(s.before) if s.before else None
        key_content = (normalize_for_match(s.after or ""), normalize_for_match(s.issue) if not s.after else "")
        if (key_before and key_before in seen_before) or key_content in seen_content:
            continue
        if key_before:
            seen_before.add(key_before)
        seen_content.add(key_content)
        result.append(s)
        if len(result) >= MAX_SUGGESTIONS:
            break
    return result


# ---------- Điểm vào ----------

async def suggest(cv_text: str, analysis: AnalysisResult) -> list[Suggestion]:
    cv_text = normalize_text(cv_text)
    bullets = weak_bullets(cv_text)
    has_gaps = any(r.status != "met" for r in analysis.requirements) or analysis.keywords.missing
    if not (bullets or has_gaps):
        return []

    output = await llm.complete_json(
        system=load_prompt("suggest"),
        user=_build_user_message(cv_text, analysis, bullets),
        schema=SuggestionOutput,
        effort="medium",
    )
    return postprocess(output.suggestions, cv_text, analysis)
