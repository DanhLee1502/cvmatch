"""Test cvmatch_mcp (MCP server, SDK v2) với LLM giả — không gọi Anthropic API thật.

- In-memory: `mcp.client.Client(mcp)` kết nối thẳng tới server trong cùng process.
- Smoke test: chạy `python -m cvmatch_mcp` thành subprocess qua stdio (client của SDK + kiểm tra stdout thô).
"""

import asyncio
import io
import json
import queue
import re
import subprocess
import sys
import threading
from pathlib import Path

import docx
import pymupdf as fitz
import pytest
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

from app.core.config import settings
from app.schemas.analysis import AssessmentOutput, RequirementJudgement
from app.schemas.career import (
    CoverLetterOutput,
    InterviewQuestion,
    InterviewQuestionsOutput,
    TranslationOutput,
)
from app.schemas.jd import StructuredJD
from app.schemas.suggestion import SuggestionDraft, SuggestionOutput
from app.services.llm import client as llm
from cvmatch_mcp.server import mcp

BACKEND_DIR = Path(__file__).resolve().parents[1]

EXPECTED_TOOLS = {
    "cvmatch_extract_cv",
    "cvmatch_fetch_jd",
    "cvmatch_analyze_cv",
    "cvmatch_suggest_improvements",
    "cvmatch_write_cover_letter",
    "cvmatch_generate_interview_questions",
    "cvmatch_compare_jobs",
    "cvmatch_translate_cv",
    "cvmatch_rank_candidates",
}

JD_TEXT = "Tuyển Backend Developer Python. Yêu cầu Python, PostgreSQL, Docker. Ưu tiên Kubernetes."

JD = StructuredJD(
    title="Backend Developer (Python)",
    level="mid",
    domain="Fintech",
    min_years_experience=2,
    required_skills=["Python", "PostgreSQL", "Docker"],
    nice_to_have_skills=["Kubernetes"],
    responsibilities=["API"],
    education_requirements=["Đại học"],
    keywords=["Python", "PostgreSQL", "Docker", "Kubernetes"],
)

CV_TEXT = """Nguyễn Văn An — Backend Developer
Email: an.nguyen@example.com | Điện thoại: 0912 345 678
KINH NGHIỆM
- Xây dựng API thanh toán bằng Python phục vụ 1 triệu người dùng
- Tối ưu PostgreSQL, giảm 40% thời gian phản hồi
- Đóng gói dịch vụ bằng Docker cho nhóm phát triển
HỌC VẤN
Đại học Bách khoa Hà Nội"""

CV_WEAK = """Phạm Minh Dũng — Frontend Developer
- Thiết kế giao diện web bằng ReactJS cho nhiều khách hàng
- Phối hợp với đội thiết kế để hoàn thiện sản phẩm
Đại học Quốc gia"""


# ---------- LLM giả ----------

def _block(tag: str, user: str) -> str:
    return re.search(rf"<{tag}>\n(.*?)\n</{tag}>", user, re.S).group(1)


class LLMCalls(list):
    """Danh sách schema đã gọi; `cv_texts` = CV thực sự gửi cho LLM ở bước đánh giá."""

    def __init__(self):
        super().__init__()
        self.cv_texts: list[str] = []


