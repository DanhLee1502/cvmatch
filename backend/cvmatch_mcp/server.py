"""cvmatch_mcp — MCP server (SDK `mcp` v2, stdio) cho CVMatch.

Gọi trực tiếp các service trong `app` (không qua HTTP). Mọi tool chỉ đọc dữ liệu, không ghi/xoá gì;
các tool dùng AI gửi nội dung CV/JD tới Google Gemini hoặc Anthropic Claude (cần GEMINI_API_KEY hoặc ANTHROPIC_API_KEY trong backend/.env).
Không ghi gì ra stdout ngoài message của giao thức — log đi stderr.
"""

import asyncio
from pathlib import Path

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
from mcp_types import ToolAnnotations
from pydantic import ValidationError

from app.pipeline import analyze_pipeline
from app.schemas.ranking import MAX_CANDIDATES, MAX_TEXT_CHARS, CandidateInput, FailedCandidate, RankingReport
from app.services import career_tools, ranking
from app.services.llm.client import LLMError
from app.services.parsing import url_fetcher
from app.services.parsing.errors import ExtractionError
from app.services.suggestion import suggester

from cvmatch_mcp import SERVER_NAME, __version__
from cvmatch_mcp import formatting as fmt
from cvmatch_mcp.helpers import (
    ALLOWED_EXTENSIONS,
    read_cv_file,
    report_progress,
    resolve_cv,
    respond,
    service_errors,
    validation_message,
)
from cvmatch_mcp.inputs import (
    AnalyzeCVInput,
    CompareJobsInput,
    CoverLetterInput,
    DetailLevel,
    ExtractCVInput,
    FetchJDInput,
    InterviewQuestionsInput,
    RankCandidatesInput,
    SuggestImprovementsInput,
    TranslateCVInput,
)

EXTRACT_CONCURRENCY = 3

INSTRUCTIONS = """\
CVMatch: đánh giá mức độ phù hợp giữa CV và JD (tiếng Việt/tiếng Anh).
Typical flow: cvmatch_extract_cv (read a CV file) / cvmatch_fetch_jd (JD from a URL) -> cvmatch_analyze_cv
(score) -> cvmatch_suggest_improvements (rewrite suggestions). Extras: cover letter, interview questions,
compare one CV with 2-5 JDs, translate a CV. Recruiters: cvmatch_rank_candidates ranks up to 30 CV files
against one JD (personal data is redacted before scoring; results must be reviewed by a human).
File paths must be absolute local paths. Tools never modify files. AI-backed tools need GEMINI_API_KEY or ANTHROPIC_API_KEY
in backend/.env; never invent numbers or experience the user did not provide."""

class CVMatchServer(MCPServer):
    """MCPServer với thông báo lỗi tham số bằng tiếng Việt (mặc định của SDK là tiếng Anh, kèm chi tiết pydantic)."""

    async def call_tool(self, name, arguments, context=None):  # type: ignore[override]
        try:
            return await super().call_tool(name, arguments, context)
        except ToolError as e:
            cause = e.__cause__
            if isinstance(cause, ValidationError):
                raise ToolError(validation_message(name, cause)) from cause
            # Lỗi do tool chủ động báo (đã là tiếng Việt): bỏ tiền tố "Error executing tool ..." SDK gắn thêm
            if isinstance(cause, ToolError) and not isinstance(e, UnexpectedToolError):
                raise ToolError(str(cause)) from cause
            raise


mcp = CVMatchServer(SERVER_NAME, version=__version__, instructions=INSTRUCTIONS)


def _annotations(title: str) -> ToolAnnotations:
    """Mọi tool: chỉ đọc, không phá huỷ, gọi lại không gây thêm tác dụng phụ; có tương tác bên ngoài
    (Anthropic API hoặc trang web), nên openWorld=True."""
    return ToolAnnotations(
        title=title, read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True
    )


# ---------- 1. Trích xuất CV ----------

