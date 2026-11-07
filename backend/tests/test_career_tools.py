"""Test mục 5 (công cụ bổ trợ) với LLM giả — không gọi API thật."""

import asyncio

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app.api.routes import career
from app.pipeline import analyze_pipeline
from app.schemas.analysis import AnalysisResult, MissingSkills
from app.schemas.career import (
    CoverLetterOutput,
    InterviewQuestion,
    InterviewQuestionsOutput,
    TranslationOutput,
)
from app.services import career_tools
from app.services.career_tools.text_checks import detect_language, numbers_not_in
from app.services.llm import client as llm

CV = """NGUYỄN VĂN AN — Backend Developer
Công ty ABC (2022 – nay): Backend Developer
- Xây dựng API thanh toán bằng Python/FastAPI phục vụ 1.000.000 người dùng
- Tối ưu truy vấn PostgreSQL, giảm 40% thời gian phản hồi
KỸ NĂNG: Python, FastAPI, PostgreSQL, Docker"""

JD_VI = "Tuyển Backend Developer Python, tối thiểu 2 năm kinh nghiệm, biết Kubernetes."
JD_EN = "We are hiring a Backend Engineer with 3+ years of Python and Kubernetes experience."


def run(coro):
    return asyncio.run(coro)


@pytest.fixture
def fake_llm(monkeypatch):
    """LLM giả: trả output theo schema; ghi lại các lần gọi."""
    state = {"calls": [], "outputs": {}}

    async def fake_complete_json(*, system, user, schema, **kwargs):
        state["calls"].append({"system": system, "user": user, "schema": schema, **kwargs})
        out = state["outputs"][schema]
        return out(user) if callable(out) else out.model_copy(deep=True)

    monkeypatch.setattr(llm, "complete_json", fake_complete_json)
    return state


def _letter(words: int, extra: str = "") -> str:
    return "Kính gửi [Tên người nhận],\n\n" + " ".join(["từ"] * words) + extra


# ---------- text checks ----------

def test_number_checks_ignore_separators_and_leading_zeros():
    assert numbers_not_in("1,000,000 users, 40%, 01/2022", "1.000.000 người dùng, 40%, 1/2022") == []
    assert numbers_not_in("giảm 60% và 3 năm", CV) == ["60", "3"]


def test_detect_language():
    assert detect_language(JD_VI) == "vi"
    assert detect_language(JD_EN) == "en"


# ---------- 5.1 cover letter ----------

def test_cover_letter_flags_invented_numbers(fake_llm):
    fake_llm["outputs"][CoverLetterOutput] = CoverLetterOutput(
        letter=_letter(300, " Tôi giảm 40% thời gian phản hồi, có 2 năm kinh nghiệm và quản lý 15 người.")
    )
    res = run(career_tools.write_cover_letter(CV, JD_VI, language="vi", tone="friendly", company_name="XYZ"))

    assert res.word_count == len(res.letter.split())
    number_warnings = [w for w in res.warnings if "số liệu" in w]
    assert len(number_warnings) == 1 and "15" in number_warnings[0]  # 40 (CV) và 2 (JD) hợp lệ
    assert any("[" in w for w in res.warnings)  # nhắc điền placeholder
    call = fake_llm["calls"][0]
    assert call["schema"] is CoverLetterOutput
    assert "<cv>" in call["user"] and "<jd>" in call["user"]
    assert "tone: friendly" in call["user"] and "company_name: XYZ" in call["user"]


def test_cover_letter_length_warning(fake_llm):
    fake_llm["outputs"][CoverLetterOutput] = CoverLetterOutput(letter="Thư ngắn quá.")
    res = run(career_tools.write_cover_letter(CV, JD_VI))
    assert res.word_count == 3
    assert any("ngắn" in w for w in res.warnings)


# ---------- 5.2 interview questions ----------

def _questions(n: int, category: str = "technical") -> InterviewQuestionsOutput:
    return InterviewQuestionsOutput(
        questions=[
            InterviewQuestion(question=f"Câu {i}?", category=category, why_asked="...", answer_tips="...")
            for i in range(n)
        ]
    )


@pytest.mark.parametrize("requested,expected", [(1, 3), (10, 10), (50, 20)])
def test_interview_count_is_clamped(fake_llm, requested, expected):
    fake_llm["outputs"][InterviewQuestionsOutput] = _questions(30)
    qs = run(career_tools.generate_interview_questions(JD_VI, CV, count=requested))
    assert len(qs) == expected
    assert f"number_of_questions: {expected}" in fake_llm["calls"][0]["user"]


def test_interview_language_and_gap_filter(fake_llm):
    out = _questions(3)
    out.questions.append(InterviewQuestion(question="Gap?", category="gap", why_asked="", answer_tips=""))
    fake_llm["outputs"][InterviewQuestionsOutput] = out

    qs = run(career_tools.generate_interview_questions(JD_EN, None, count=5))
    user = fake_llm["calls"][0]["user"]
    assert "language: en" in user and "<cv>" not in user
    assert all(q.category != "gap" for q in qs)  # không có CV → bỏ câu hỏi gap

    qs = run(career_tools.generate_interview_questions(JD_VI, CV, count=5))
    user = fake_llm["calls"][1]["user"]
    assert "language: vi" in user and "<cv>" in user
    assert any(q.category == "gap" for q in qs)


