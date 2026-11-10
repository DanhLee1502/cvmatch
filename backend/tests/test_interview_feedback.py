"""5.2b — nhận xét câu trả lời phỏng vấn, với LLM giả (không gọi API thật)."""

import asyncio

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app.api.routes import career
from app.schemas.career import InterviewAnswerOutput
from app.services import career_tools
from app.services.llm import client as llm

CV = "Backend Developer tại ABC (2022 – nay): tối ưu truy vấn PostgreSQL, giảm 40% thời gian phản hồi."
QUESTION = "Hãy kể về một lần bạn cải thiện hiệu năng hệ thống."
ANSWER = ("Ở công ty ABC tôi phát hiện API báo cáo chạy rất chậm vì truy vấn PostgreSQL thiếu chỉ mục. "
          "Tôi đo lại từng truy vấn, thêm chỉ mục và viết lại hai truy vấn nặng nhất, sau đó thời gian phản hồi giảm 40%.")


def run(coro):
    return asyncio.run(coro)


def output(**kw) -> InterviewAnswerOutput:
    base = dict(score=7, verdict="Câu trả lời tốt, có kết quả cụ thể.",
                strengths=["Nêu rõ vấn đề và kết quả giảm 40%."],
                improvements=["Nói rõ bạn đo hiệu năng bằng công cụ gì.", "Nêu bài học rút ra."],
                improved_answer="Tại ABC, tôi giảm 40% thời gian phản hồi của API báo cáo… [công cụ đo]")
    base.update(kw)
    return InterviewAnswerOutput(**base)


@pytest.fixture
def fake_llm(monkeypatch):
    state = {"calls": [], "out": output()}

    async def fake(*, system, user, schema, **kwargs):
        assert schema is InterviewAnswerOutput
        state["calls"].append({"system": system, "user": user, **kwargs})
        return state["out"].model_copy(deep=True)

    monkeypatch.setattr(llm, "complete_json", fake)
    return state


def test_feedback_clean_answer(fake_llm):
    fb = run(career_tools.grade_interview_answer(QUESTION, ANSWER, category="behavioral", cv_text=CV, jd_text="JD"))
    assert fb.score == 7 and fb.warnings == []
    assert fb.strengths and len(fb.improvements) == 2
    user = fake_llm["calls"][0]["user"]
    # Câu hỏi, câu trả lời, CV, JD được bọc như dữ liệu; ngôn ngữ phát hiện từ câu hỏi + câu trả lời
    for tag in ("<question>", "<answer>", "<cv>", "<jd>"):
        assert tag in user
    assert "language: vi" in user and "question_category: behavioral" in user


def test_feedback_flags_invented_numbers_and_short_answer(fake_llm):
    fake_llm["out"] = output(score=14, improved_answer="Tôi dẫn dắt nhóm 12 người, tăng doanh thu 300%.")
    fb = run(career_tools.grade_interview_answer(QUESTION, "Tôi làm tốt.", cv_text=CV))
    assert fb.score == 10  # điểm bị kẹp về 0-10
    assert any("12" in w and "300" in w for w in fb.warnings)
    assert any("ngắn" in w for w in fb.warnings)


def test_feedback_numbers_from_answer_or_cv_are_allowed(fake_llm):
    fake_llm["out"] = output(improved_answer="Từ 2022 tôi giảm 40% thời gian phản hồi.")
    fb = run(career_tools.grade_interview_answer(QUESTION, ANSWER, cv_text=CV))
    assert fb.warnings == []


def test_feedback_english_and_empty_output(fake_llm):
    run(career_tools.grade_interview_answer("Tell me about yourself.", "I am a backend developer with Python skills."))
    assert "language: en" in fake_llm["calls"][0]["user"]
    assert "<cv>" not in fake_llm["calls"][0]["user"]

    fake_llm["out"] = output(verdict=" ", strengths=[], improvements=[])
    with pytest.raises(llm.LLMError):
        run(career_tools.grade_interview_answer(QUESTION, ANSWER))


@pytest.fixture
def client():
    app = FastAPI()

    @app.exception_handler(llm.LLMError)
    async def handler(_: Request, exc: llm.LLMError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    app.include_router(career.router, prefix="/api/career")
    return TestClient(app)


def test_endpoint(client, fake_llm):
    r = client.post("/api/career/interview-feedback",
                    json={"question": QUESTION, "answer": ANSWER, "category": "behavioral", "cv_text": CV})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["score"] == 7 and body["improved_answer"]

    assert client.post("/api/career/interview-feedback", json={"question": QUESTION, "answer": ""}).status_code == 422
    assert client.post("/api/career/interview-feedback",
                       json={"question": QUESTION, "answer": "a" * 6001}).status_code == 422
    assert client.post("/api/career/interview-feedback",
                       json={"question": QUESTION, "answer": ANSWER, "category": "other"}).status_code == 422
    assert len(fake_llm["calls"]) == 1