@mcp.tool(name="cvmatch_extract_cv", annotations=_annotations("Read CV file"), structured_output=False)
async def cvmatch_extract_cv(params: ExtractCVInput) -> str:
    """Extract plain text from a local CV file (PDF, DOCX, PNG, JPG, JPEG, WEBP) so it can be reviewed or reused.

    Text PDFs and DOCX are read locally; images and scanned/garbled PDFs are OCR'd with the configured AI (needs
    GEMINI_API_KEY or ANTHROPIC_API_KEY). Hidden text (white-on-white, tiny, off-page) is removed and reported as a warning.
    Does not modify the file.

    Args:
        params (ExtractCVInput):
            - file_path (str): absolute path, e.g. 'C:\\Users\\me\\cv.pdf' (max size = server's max_upload_mb, 10MB default)
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: markdown (source, method, page/char count, warnings, then the text) or JSON
        {"text": str, "method": "pdf_text"|"docx"|"ocr", "char_count": int, "page_count": int|null,
         "source": str, "title": null, "warnings": [str]}.

    Examples:
        - "Đọc CV ở D:\\CV\\an.pdf" -> file_path="D:\\CV\\an.pdf"
        - Don't use when you already have the CV text; pass cv_text to the other tools instead.

    Errors (returned as tool errors, Vietnamese): relative path, file not found, unsupported extension
    (.doc must be saved as .docx/PDF), file too large, password-protected PDF, >10 pages, missing API key for OCR.
    """
    with service_errors("đọc file CV"):
        result = await read_cv_file(params.file_path)
    return respond(params.response_format, result.model_dump(),
                   lambda: fmt.extraction_markdown(result, "Nội dung CV đã trích xuất"))


# ---------- 2. Lấy JD từ link ----------

@mcp.tool(name="cvmatch_fetch_jd", annotations=_annotations("Fetch job description from URL"), structured_output=False)
async def cvmatch_fetch_jd(params: FetchJDInput) -> str:
    """Download a public job-posting page and extract the job description text.

    Only public http(s) pages; private/internal IPs are blocked; login-walled sites (LinkedIn, Facebook)
    and JavaScript-only pages are not readable -> ask the user to paste the JD text instead. The result may
    contain unrelated page parts; trim if needed before analysis.

    Args:
        params (FetchJDInput):
            - url (str): e.g. 'https://itviec.com/it-jobs/backend-developer-...'
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: markdown (source URL, page title, warnings, JD text) or JSON
        {"text": str, "method": "web", "char_count": int, "source": str (final URL), "title": str|null, "warnings": [str]}.

    Errors: invalid/unreachable URL, HTTP 4xx/5xx, non-HTML content, page too large, content too short.
    """
    with service_errors("lấy JD từ link"):
        result = await url_fetcher.fetch_jd_from_url(params.url)
    return respond(params.response_format, result.model_dump(),
                   lambda: fmt.extraction_markdown(result, "Nội dung JD lấy từ link"))


# ---------- 3. Đánh giá CV ----------

@mcp.tool(name="cvmatch_analyze_cv", annotations=_annotations("Score CV against JD"), structured_output=False)
async def cvmatch_analyze_cv(params: AnalyzeCVInput) -> str:
    """Score how well a CV matches a job description (0-100) with evidence-backed requirement checks.

    The JD is structured by Claude; each requirement is judged met/partial/missing with VERBATIM quotes
    from the CV (quotes not found in the CV are downgraded). Score = weighted rubric of required skills,
    experience, nice-to-have, education, ATS keywords and presentation.

    Args:
        params (AnalyzeCVInput):
            - cv_text (str) OR cv_path (str, absolute path) — exactly one
            - jd_text (str): full JD text
            - detail ('concise' | 'full'): default 'concise' (~1/4 the size: score, per-criterion scores,
              missing/partial requirement names, warnings). Use 'full' only when you need evidence quotes.
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: concise markdown (score, verdict, summary, criterion scores, missing/partial requirements,
        experience fit, warnings) or full markdown (adds evidence quotes and notes per requirement);
        JSON concise: {"job_title", "overall_score", "verdict", "summary", "scores": {criterion: score},
        "requirements": [{"requirement", "category", "status"}], "experience_fit", "missing_keywords",
        "ats_warnings", "soft_skills", "cv_warnings"}; JSON full: {"analysis": {...all fields incl. evidence/note},
        "cv_warnings": [str]}.

    Examples:
        - "CV này hợp với JD kia bao nhiêu %?" -> cv_path=..., jd_text=...
        - Use cvmatch_suggest_improvements instead when the user wants concrete edits.

    Errors: both/neither of cv_text and cv_path, JD without job requirements, missing AI API key.
    """
    with service_errors("phân tích CV"):
        cv_text, cv_warnings = await resolve_cv(params.cv_text, params.cv_path)
        analysis = await analyze_pipeline.run_analysis(cv_text, params.jd_text)
    concise = params.detail == DetailLevel.CONCISE
    payload = (fmt.analysis_concise_dict(analysis, cv_warnings) if concise
               else {"analysis": analysis, "cv_warnings": cv_warnings})
    return respond(params.response_format, payload,
                   lambda: fmt.analysis_markdown(analysis, cv_warnings, concise=concise))


