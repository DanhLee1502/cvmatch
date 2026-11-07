"""Test mục 3 (gợi ý chỉnh sửa CV) với LLM giả — kiểm tra các lớp chống bịa trong code."""

import asyncio

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app.api.routes import suggest as suggest_route
from app.schemas.analysis import AnalysisResult, KeywordCoverage, RequirementResult
from app.schemas.suggestion import SuggestionDraft, SuggestionOutput
from app.services.llm import client as llm
from app.services.suggestion import suggester

CV = """NGUYỄN VĂN AN — Backend Developer
KINH NGHIỆM
Công ty ABC (2022 – nay): Backend Developer
- Xây dựng API thanh toán bằng Python/FastAPI phục vụ 1 triệu người dùng
- Tối ưu truy vấn PostgreSQL, giảm 40% thời gian phản hồi
- Đóng gói dịch vụ bằng Docker
• Viết unit test cho các module thanh toán
DỰ ÁN
- Ứng dụng quản lý công việc cá nhân dùng ReactJS
KỸ NĂNG
Python, FastAPI, PostgreSQL, Docker, Redis, Git, ReactJS"""

ANALYSIS = AnalysisResult(
    job_title="Backend Developer (Python)",
    requirements=[
        RequirementResult(requirement="Python", category="required_skill", status="met"),
        RequirementResult(requirement="Docker", category="required_skill", status="partial",
                          note="Chỉ nhắc tới, chưa rõ mức độ sử dụng."),
        RequirementResult(requirement="Kubernetes", category="nice_to_have", status="missing",
                          note="Chưa có Kubernetes."),
    ],
    keywords=KeywordCoverage(found=["Python"], missing=["Kubernetes", "CI/CD"]),
)


def draft(**kw) -> SuggestionDraft:
    base = dict(kind="clarify_partial", section="Kinh nghiệm", issue="Nên rõ hơn.", before=None, after=None,
                priority="medium", needs_user_input=False, question_for_user=None)
    base.update(kw)
    return SuggestionDraft(**base)


@pytest.fixture
def fake_llm(monkeypatch):
    state = {"drafts": [], "calls": []}

    async def fake_complete_json(*, system, user, schema, **kwargs):
        state["calls"].append({"system": system, "user": user, "schema": schema, **kwargs})
        assert schema is SuggestionOutput
        return SuggestionOutput(suggestions=[d.model_copy() for d in state["drafts"]])

    monkeypatch.setattr(llm, "complete_json", fake_complete_json)
    return state


def run(drafts, fake_llm, analysis=ANALYSIS):
    fake_llm["drafts"] = drafts
    return asyncio.run(suggester.suggest(CV, analysis))


def test_weak_bullets_only_unquantified():
    bullets = suggester.weak_bullets(suggester.normalize_text(CV))
    assert bullets == [
        "Đóng gói dịch vụ bằng Docker",
        "Viết unit test cho các module thanh toán",  # bullet "•" cũng được nhận
        "Ứng dụng quản lý công việc cá nhân dùng ReactJS",
    ]


def test_llm_input_contains_gaps_and_wrapped_cv(fake_llm):
    run([], fake_llm)
    call = fake_llm["calls"][0]
    assert call["effort"] == "medium"
    user = call["user"]
    assert "<cv>" in user and "<weak_bullets>" in user
    assert "Docker" in user and "Chỉ nhắc tới" in user  # partial + note
    assert "<missing_requirements>" in user and "Kubernetes" in user
    assert "CI/CD" in user
    assert "Đóng gói dịch vụ bằng Docker" in user


def test_fabricated_number_flagged_with_question(fake_llm):
    out = run([draft(kind="rewrite_bullet", before="Đóng gói dịch vụ bằng Docker",
                           after="Đóng gói 15 dịch vụ bằng Docker, giảm 30% thời gian triển khai",
                           needs_user_input=False)], fake_llm)
    assert len(out) == 1
    s = out[0]
    assert s.before == "Đóng gói dịch vụ bằng Docker"
    assert s.needs_user_input is True
    assert s.question_for_user and "15" in s.question_for_user and "30" in s.question_for_user
    # Số bịa bị thay bằng [?] để người dùng không chép nhầm vào CV
    assert s.after == "Đóng gói [?] dịch vụ bằng Docker, giảm [?]% thời gian triển khai"


def test_mask_numbers_keeps_real_numbers_and_placeholders():
    from app.services.suggestion.suggester import mask_numbers
    assert mask_numbers("Giảm 40% còn 15ms, độ phủ [X%] cho 3 module", ["15"]) == \
        "Giảm 40% còn [?]ms, độ phủ [X%] cho 3 module"


def test_numbers_from_cv_are_not_flagged(fake_llm):
    out = run([draft(kind="rewrite_bullet",
                           before="Tối ưu truy vấn PostgreSQL, giảm 40% thời gian phản hồi",
                           after="Giảm 40% thời gian phản hồi API bằng cách tối ưu truy vấn và index PostgreSQL")],
                    fake_llm)
    assert out[0].needs_user_input is False and out[0].question_for_user is None


def test_placeholder_flagged(fake_llm):
    out = run([draft(kind="rewrite_bullet", before="Viết unit test cho các module thanh toán",
                           after="Viết unit test cho module thanh toán, nâng độ phủ lên [X%]")], fake_llm)
    assert out[0].needs_user_input is True
    assert "[X%]" in out[0].question_for_user


