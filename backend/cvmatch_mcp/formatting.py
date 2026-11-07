"""Hiển thị kết quả dạng Markdown (tiếng Việt) cho từng loại kết quả của CVMatch."""

from app.schemas.analysis import AnalysisResult, ScoreItem, Suggestion
from app.schemas.career import CoverLetter, InterviewQuestion, JobComparison, TranslatedCV
from app.schemas.extraction import ExtractionResult

CATEGORY_LABELS = {
    "required_skills": "Kỹ năng bắt buộc",
    "experience": "Kinh nghiệm",
    "nice_to_have": "Kỹ năng ưu tiên",
    "education": "Học vấn",
    "keywords_ats": "Từ khoá ATS",
    "presentation": "Trình bày",
}
REQUIREMENT_CATEGORY = {
    "required_skill": "bắt buộc",
    "nice_to_have": "ưu tiên",
    "experience": "kinh nghiệm",
    "education": "học vấn",
}
STATUS_LABELS = {"met": "Đáp ứng", "partial": "Đáp ứng một phần", "missing": "Còn thiếu"}
LEVEL_FIT_LABELS = {"under": "thấp hơn yêu cầu", "match": "phù hợp", "over": "cao hơn yêu cầu", "unknown": "chưa xác định"}
PRIORITY_LABELS = {"high": "Ưu tiên cao", "medium": "Ưu tiên vừa", "low": "Ưu tiên thấp"}
QUESTION_CATEGORY = {"technical": "Chuyên môn", "behavioral": "Hành vi", "situational": "Tình huống", "gap": "Điểm còn thiếu"}
METHOD_LABELS = {
    "pdf_text": "đọc text từ PDF",
    "docx": "đọc file DOCX",
    "ocr": "OCR bằng AI",
    "plain_text": "text dán vào",
    "web": "lấy từ trang web",
}


def num(value: float | None) -> str:
    return "—" if value is None else f"{value:g}"


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def quote(text: str) -> list[str]:
    return [f"> {line}" if line.strip() else ">" for line in text.strip().splitlines()]


def warnings_section(warnings: list[str], title: str = "Cảnh báo") -> list[str]:
    if not warnings:
        return []
    return [f"## {title}", "", *[f"- {w}" for w in warnings], ""]


def join(lines: list[str]) -> str:
    return "\n".join(lines).rstrip() + "\n"


# ---------- Trích xuất ----------

def extraction_markdown(result: ExtractionResult, heading: str) -> str:
    meta = [f"- **Nguồn:** {result.source or '(không rõ)'}", f"- **Cách đọc:** {METHOD_LABELS.get(result.method, result.method)}"]
    if result.title:
        meta.append(f"- **Tiêu đề trang:** {result.title}")
    if result.page_count:
        meta.append(f"- **Số trang:** {result.page_count}")
    meta.append(f"- **Số ký tự:** {result.char_count}")
    return join([
        f"# {heading}", "", *meta, "",
        *warnings_section(result.warnings),
        "## Nội dung", "", result.text,
    ])


# ---------- Phân tích ----------

def _breakdown_rows(analysis: AnalysisResult) -> list[str]:
    rows = ["| Tiêu chí | Điểm | Trọng số |", "|---|---:|---:|"]
    for key, label in CATEGORY_LABELS.items():
        item: ScoreItem = getattr(analysis.breakdown, key)
        if item.score is None and not item.weight:
            continue  # JD không yêu cầu tiêu chí này
        rows.append(f"| {label} | {num(item.score)} | {round(item.weight * 100)}% |")
    return rows


def _requirements(analysis: AnalysisResult) -> list[str]:
    out: list[str] = []
    for status in ("met", "partial", "missing"):
        reqs = [r for r in analysis.requirements if r.status == status]
        if not reqs:
            continue
        out += [f"### {STATUS_LABELS[status]} ({len(reqs)})", ""]
        for r in reqs:
            line = f"- **{r.requirement}** _({REQUIREMENT_CATEGORY.get(r.category, r.category)})_"
            if r.note:
                line += f" — {r.note}"
            out.append(line)
            out += [f"  - Bằng chứng: “{e}”" for e in r.evidence]
        out.append("")
    return out


def score_header(analysis: AnalysisResult) -> list[str]:
    title = analysis.job_title.strip() or "(chưa rõ vị trí)"
    return [f"**Vị trí:** {title} · **Điểm phù hợp:** {num(analysis.overall_score)}/100 · **Đánh giá:** {analysis.verdict}"]


CONCISE_HINT = "_Bản rút gọn — gọi lại với `detail: \"full\"` để xem bằng chứng và ghi chú từng yêu cầu._"