@pytest.fixture
def fake_llm(monkeypatch):
    """JD → JD cố định; đánh giá → 'met' nếu yêu cầu xuất hiện trong CV; các schema khác → kết quả mẫu."""
    calls = LLMCalls()

    async def fake_complete_json(*, system, user, schema, **kwargs):
        calls.append(schema)
        if schema is StructuredJD:
            return JD.model_copy(deep=True)
        if schema is AssessmentOutput:
            cv = _block("cv", user)
            calls.cv_texts.append(cv)
            reqs = json.loads(_block("requirements", user))
            judgements = []
            for req in reqs:
                line = next((ln for ln in cv.split("\n") if req["requirement"].lower() in ln.lower()), None)
                judgements.append(RequirementJudgement(
                    id=req["id"], status="met" if line else "missing",
                    evidence=[line.lstrip("- ")] if line else [], note="",
                ))
            return AssessmentOutput(judgements=judgements, relevant_years=3, cv_level="mid",
                                    summary="Ứng viên khá phù hợp.")
        if schema is SuggestionOutput:
            return SuggestionOutput(suggestions=[
                SuggestionDraft(
                    kind="rewrite_bullet", section="Kinh nghiệm",
                    issue="Bạn nên nêu kết quả cụ thể.",
                    before="Đóng gói dịch vụ bằng Docker cho nhóm phát triển",
                    after="Đóng gói 15 dịch vụ bằng Docker, rút ngắn thời gian triển khai",
                    priority="high", needs_user_input=False, question_for_user=None,
                ),
                SuggestionDraft(
                    kind="missing_requirement", section="Kỹ năng",
                    issue="JD ưu tiên Kubernetes — nếu bạn có kinh nghiệm thật, hãy bổ sung.",
                    before=None, after=None, priority="low", needs_user_input=False, question_for_user=None,
                ),
            ])
        if schema is CoverLetterOutput:
            return CoverLetterOutput(letter="Kính gửi Quý công ty,\n\nTôi là Nguyễn Văn An. " + "Python " * 260)
        if schema is InterviewQuestionsOutput:
            return InterviewQuestionsOutput(questions=[
                InterviewQuestion(question=f"Câu hỏi {i}?", category="technical", why_asked="Kiểm tra kiến thức.",
                                  answer_tips="Nêu ví dụ thật.") for i in range(5)
            ])
        if schema is TranslationOutput:
            return TranslationOutput(text=_block("cv", user).replace("KINH NGHIỆM", "EXPERIENCE"))
        raise AssertionError(f"Unexpected schema {schema}")

    monkeypatch.setattr(llm, "complete_json", fake_complete_json)
    return calls


@pytest.fixture
def no_credentials(monkeypatch):
    """SDK Anthropic thật nhưng không có credential nào — báo lỗi trước khi gửi request."""
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(settings, "anthropic_api_key", "")
    monkeypatch.setattr(llm, "_client", None)
    yield
    llm._client = None


# ---------- Tiện ích ----------

def make_docx(*paragraphs: str) -> bytes:
    d = docx.Document()
    for p in paragraphs:
        d.add_paragraph(p)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 60
    for line in text.splitlines():
        page.insert_text((40, y), line, fontsize=10)
        y += 16
    return doc.tobytes()


async def _call(name: str, args: dict, **kwargs):
    async with Client(mcp) as client:
        return await client.call_tool(name, {"params": args}, **kwargs)


def call(name: str, args: dict, **kwargs):
    return asyncio.run(_call(name, args, **kwargs))


def text_of(result) -> str:
    return "\n".join(c.text for c in result.content if c.type == "text")


# ---------- Danh sách tool ----------

def test_list_tools_names_annotations_and_schemas():
    async def go():
        async with Client(mcp) as client:
            return (await client.list_tools()).tools

    tools = {t.name: t for t in asyncio.run(go())}
    assert set(tools) == EXPECTED_TOOLS
    for t in tools.values():
        a = t.annotations
        assert a.title
        assert a.read_only_hint is True and a.destructive_hint is False
        assert a.idempotent_hint is True and a.open_world_hint is True
        assert t.description and len(t.description) > 100
        params = t.input_schema["properties"]["params"]
        model = t.input_schema["$defs"][params["$ref"].split("/")[-1]]
        assert model["additionalProperties"] is False
        props = model["properties"]
        assert all(p.get("description") for p in props.values()), t.name
        if t.name not in ("cvmatch_rank_candidates",):
            assert props["response_format"]["default"] == "markdown"

    analyze = tools["cvmatch_analyze_cv"].input_schema["$defs"]["AnalyzeCVInput"]
    assert set(analyze["properties"]) == {"cv_text", "cv_path", "jd_text", "detail", "response_format"}
    assert analyze["required"] == ["jd_text"]
    assert analyze["properties"]["detail"]["default"] == "concise"
    rank = tools["cvmatch_rank_candidates"].input_schema["$defs"]["RankCandidatesInput"]["properties"]
    assert rank["cv_paths"]["anyOf"][0]["maxItems"] == 30
    compare = tools["cvmatch_compare_jobs"].input_schema["$defs"]["CompareJobsInput"]["properties"]
    assert (compare["jd_texts"]["minItems"], compare["jd_texts"]["maxItems"]) == (2, 5)


# ---------- Phân tích ----------