def test_model_question_kept_when_model_flagged(fake_llm):
    out = run([draft(after="Triển khai [số dịch vụ] dịch vụ", needs_user_input=True,
                           question_for_user="Bạn đã triển khai bao nhiêu dịch vụ?")], fake_llm)
    assert out[0].question_for_user == "Bạn đã triển khai bao nhiêu dịch vụ?"


def test_new_keyword_requires_confirmation(fake_llm):
    out = run([draft(kind="add_keyword", section="Kỹ năng", issue="Thêm từ khoá.",
                           after="Python, FastAPI, Docker, Kubernetes")], fake_llm)
    assert out[0].needs_user_input is True
    assert "Kubernetes" in out[0].question_for_user


def test_unverifiable_before(fake_llm):
    out = run([
        # gợi ý thường: before bịa → None, vẫn giữ
        draft(kind="clarify_partial", before="Quản lý cụm Docker Swarm 50 node", after="Mô tả rõ cách dùng Docker"),
        # viết lại bullet không có trong CV → bỏ
        draft(kind="rewrite_bullet", before="Dẫn dắt đội 10 người", after="Dẫn dắt đội [số người]"),
    ], fake_llm)
    assert len(out) == 1
    assert out[0].before is None and out[0].after == "Mô tả rõ cách dùng Docker"


def test_fuzzy_before_is_accepted(fake_llm):
    out = run([draft(kind="rewrite_bullet", before="- Tối ưu truy vấn PostgreSQL giảm 40% thời gian phản hồi",
                           after="Giảm 40% thời gian phản hồi nhờ tối ưu truy vấn PostgreSQL")], fake_llm)
    assert len(out) == 1 and out[0].before


def test_sort_dedupe_and_cap(fake_llm):
    # Dùng chữ cái (không dùng số) để phân biệt — số không có trong CV sẽ bị thay bằng [?]
    letters = "abcdefgh"
    drafts = [draft(issue=f"Gợi ý thấp {c}", after=f"Câu low {c}", priority="low") for c in letters[:5]]
    drafts += [draft(issue=f"Gợi ý vừa {c}", after=f"Câu medium {c}", priority="medium") for c in letters[:6]]
    drafts += [draft(issue=f"Gợi ý cao {c}", after=f"Câu high {c}", priority="high") for c in letters[:4]]
    drafts += [draft(issue="Trùng", after="Câu high a", priority="high")]  # trùng nội dung after
    drafts += [  # trùng before → chỉ giữ cái ưu tiên cao hơn
        draft(kind="rewrite_bullet", before="Đóng gói dịch vụ bằng Docker", after="Bản A", priority="low"),
        draft(kind="rewrite_bullet", before="Đóng gói dịch vụ bằng Docker", after="Bản B", priority="high"),
    ]
    out = run(drafts, fake_llm)
    assert len(out) == suggester.MAX_SUGGESTIONS
    prios = [s.priority for s in out]
    assert prios == sorted(prios, key=lambda p: {"high": 0, "medium": 1, "low": 2}[p])
    afters = [s.after for s in out]
    assert len(set(afters)) == len(afters)
    assert "Bản B" in afters and "Bản A" not in afters
    assert prios.count("high") == 5


def test_noop_rewrite_dropped(fake_llm):
    out = run([draft(kind="rewrite_bullet", issue="", before="Đóng gói dịch vụ bằng Docker",
                           after="Đóng gói dịch vụ bằng Docker")], fake_llm)
    assert out == []


def test_nothing_to_suggest_skips_llm(fake_llm):
    fake_llm["drafts"] = [draft(after="x")]
    analysis = AnalysisResult(requirements=[RequirementResult(requirement="Python", category="required_skill",
                                                              status="met")])
    out = asyncio.run(suggester.suggest("- Tăng doanh thu 20% nhờ tối ưu quy trình bán hàng", analysis))
    assert out == [] and fake_llm["calls"] == []


@pytest.fixture
def api():
    app = FastAPI()

    @app.exception_handler(llm.LLMError)
    async def handler(_: Request, exc: llm.LLMError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    app.include_router(suggest_route.router, prefix="/api/suggest")
    return TestClient(app)


def test_suggest_endpoint(api, fake_llm):
    fake_llm["drafts"] = [
        draft(kind="rewrite_bullet", before="Đóng gói dịch vụ bằng Docker",
              after="Đóng gói [số] dịch vụ bằng Docker", priority="high"),
        draft(kind="missing_requirement", section="Kỹ năng", issue="Bạn chưa có Kubernetes — nên học thêm.",
              priority="low"),
    ]
    r = api.post("/api/suggest", json={"cv_text": CV, "analysis": ANALYSIS.model_dump()})
    assert r.status_code == 200, r.text
    data = r.json()["suggestions"]
    assert [s["priority"] for s in data] == ["high", "low"]
    assert data[0]["needs_user_input"] is True and data[0]["question_for_user"]
    assert data[1]["before"] is None and data[1]["after"] is None


def test_suggest_endpoint_validation_and_llm_error(api, monkeypatch):
    assert api.post("/api/suggest", json={"cv_text": "", "analysis": {}}).status_code == 422

    async def boom(**kwargs):
        raise llm.LLMError("Dịch vụ AI gặp lỗi, vui lòng thử lại.", 502)

    monkeypatch.setattr(llm, "complete_json", boom)
    r = api.post("/api/suggest", json={"cv_text": CV, "analysis": ANALYSIS.model_dump()})
    assert r.status_code == 502 and "AI" in r.json()["detail"]