# ---------- 4. Gợi ý chỉnh sửa ----------

@mcp.tool(name="cvmatch_suggest_improvements", annotations=_annotations("Suggest CV improvements"),
          structured_output=False)
async def cvmatch_suggest_improvements(params: SuggestImprovementsInput, ctx: Context) -> str:
    """Analyse the CV against the JD, then propose concrete before/after edits to the CV.

    Anti-fabrication rules: 'before' is always a verbatim CV line; numbers in 'after' that are not in the
    CV are masked as [?] and such suggestions are flagged needs_user_input with a question to the user.
    Never fill those gaps yourself — ask the user for the real figures.

    Args:
        params (SuggestImprovementsInput):
            - cv_text (str) OR cv_path (str, absolute path) — exactly one
            - jd_text (str): full JD text
            - detail ('concise' | 'full'): default 'concise' (one line per suggestion: priority, section,
              proposed text, needs-real-data flag). Use 'full' for the original line, reason and question.
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: markdown (score line, then up to 12 suggestions by priority; full adds Trước/Sau quotes and
        "CẦN THÔNG TIN TỪ BẠN" questions) or JSON (concise: "analysis" reduced like cvmatch_analyze_cv concise)
        {"analysis": {...same as cvmatch_analyze_cv...}, "suggestions": [{"section", "issue", "before",
        "after", "priority": "high"|"medium"|"low", "needs_user_input": bool, "question_for_user"}],
        "cv_warnings": [str]}.

    Errors: same as cvmatch_analyze_cv. Makes 3 AI calls (slower than analyze).
    """
    with service_errors("tạo gợi ý chỉnh sửa CV"):
        await report_progress(ctx, 0, 3, "Đang đọc CV")
        cv_text, cv_warnings = await resolve_cv(params.cv_text, params.cv_path)
        await report_progress(ctx, 1, 3, "Đang chấm điểm CV so với JD")
        analysis = await analyze_pipeline.run_analysis(cv_text, params.jd_text)
        await report_progress(ctx, 2, 3, "Đang tạo gợi ý chỉnh sửa")
        suggestions = await suggester.suggest(cv_text, analysis)
        await report_progress(ctx, 3, 3, "Xong")
    concise = params.detail == DetailLevel.CONCISE
    payload = {"analysis": fmt.analysis_concise_dict(analysis, []) if concise else analysis,
               "suggestions": suggestions, "cv_warnings": cv_warnings}
    return respond(params.response_format, payload,
                   lambda: fmt.suggestions_markdown(analysis, suggestions, cv_warnings, concise=concise))


# ---------- 5. Thư xin việc ----------

@mcp.tool(name="cvmatch_write_cover_letter", annotations=_annotations("Write cover letter"), structured_output=False)
async def cvmatch_write_cover_letter(params: CoverLetterInput) -> str:
    """Write a 250-400 word cover letter from the CV and JD without inventing facts.

    Numbers in the letter that appear in neither the CV nor the JD, [placeholders] and length issues are
    reported as warnings — show them to the user before they send the letter.

    Args:
        params (CoverLetterInput):
            - cv_text (str) OR cv_path (str, absolute path) — exactly one
            - jd_text (str)
            - language ('vi' | 'en'): default 'vi'
            - tone ('professional' | 'friendly' | 'concise'): default 'professional'
            - company_name (str, optional)
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: markdown (letter + warnings) or JSON {"letter": str, "word_count": int, "warnings": [str], "cv_warnings": [str]}.
    """
    with service_errors("viết thư xin việc"):
        cv_text, cv_warnings = await resolve_cv(params.cv_text, params.cv_path)
        letter = await career_tools.write_cover_letter(
            cv_text, params.jd_text, language=params.language, tone=params.tone, company_name=params.company_name
        )
    return respond(params.response_format, {**letter.model_dump(), "cv_warnings": cv_warnings},
                   lambda: fmt.cover_letter_markdown(letter, cv_warnings))


# ---------- 6. Câu hỏi phỏng vấn ----------

@mcp.tool(name="cvmatch_generate_interview_questions", annotations=_annotations("Generate interview questions"),
          structured_output=False)