def test_analyze_markdown_full(fake_llm):
    r = call("cvmatch_analyze_cv", {"cv_text": CV_TEXT, "jd_text": JD_TEXT, "detail": "full"})
    assert not r.is_error, text_of(r)
    md = text_of(r)
    assert md.startswith("# Kết quả đánh giá CV so với JD")
    assert "Backend Developer (Python)" in md and "Điểm phù hợp" in md
    assert "Kubernetes" in md and "Còn thiếu" in md and "Bằng chứng" in md
    assert fake_llm == [StructuredJD, AssessmentOutput]


def test_analyze_concise_is_default_and_shorter(fake_llm):
    concise = text_of(call("cvmatch_analyze_cv", {"cv_text": CV_TEXT, "jd_text": JD_TEXT}))
    full = text_of(call("cvmatch_analyze_cv", {"cv_text": CV_TEXT, "jd_text": JD_TEXT, "detail": "full"}))
    assert concise.startswith("# Đánh giá CV so với JD (rút gọn)")
    assert "Điểm phù hợp" in concise and "**Còn thiếu:** Kubernetes" in concise
    assert "Bằng chứng" not in concise and 'detail: "full"' in concise
    assert len(concise) < len(full) * 0.7

    data = json.loads(text_of(call("cvmatch_analyze_cv", {"cv_text": CV_TEXT, "jd_text": JD_TEXT,
                                                           "response_format": "json"})))
    assert {"overall_score", "scores", "requirements", "verdict"} <= set(data)
    assert all(set(r) == {"requirement", "category", "status"} for r in data["requirements"])  # không có bằng chứng


def test_analyze_json_from_docx_path(fake_llm, tmp_path):
    cv_file = tmp_path / "an.docx"
    cv_file.write_bytes(make_docx(*CV_TEXT.splitlines()))
    r = call("cvmatch_analyze_cv", {"cv_path": str(cv_file), "jd_text": JD_TEXT, "response_format": "json",
                                    "detail": "full"})
    assert not r.is_error, text_of(r)
    data = json.loads(text_of(r))
    status = {x["requirement"]: x["status"] for x in data["analysis"]["requirements"]}
    assert status["Python"] == "met" and status["Kubernetes"] == "missing"
    assert 0 < data["analysis"]["overall_score"] <= 100
    assert data["cv_warnings"] == []


def test_analyze_rejects_both_cv_text_and_cv_path(fake_llm):
    r = call("cvmatch_analyze_cv", {"cv_text": CV_TEXT, "cv_path": "C:\\cv.pdf", "jd_text": JD_TEXT})
    assert r.is_error
    assert "Chỉ truyền một trong hai: cv_text hoặc cv_path" in text_of(r)
    assert fake_llm == []


def test_validation_errors_are_vietnamese_and_hide_values(fake_llm):
    r = call("cvmatch_extract_cv", {"cv_path": "C:\\bi_mat\\nguyen_van_a.pdf"})  # sai tên tham số
    msg = text_of(r)
    assert r.is_error and msg.startswith("Tham số gọi cvmatch_extract_cv không hợp lệ")
    assert "file_path: thiếu tham số bắt buộc" in msg and "cv_path: tham số không tồn tại" in msg
    assert "nguyen_van_a" not in msg and "validation error" not in msg.lower()

    r = call("cvmatch_generate_interview_questions", {"jd_text": JD_TEXT, "count": 50})
    assert r.is_error and "count: phải nhỏ hơn hoặc bằng 20" in text_of(r)
    r = call("cvmatch_translate_cv", {"cv_text": CV_TEXT, "target_language": "fr"})
    assert r.is_error and "target_language: giá trị không hợp lệ" in text_of(r)
    r = call("cvmatch_compare_jobs", {"cv_text": CV_TEXT, "jd_texts": [JD_TEXT]})
    assert r.is_error and "jd_texts: cần ít nhất 2 phần tử" in text_of(r)
    assert fake_llm == []


def test_analyze_requires_a_cv(fake_llm):
    r = call("cvmatch_analyze_cv", {"jd_text": JD_TEXT})
    assert r.is_error and "cv_text" in text_of(r)