# ---------- 5.4 compare jobs ----------

def _result(title: str, score: float, missing: list[str]) -> AnalysisResult:
    return AnalysisResult(job_title=title, overall_score=score, verdict="ok",
                          missing_skills=MissingSkills(required=missing))


@pytest.fixture
def fake_analysis(monkeypatch):
    outcomes = {
        "JD A": _result("A", 55, ["Kubernetes"]),
        "JD B": _result("B", 82, []),
        "JD C": llm.LLMError("Không tìm thấy yêu cầu công việc trong JD.", 422),
        "JD D": _result("D", 70, ["AWS", "Go"]),
    }
    running = {"now": 0, "max": 0}

    async def fake_run_analysis(cv_text, jd_text):
        running["now"] += 1
        running["max"] = max(running["max"], running["now"])
        await asyncio.sleep(0.01)
        running["now"] -= 1
        out = outcomes[jd_text]
        if isinstance(out, Exception):
            raise out
        return out

    monkeypatch.setattr(analyze_pipeline, "run_analysis", fake_run_analysis)
    return running


def test_compare_jobs_sorted_with_partial_failure(fake_analysis):
    res = run(career_tools.compare_jobs(CV, ["JD A", "JD B", "JD C", "JD D"]))
    assert [r.index for r in res] == [1, 3, 0, 2]
    assert [r.overall_score for r in res[:3]] == [82, 70, 55]
    assert res[1].missing_required == ["AWS", "Go"]
    assert res[3].error and "JD" in res[3].error and res[3].overall_score is None
    assert fake_analysis["max"] <= 3


def test_compare_jobs_bounds_and_all_failed(fake_analysis):
    with pytest.raises(llm.LLMError):
        run(career_tools.compare_jobs(CV, ["JD A"]))
    with pytest.raises(llm.LLMError):
        run(career_tools.compare_jobs(CV, ["JD C", "JD C"]))


# ---------- 5.5 translate ----------

def test_translate_flags_missing_and_extra_numbers(fake_llm):
    fake_llm["outputs"][TranslationOutput] = TranslationOutput(
        text="NGUYEN VAN AN — Backend Developer\nABC Company (2022 – present)\n"
             "- Built a payment API serving 1,000,000 users\n- Reduced response time by 45%"
    )
    res = run(career_tools.translate_cv(CV, "en"))
    assert any("“40”" in w for w in res.warnings)
    assert any("45" in w for w in res.warnings)
    assert not any("1.000.000" in w for w in res.warnings)
    assert "target_language: en" in fake_llm["calls"][0]["user"]


def test_translate_clean(fake_llm):
    fake_llm["outputs"][TranslationOutput] = TranslationOutput(text="2022, 1,000,000 users, 40%")
    assert run(career_tools.translate_cv(CV, "en")).warnings == []


# ---------- endpoints ----------

@pytest.fixture
def client():
    app = FastAPI()

    @app.exception_handler(llm.LLMError)
    async def handler(_: Request, exc: llm.LLMError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    app.include_router(career.router, prefix="/api/career")
    return TestClient(app)


def test_endpoints(client, fake_llm, fake_analysis):
    fake_llm["outputs"][CoverLetterOutput] = CoverLetterOutput(letter=_letter(260))
    fake_llm["outputs"][InterviewQuestionsOutput] = _questions(10)
    fake_llm["outputs"][TranslationOutput] = TranslationOutput(text="2022 1.000.000 40")

    r = client.post("/api/career/cover-letter", json={"cv_text": CV, "jd_text": JD_VI, "language": "en"})
    assert r.status_code == 200, r.text
    assert r.json()["word_count"] > 250

    r = client.post("/api/career/interview-questions", json={"jd_text": JD_VI, "cv_text": CV, "count": 5})
    assert r.status_code == 200, r.text
    assert len(r.json()["questions"]) == 5

    r = client.post("/api/career/compare-jobs", json={"cv_text": CV, "jd_texts": ["JD A", "JD C", "JD B"]})
    assert r.status_code == 200, r.text
    assert [j["index"] for j in r.json()["jobs"]] == [2, 0, 1]

    r = client.post("/api/career/translate-cv", json={"cv_text": CV, "target_language": "en"})
    assert r.status_code == 200, r.text
    assert r.json()["warnings"] == []


def test_endpoint_validation(client, fake_llm):
    assert client.post("/api/career/interview-questions", json={"jd_text": "x", "count": 2}).status_code == 422
    assert client.post("/api/career/interview-questions", json={"jd_text": "x", "count": 21}).status_code == 422
    assert client.post("/api/career/compare-jobs", json={"cv_text": CV, "jd_texts": ["a"]}).status_code == 422
    assert client.post("/api/career/compare-jobs", json={"cv_text": CV, "jd_texts": ["a"] * 6}).status_code == 422
    assert client.post("/api/career/translate-cv", json={"cv_text": CV, "target_language": "fr"}).status_code == 422
    big = "a" * 50_001
    assert client.post("/api/career/cover-letter", json={"cv_text": big, "jd_text": "x"}).status_code == 422
    assert fake_llm["calls"] == []


def test_endpoint_llm_error(client, fake_analysis):
    r = client.post("/api/career/compare-jobs", json={"cv_text": CV, "jd_texts": ["JD C", "JD C"]})
    assert r.status_code == 422
    assert "JD" in r.json()["detail"]