async def cvmatch_generate_interview_questions(params: InterviewQuestionsInput) -> str:
    """Generate likely interview questions for a JD, with why each is asked and answer tips.

    With a CV (optional), tips draw on the candidate's real experience and 'gap' questions probe what the
    CV lacks. Questions are in Vietnamese unless the JD is in English.

    Args:
        params (InterviewQuestionsInput):
            - jd_text (str): required
            - cv_text (str) OR cv_path (str) — optional, at most one
            - count (int): 3-20, default 10
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: markdown (numbered questions with category, reason, tips) or JSON
        {"questions": [{"question", "category": "technical"|"behavioral"|"situational"|"gap", "why_asked",
        "answer_tips"}], "cv_warnings": [str]}.
    """
    with service_errors("tạo câu hỏi phỏng vấn"):
        cv_text, cv_warnings = (None, [])
        if params.cv_text or params.cv_path:
            cv_text, cv_warnings = await resolve_cv(params.cv_text, params.cv_path)
        questions = await career_tools.generate_interview_questions(params.jd_text, cv_text, params.count)
    return respond(params.response_format, {"questions": questions, "cv_warnings": cv_warnings},
                   lambda: fmt.interview_markdown(questions, cv_warnings))


# ---------- 7. So sánh nhiều JD ----------

@mcp.tool(name="cvmatch_compare_jobs", annotations=_annotations("Compare one CV against several JDs"),
          structured_output=False)
async def cvmatch_compare_jobs(params: CompareJobsInput, ctx: Context) -> str:
    """Score one CV against 2-5 job descriptions and rank the jobs by fit (best first).

    Each JD runs the full analysis (2 AI calls per JD, up to 3 in parallel). A JD that fails is listed
    separately instead of failing the whole comparison.

    Args:
        params (CompareJobsInput):
            - cv_text (str) OR cv_path (str, absolute path) — exactly one
            - jd_texts (list[str]): 2-5 JD texts; '#n' in the output refers to the n-th JD (1-based)
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: markdown table (rank, JD #, title, score, verdict, missing required skills) or JSON
        {"jobs": [{"index": int (0-based), "job_title", "overall_score", "verdict", "missing_required", "error"}],
         "cv_warnings": [str]} sorted by score, failed JDs last.
    """
    with service_errors("so sánh các JD"):
        await report_progress(ctx, 0, 2, "Đang đọc CV")
        cv_text, cv_warnings = await resolve_cv(params.cv_text, params.cv_path)
        await report_progress(ctx, 1, 2, f"Đang chấm CV với {len(params.jd_texts)} JD")
        jobs = await career_tools.compare_jobs(cv_text, params.jd_texts)
        await report_progress(ctx, 2, 2, "Xong")
    return respond(params.response_format, {"jobs": jobs, "cv_warnings": cv_warnings},
                   lambda: fmt.compare_jobs_markdown(jobs, cv_warnings))


# ---------- 8. Dịch CV ----------

@mcp.tool(name="cvmatch_translate_cv", annotations=_annotations("Translate CV"), structured_output=False)
async def cvmatch_translate_cv(params: TranslateCVInput) -> str:
    """Translate a CV between Vietnamese and English, keeping every fact and number unchanged.

    Numbers that disappear or appear during translation are reported as warnings.

    Args:
        params (TranslateCVInput):
            - cv_text (str) OR cv_path (str, absolute path) — exactly one
            - target_language ('en' | 'vi')
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: markdown (translated CV + warnings) or JSON {"text": str, "warnings": [str], "cv_warnings": [str]}.
    """
    with service_errors("dịch CV"):
        cv_text, cv_warnings = await resolve_cv(params.cv_text, params.cv_path)
        translated = await career_tools.translate_cv(cv_text, params.target_language)
    return respond(params.response_format, {**translated.model_dump(), "cv_warnings": cv_warnings},
                   lambda: fmt.translation_markdown(translated, params.target_language, cv_warnings))


# ---------- 9. Xếp hạng ứng viên ----------

def _list_cv_folder(raw_folder: str) -> list[str]:
    folder = Path(raw_folder.strip().strip('"')).expanduser()
    if not folder.is_absolute():
        raise ToolError(f"'{raw_folder}' không phải đường dẫn tuyệt đối. Hãy truyền đường dẫn đầy đủ tới thư mục CV.")
    if not folder.is_dir():
        raise ToolError(f"Không tìm thấy thư mục '{folder}'.")
    files = sorted(
        (p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS),
        key=lambda p: p.name.lower(),
    )
    if not files:
        raise ToolError(f"Thư mục '{folder}' không có file CV nào ({', '.join(ALLOWED_EXTENSIONS)}).")
    if len(files) > MAX_CANDIDATES:
        raise ToolError(
            f"Thư mục có {len(files)} file CV, vượt giới hạn {MAX_CANDIDATES} CV mỗi lần. "
            "Hãy chia thành nhiều thư mục nhỏ hoặc truyền cv_paths."
        )
    return [str(p) for p in files]