def test_missing_file_path_is_a_clean_tool_error(fake_llm, tmp_path):
    missing = tmp_path / "khong_co.pdf"
    r = call("cvmatch_analyze_cv", {"cv_path": str(missing), "jd_text": JD_TEXT})
    assert r.is_error
    assert text_of(r).startswith("Không tìm thấy file")  # không còn tiền tố tiếng Anh của SDK
    assert fake_llm == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [("relative.pdf", "không phải đường dẫn tuyệt đối"), ("cv.doc", "không được hỗ trợ"), ("dir", "không phải là file")],
)
def test_extract_cv_path_validation(tmp_path, name, expected):
    target = tmp_path / name
    if name == "cv.doc":
        target.write_bytes(b"old word file")
    elif name == "dir":
        target.mkdir()
    path = name if name == "relative.pdf" else str(target)
    r = call("cvmatch_extract_cv", {"file_path": path})
    assert r.is_error and expected in text_of(r)


def test_extract_cv_rejects_oversized_file(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 0)
    f = tmp_path / "cv.pdf"
    f.write_bytes(make_pdf(CV_TEXT))
    r = call("cvmatch_extract_cv", {"file_path": str(f)})
    assert r.is_error and "vượt giới hạn" in text_of(r)


def test_extract_cv_pdf_markdown_and_json(tmp_path):
    f = tmp_path / "cv.pdf"
    f.write_bytes(make_pdf("John Smith - Backend Developer\n" + "Python, FastAPI, PostgreSQL, Docker. " * 4))
    md = text_of(call("cvmatch_extract_cv", {"file_path": str(f)}))
    assert "# Nội dung CV đã trích xuất" in md and "John Smith" in md and "đọc text từ PDF" in md
    data = json.loads(text_of(call("cvmatch_extract_cv", {"file_path": str(f), "response_format": "json"})))
    assert data["method"] == "pdf_text" and data["page_count"] == 1 and data["source"] == str(f)


def test_fetch_jd_rejects_non_http_url():
    r = call("cvmatch_fetch_jd", {"url": "file:///C:/secret.txt"})
    assert r.is_error


def test_no_api_key_surfaces_as_tool_error(no_credentials):
    r = call("cvmatch_analyze_cv", {"cv_text": CV_TEXT, "jd_text": JD_TEXT})
    assert r.is_error
    assert "ANTHROPIC_API_KEY" in text_of(r)


def test_unexpected_exception_becomes_tool_error(monkeypatch):
    from app.pipeline import analyze_pipeline

    async def boom(cv_text, jd_text):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(analyze_pipeline, "run_analysis", boom)
    r = call("cvmatch_analyze_cv", {"cv_text": CV_TEXT, "jd_text": JD_TEXT})
    assert r.is_error
    assert "RuntimeError" in text_of(r) and "secret internal detail" not in text_of(r)


# ---------- Gợi ý ----------

def test_suggest_flags_suggestions_needing_user_input(fake_llm):
    progress: list[tuple] = []

    async def on_progress(p, total, message):
        progress.append((p, total, message))

    r = call("cvmatch_suggest_improvements", {"cv_text": CV_TEXT, "jd_text": JD_TEXT, "detail": "full"},
             progress_callback=on_progress)
    assert not r.is_error, text_of(r)
    md = text_of(r)
    assert "# Gợi ý chỉnh sửa CV" in md
    assert "**Trước:**" in md and "**Sau (đề xuất):**" in md
    assert "CẦN THÔNG TIN TỪ BẠN" in md and "**Câu hỏi cho bạn:**" in md
    assert "[?]" in md and "15 dịch vụ" not in md  # số liệu bịa bị che
    assert fake_llm == [StructuredJD, AssessmentOutput, SuggestionOutput]

    concise = text_of(call("cvmatch_suggest_improvements", {"cv_text": CV_TEXT, "jd_text": JD_TEXT}))
    assert concise.startswith("# Gợi ý chỉnh sửa CV (rút gọn)")
    assert "⟨cần thông tin thật⟩" in concise and "[?]" in concise and "**Trước:**" not in concise

    data = json.loads(text_of(call("cvmatch_suggest_improvements",
                                   {"cv_text": CV_TEXT, "jd_text": JD_TEXT, "response_format": "json",
                                    "detail": "full"})))
    first = data["suggestions"][0]
    assert first["needs_user_input"] is True and first["before"]
    assert data["analysis"]["job_title"] == "Backend Developer (Python)"


# ---------- Công cụ bổ trợ ----------