def shorten(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _names(reqs) -> str:
    return "; ".join(f"{r.requirement} ({REQUIREMENT_CATEGORY.get(r.category, r.category)})" for r in reqs)


def analysis_concise_markdown(analysis: AnalysisResult, cv_warnings: list[str]) -> str:
    """Bản rút gọn (~1/4 độ dài): đủ để agent trả lời về điểm, yêu cầu còn thiếu và cảnh báo."""
    fit = analysis.experience_fit
    scores = []
    for key, label in CATEGORY_LABELS.items():
        item: ScoreItem = getattr(analysis.breakdown, key)
        if item.score is not None:
            scores.append(f"{label} {round(item.score)}")
    by = {s: [r for r in analysis.requirements if r.status == s] for s in ("met", "partial", "missing")}
    lines = ["# Đánh giá CV so với JD (rút gọn)", "", *score_header(analysis), ""]
    if analysis.summary:
        lines += [shorten(analysis.summary, 300), ""]
    lines.append(f"- **Điểm tiêu chí:** {' · '.join(scores) or '—'}")
    lines.append(f"- **Yêu cầu JD:** đáp ứng {len(by['met'])} · một phần {len(by['partial'])} · "
                 f"còn thiếu {len(by['missing'])}")
    if by["missing"]:
        lines.append(f"- **Còn thiếu:** {_names(by['missing'])}")
    if by["partial"]:
        lines.append(f"- **Một phần:** {_names(by['partial'])}")
    lines.append(f"- **Kinh nghiệm:** CV {num(fit.relevant_years)} năm liên quan / JD yêu cầu {num(fit.required_years)} năm"
                 f" · cấp bậc {LEVEL_FIT_LABELS.get(fit.level_fit, fit.level_fit)}")
    if analysis.keywords.missing:
        lines.append(f"- **Từ khoá ATS chưa có:** {', '.join(analysis.keywords.missing)}")
    warnings = analysis.ats_warnings + cv_warnings
    if warnings:
        lines.append(f"- **Cảnh báo ({len(warnings)}):** " + " | ".join(shorten(w, 160) for w in warnings))
    return join([*lines, "", CONCISE_HINT])


def analysis_concise_dict(analysis: AnalysisResult, cv_warnings: list[str]) -> dict:
    """JSON rút gọn: bỏ bằng chứng/ghi chú từng yêu cầu và chi tiết điểm."""
    return {
        "job_title": analysis.job_title,
        "overall_score": analysis.overall_score,
        "verdict": analysis.verdict,
        "summary": analysis.summary,
        "scores": {k: getattr(analysis.breakdown, k).score for k in CATEGORY_LABELS},
        "requirements": [{"requirement": r.requirement, "category": r.category, "status": r.status}
                         for r in analysis.requirements],
        "experience_fit": analysis.experience_fit.model_dump(),
        "missing_keywords": analysis.keywords.missing,
        "ats_warnings": analysis.ats_warnings,
        "soft_skills": analysis.soft_skills,
        "cv_warnings": cv_warnings,
    }


def analysis_markdown(analysis: AnalysisResult, cv_warnings: list[str], concise: bool = False) -> str:
    if concise:
        return analysis_concise_markdown(analysis, cv_warnings)
    fit = analysis.experience_fit
    lines = [
        "# Kết quả đánh giá CV so với JD", "",
        *score_header(analysis), "",
    ]
    if analysis.summary:
        lines += [analysis.summary.strip(), ""]
    lines += ["## Điểm theo tiêu chí", "", *_breakdown_rows(analysis), ""]
    lines += ["## Yêu cầu của JD", "", *(_requirements(analysis) or ["_JD không có yêu cầu cụ thể._", ""])]
    lines += [
        "## Kinh nghiệm & cấp bậc", "",
        f"- Số năm yêu cầu: {num(fit.required_years)} · Số năm liên quan trong CV: {num(fit.relevant_years)}",
        f"- Cấp bậc JD: {fit.jd_level} · Cấp bậc CV: {fit.cv_level} → {LEVEL_FIT_LABELS.get(fit.level_fit, fit.level_fit)}",
        "",
    ]
    missing = analysis.missing_skills
    if missing.required or missing.nice_to_have:
        lines += ["## Kỹ năng còn thiếu", ""]
        if missing.required:
            lines.append(f"- **Bắt buộc:** {', '.join(missing.required)}")
        if missing.nice_to_have:
            lines.append(f"- **Ưu tiên:** {', '.join(missing.nice_to_have)}")
        lines.append("")
    if analysis.keywords.found or analysis.keywords.missing:
        lines += [
            "## Từ khoá ATS", "",
            f"- Có trong CV: {', '.join(analysis.keywords.found) or 'không'}",
            f"- Chưa có: {', '.join(analysis.keywords.missing) or 'không'}",
            "",
        ]
    lines += warnings_section(analysis.ats_warnings, "Cảnh báo ATS")
    lines += warnings_section(cv_warnings, "Cảnh báo khi đọc CV")
    return join(lines)


# ---------- Gợi ý ----------

def suggestions_concise_markdown(analysis: AnalysisResult, suggestions: list[Suggestion], cv_warnings: list[str]) -> str:
    """Mỗi gợi ý 1–2 dòng: mức ưu tiên, mục, câu đề xuất (hoặc vấn đề), cờ cần số liệu thật."""
    need_input = sum(1 for s in suggestions if s.needs_user_input)
    lines = ["# Gợi ý chỉnh sửa CV (rút gọn)", "", *score_header(analysis), ""]
    if not suggestions:
        return join([*lines, "_Không có gợi ý nào — CV đã đáp ứng tốt các yêu cầu của JD._"])
    lines += [f"**{len(suggestions)}** gợi ý · **{need_input}** cần bạn điền thông tin thật (chỗ `[...]`, không dùng số bịa).", ""]
    for i, s in enumerate(suggestions, start=1):
        flag = " ⟨cần thông tin thật⟩" if s.needs_user_input else ""
        body = s.after or s.issue
        lines.append(f"{i}. [{PRIORITY_LABELS.get(s.priority, s.priority)}] {s.section}{flag}: {shorten(body, 220)}")
    if cv_warnings:
        lines += ["", f"Cảnh báo khi đọc CV: {' | '.join(shorten(w, 160) for w in cv_warnings)}"]
    return join([*lines, "", "_Bản rút gọn — gọi lại với `detail: \"full\"` để xem câu gốc, lý do và câu hỏi cho từng gợi ý._"])


def suggestions_markdown(analysis: AnalysisResult, suggestions: list[Suggestion], cv_warnings: list[str],
                         concise: bool = False) -> str:
    if concise:
        return suggestions_concise_markdown(analysis, suggestions, cv_warnings)
    need_input = sum(1 for s in suggestions if s.needs_user_input)
    lines = ["# Gợi ý chỉnh sửa CV", "", *score_header(analysis), ""]
    if not suggestions:
        lines += ["_Không có gợi ý nào — CV đã đáp ứng tốt các yêu cầu của JD._", ""]
    else:
        lines += [
            f"Có **{len(suggestions)}** gợi ý, trong đó **{need_input}** gợi ý cần bạn bổ sung thông tin thật "
            "trước khi đưa vào CV (không dùng số liệu bịa).",
            "",
        ]
    for i, s in enumerate(suggestions, start=1):
        flag = " — CẦN THÔNG TIN TỪ BẠN" if s.needs_user_input else ""
        lines += [f"## {i}. [{PRIORITY_LABELS.get(s.priority, s.priority)}] {s.section}{flag}", ""]
        if s.issue:
            lines += [s.issue.strip(), ""]
        if s.before:
            lines += ["**Trước:**", *quote(s.before), ""]
        if s.after:
            lines += ["**Sau (đề xuất):**", *quote(s.after), ""]
        if s.needs_user_input and s.question_for_user:
            lines += [f"**Câu hỏi cho bạn:** {s.question_for_user}", ""]
    lines += warnings_section(cv_warnings, "Cảnh báo khi đọc CV")
    return join(lines)


# ---------- Công cụ bổ trợ ----------

def cover_letter_markdown(letter: CoverLetter, cv_warnings: list[str]) -> str:
    return join([
        "# Thư xin việc", "",
        f"_{letter.word_count} từ_", "",
        letter.letter.strip(), "",
        *warnings_section(letter.warnings, "Cần kiểm tra trước khi gửi"),
        *warnings_section(cv_warnings, "Cảnh báo khi đọc CV"),
    ])


def interview_markdown(questions: list[InterviewQuestion], cv_warnings: list[str]) -> str:
    lines = [f"# {len(questions)} câu hỏi phỏng vấn dự kiến", ""]
    for i, q in enumerate(questions, start=1):
        lines += [
            f"## {i}. {q.question.strip()}", "",
            f"- **Loại:** {QUESTION_CATEGORY.get(q.category, q.category)}",
            f"- **Vì sao hỏi:** {q.why_asked.strip()}",
            f"- **Gợi ý trả lời:** {q.answer_tips.strip()}",
            "",
        ]
    lines += warnings_section(cv_warnings, "Cảnh báo khi đọc CV")
    return join(lines)


def compare_jobs_markdown(jobs: list[JobComparison], cv_warnings: list[str]) -> str:
    ok = [j for j in jobs if j.error is None]
    failed = [j for j in jobs if j.error is not None]
    lines = ["# So sánh mức độ phù hợp của CV với các JD", ""]
    if ok:
        lines += ["| Hạng | JD | Vị trí | Điểm | Đánh giá | Kỹ năng bắt buộc còn thiếu |", "|---:|---:|---|---:|---|---|"]
        for rank, j in enumerate(ok, start=1):
            lines.append(
                f"| {rank} | #{j.index + 1} | {cell(j.job_title or '(chưa rõ)')} | {num(j.overall_score)} | "
                f"{cell(j.verdict)} | {cell(', '.join(j.missing_required) or 'không')} |"
            )
        lines.append("")
    if failed:
        lines += ["## JD không phân tích được", "", *[f"- JD #{j.index + 1}: {j.error}" for j in failed], ""]
    lines += warnings_section(cv_warnings, "Cảnh báo khi đọc CV")
    return join(lines)


def translation_markdown(result: TranslatedCV, target_language: str, cv_warnings: list[str]) -> str:
    name = "tiếng Anh" if target_language == "en" else "tiếng Việt"
    return join([
        f"# CV bản {name}", "",
        result.text.strip(), "",
        *warnings_section(result.warnings, "Cần kiểm tra"),
        *warnings_section(cv_warnings, "Cảnh báo khi đọc CV"),
    ])