def _unique_labels(paths: list[str]) -> list[str]:
    """Nhãn ứng viên = tên file; trùng tên thì thêm số thứ tự."""
    labels: list[str] = []
    for raw in paths:
        name = Path(raw).name or raw
        label, n = name, 2
        while label in labels:
            label, n = f"{name} ({n})", n + 1
        labels.append(label)
    return labels


@mcp.tool(name="cvmatch_rank_candidates", annotations=_annotations("Rank candidate CVs for a JD"),
          structured_output=False)
async def cvmatch_rank_candidates(params: RankCandidatesInput, ctx: Context) -> str:
    """For recruiters: rank up to 30 CV files against one job description.

    Each CV is extracted (files that cannot be read are listed under failures, not fatal), personal data
    (contacts, birth date, gender, marital status, hometown) is redacted BEFORE scoring, then every CV is
    scored with the same rubric. The ranking is decision support only — a human must review it before any
    hiring decision. Progress notifications are sent while files are processed.

    Args:
        params (RankCandidatesInput):
            - jd_text (str): full JD text
            - cv_paths (list[str]): 1-30 absolute file paths  — OR —
            - cv_folder (str): absolute folder path (non-recursive, .pdf/.docx/.png/.jpg/.jpeg/.webp, max 30 files)
            - detail ('concise' | 'full'): default 'concise' (one line per candidate: rank, file, score, verdict,
              required coverage, missing skills). Use 'full' for summaries and strengths per candidate.
            - response_format ('markdown' | 'json'): default 'markdown'

    Returns:
        str: markdown report in Vietnamese (concise: disclaimer + one line per candidate + failed files;
        full: ranking table + per-candidate details) or JSON (concise drops "summary" and "strengths") {"job_title": str, "total": int, "ranked": [{"rank", "label" (file name), "overall_score",
        "verdict", "required_coverage" (e.g. '4/5'), "missing_required", "strengths", "summary"}],
        "failed": [{"label", "error"}]}.

    Errors: both/neither of cv_paths and cv_folder, folder missing/empty/too many files, JD without
    requirements, missing AI API key.
    """
    with service_errors("xếp hạng ứng viên"):
        paths = params.cv_paths or _list_cv_folder(params.cv_folder or "")
        labels = _unique_labels(paths)
        total_steps = len(paths) + 1
        done = 0
        sem = asyncio.Semaphore(EXTRACT_CONCURRENCY)

        async def extract(label: str, path: str) -> CandidateInput | FailedCandidate:
            nonlocal done
            try:
                async with sem:  # ảnh/PDF scan cần OCR qua AI
                    result = await read_cv_file(path)
                return CandidateInput(label=label, cv_text=result.text[:MAX_TEXT_CHARS])
            except ToolError as e:
                return FailedCandidate(label=label, error=str(e))
            except (ExtractionError, LLMError) as e:
                return FailedCandidate(label=label, error=e.message)
            finally:
                done += 1
                await report_progress(ctx, done, total_steps, f"Đã đọc {done}/{len(paths)} CV")

        await report_progress(ctx, 0, total_steps, f"Đang đọc {len(paths)} CV")
        outcomes = await asyncio.gather(*(extract(lb, p) for lb, p in zip(labels, paths)))
        candidates = [o for o in outcomes if isinstance(o, CandidateInput)]
        failed = [o for o in outcomes if isinstance(o, FailedCandidate)]

        if candidates:
            await report_progress(ctx, len(paths), total_steps, f"Đang chấm điểm {len(candidates)} CV")
            report = await ranking.rank_candidates(params.jd_text, candidates, prefailed=failed)
        else:  # không CV nào đọc được — không gọi AI
            report = RankingReport(total=len(paths), failed=failed)
        await report_progress(ctx, total_steps, total_steps, "Xong")

    concise = params.detail == DetailLevel.CONCISE
    payload = report.model_dump(exclude={"ranked": {"__all__": {"summary", "strengths"}}} if concise else None)
    return respond(params.response_format, payload,
                   lambda: ranking.render_ranking_markdown(report, concise=concise))


def main() -> None:
    """Chạy server qua stdio (mặc định của MCPServer.run)."""
    mcp.run()