def test_career_tools(fake_llm):
    letter = call("cvmatch_write_cover_letter", {"cv_text": CV_TEXT, "jd_text": JD_TEXT, "company_name": "ABC"})
    assert not letter.is_error and "# Thư xin việc" in text_of(letter)

    qs = json.loads(text_of(call("cvmatch_generate_interview_questions",
                                 {"jd_text": JD_TEXT, "count": 5, "response_format": "json"})))
    assert len(qs["questions"]) == 5

    cmp = text_of(call("cvmatch_compare_jobs", {"cv_text": CV_TEXT, "jd_texts": [JD_TEXT, JD_TEXT + " Senior"]}))
    assert "| 1 | #1 |" in cmp and "| 2 | #2 |" in cmp

    tr = text_of(call("cvmatch_translate_cv", {"cv_text": CV_TEXT, "target_language": "en"}))
    assert "# CV bản tiếng Anh" in tr and "EXPERIENCE" in tr


def test_compare_jobs_requires_two_jds(fake_llm):
    r = call("cvmatch_compare_jobs", {"cv_text": CV_TEXT, "jd_texts": [JD_TEXT]})
    assert r.is_error


# ---------- Xếp hạng ----------

def test_rank_candidates_from_folder(fake_llm, tmp_path):
    (tmp_path / "an.docx").write_bytes(make_docx(*CV_TEXT.splitlines()))
    (tmp_path / "dung.docx").write_bytes(make_docx(*CV_WEAK.splitlines()))
    (tmp_path / "hong.docx").write_bytes(b"not really a docx")  # trích xuất lỗi → prefailed
    (tmp_path / "notes.txt").write_text("bỏ qua", encoding="utf-8")  # sai đuôi → không tính
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "nested.docx").write_bytes(make_docx(*CV_TEXT.splitlines()))  # không đệ quy

    progress: list[tuple] = []

    async def on_progress(p, total, message):
        progress.append((p, total, message))

    r = call("cvmatch_rank_candidates", {"jd_text": JD_TEXT, "cv_folder": str(tmp_path), "detail": "full"},
             progress_callback=on_progress)
    assert not r.is_error, text_of(r)
    md = text_of(r)
    assert md.startswith("# Báo cáo xếp hạng ứng viên — Backend Developer (Python)")
    assert "Tổng số CV: **3**" in md
    assert md.index("an.docx") < md.index("dung.docx")
    assert "## CV không xử lý được" in md and "hong.docx" in md
    assert "nested.docx" not in md and "notes.txt" not in md
    assert "người tuyển dụng xem xét lại" in md
    assert progress and progress[-1][0] == progress[-1][1]

    concise = text_of(call("cvmatch_rank_candidates", {"jd_text": JD_TEXT, "cv_folder": str(tmp_path)}))
    assert concise.startswith("# Xếp hạng ứng viên — Backend Developer (Python) (rút gọn)")
    assert "1. an.docx" in concise and "hong.docx" in concise and "người tuyển dụng cần xem lại" in concise
    assert len(concise) < len(md)


def test_rank_candidates_paths_json_with_missing_file(fake_llm, tmp_path):
    good = tmp_path / "an.docx"
    good.write_bytes(make_docx(*CV_TEXT.splitlines()))
    r = call("cvmatch_rank_candidates", {
        "jd_text": JD_TEXT, "cv_paths": [str(good), str(tmp_path / "missing.pdf")], "response_format": "json",
    })
    data = json.loads(text_of(r))
    assert data["total"] == 2
    assert [c["label"] for c in data["ranked"]] == ["an.docx"]
    assert data["failed"][0]["label"] == "missing.pdf" and "Không tìm thấy file" in data["failed"][0]["error"]
    # thông tin cá nhân bị che trước khi gửi cho AI
    assert len(fake_llm.cv_texts) == 1 and "Xây dựng API thanh toán" in fake_llm.cv_texts[0]
    assert "an.nguyen@example.com" not in fake_llm.cv_texts[0] and "0912 345 678" not in fake_llm.cv_texts[0]


def test_rank_candidates_input_errors(fake_llm, tmp_path):
    both = call("cvmatch_rank_candidates", {"jd_text": JD_TEXT, "cv_paths": ["C:\\a.pdf"], "cv_folder": str(tmp_path)})
    assert both.is_error and "Chỉ truyền một trong hai: cv_paths hoặc cv_folder" in text_of(both)
    empty = call("cvmatch_rank_candidates", {"jd_text": JD_TEXT, "cv_folder": str(tmp_path)})
    assert empty.is_error and "không có file CV" in text_of(empty)
    for i in range(31):
        (tmp_path / f"cv{i:02}.pdf").write_bytes(b"%PDF")
    too_many = call("cvmatch_rank_candidates", {"jd_text": JD_TEXT, "cv_folder": str(tmp_path)})
    assert too_many.is_error and "vượt giới hạn 30" in text_of(too_many)
    assert fake_llm == []


def test_rank_candidates_all_files_fail_without_calling_llm(fake_llm, tmp_path):
    bad = tmp_path / "bad.docx"
    bad.write_bytes(b"garbage")
    r = call("cvmatch_rank_candidates", {"jd_text": JD_TEXT, "cv_paths": [str(bad)]})
    assert not r.is_error
    assert "Không xử lý được: 1" in text_of(r)
    assert fake_llm == []


# ---------- Smoke test: subprocess qua stdio ----------

def _server_params() -> StdioServerParameters:
    return StdioServerParameters(command=sys.executable, args=["-m", "cvmatch_mcp"], cwd=str(BACKEND_DIR))


def test_stdio_smoke_with_sdk_client(tmp_path):
    cv_file = tmp_path / "an.docx"
    cv_file.write_bytes(make_docx(*CV_TEXT.splitlines()))
    stray: list[Exception] = []

    async def on_message(message):
        if isinstance(message, Exception):  # dòng stdout không phải JSON-RPC
            stray.append(message)

    async def go():
        async with Client(_server_params(), message_handler=on_message, read_timeout_seconds=60) as client:
            tools = (await client.list_tools()).tools
            result = await client.call_tool("cvmatch_extract_cv", {"params": {"file_path": str(cv_file)}})
            return client.server_info, tools, result

    info, tools, result = asyncio.run(go())
    assert {t.name for t in tools} == EXPECTED_TOOLS
    assert not result.is_error, text_of(result)
    assert "Nguyễn Văn An" in text_of(result) and "đọc file DOCX" in text_of(result)
    assert stray == []
    if info is not None:
        assert info.name == "cvmatch_mcp"


def test_stdio_stdout_contains_only_jsonrpc(tmp_path):
    """Kiểm tra thô: mọi dòng server ghi ra stdout đều là message JSON-RPC (log phải đi stderr)."""
    cv_file = tmp_path / "cv.pdf"
    cv_file.write_bytes(make_pdf("John Smith - Backend Developer\n" + "Python, FastAPI, PostgreSQL, Docker. " * 4))
    proc = subprocess.Popen(
        [sys.executable, "-m", "cvmatch_mcp"], cwd=BACKEND_DIR,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    lines: queue.Queue[bytes] = queue.Queue()
    threading.Thread(target=lambda: [lines.put(b) for b in iter(proc.stdout.readline, b"")], daemon=True).start()
    threading.Thread(target=lambda: proc.stderr.read(), daemon=True).start()

    def send(msg: dict) -> None:
        proc.stdin.write((json.dumps(msg) + "\n").encode())
        proc.stdin.flush()

    def recv(msg_id: int) -> dict:
        while True:
            raw = lines.get(timeout=60)
            msg = json.loads(raw)  # ném lỗi nếu có dòng không phải JSON
            assert msg.get("jsonrpc") == "2.0", raw
            if msg.get("id") == msg_id:
                return msg

    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "smoke-test", "version": "0"}}})
        init = recv(1)
        assert init["result"]["serverInfo"]["name"] == "cvmatch_mcp"
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert {t["name"] for t in recv(2)["result"]["tools"]} == EXPECTED_TOOLS
        send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "cvmatch_extract_cv", "arguments": {"params": {"file_path": str(cv_file), "response_format": "json"}}}})
        result = recv(3)["result"]
        assert not result.get("isError")
        assert json.loads(result["content"][0]["text"])["method"] == "pdf_text"
        send({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
            "name": "cvmatch_extract_cv", "arguments": {"params": {"file_path": str(tmp_path / "nope.pdf")}}}})
        err = recv(4)["result"]
        assert err["isError"] is True and "Không tìm thấy file" in err["content"][0]["text"]
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
    # không còn dòng nào khác (vd print lạc) sau các phản hồi
    while not lines.empty():
        assert json.loads(lines.get()).get("jsonrpc") == "2.0"
