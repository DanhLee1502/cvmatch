"""Phỏng vấn thử bằng giọng nói: chỉ số cách nói (code), chấm cả phiên trong MỘT lần gọi AI, hạn mức riêng,
chuyển giọng nói thành chữ trên máy chủ (dự phòng)."""

import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.schemas.interview import SessionAnswerIn, SessionGradeOutput
from app.services.career_tools import mock_interview
from app.services.career_tools.mock_interview import speaking_metrics
from app.services.llm import client as llm
from app.services.llm import openai_compat

LONG_ANSWER = ("Ở công ty ABC tôi phụ trách API thanh toán. Khi hệ thống chậm vào giờ cao điểm, tôi đo từng truy vấn, "
               "thêm chỉ mục cho PostgreSQL và đưa phần đọc nhiều sang Redis. Sau đó thời gian phản hồi giảm rõ rệt và "
               "nhóm không còn nhận phàn nàn từ khách hàng. Tôi rút ra bài học là luôn đo trước khi tối ưu. ") * 2


# ---------- Chỉ số cách nói ----------

def test_metrics_pace_and_length():
    words = mock_interview.count_words(LONG_ANSWER)
    ok = speaking_metrics(LONG_ANSWER, "voice", words / 160 * 60, "vi")   # ~160 âm tiết/phút
    assert ok.pace == "ok" and ok.length == "ok" and ok.words_per_min == 160 and ok.notes == []
    fast = speaking_metrics(LONG_ANSWER, "voice", words / 260 * 60, "vi")
    assert fast.pace == "fast" and any("nhanh" in n for n in fast.notes)
    slow = speaking_metrics(LONG_ANSWER, "voice", 170, "vi")
    assert slow.pace == "slow"
    short = speaking_metrics("Tôi biết Python và SQL, làm được việc nhóm tốt.", "voice", 12, "vi")
    assert short.length == "short" and short.pace == "unknown"   # quá ngắn để đo tốc độ
    long = speaking_metrics(LONG_ANSWER, "voice", 200, "vi")
    assert long.length == "long"


def test_metrics_text_mode_and_empty():
    typed = speaking_metrics(LONG_ANSWER, "text", None, "vi")
    assert typed.words_per_min is None and typed.length == "ok"
    assert speaking_metrics("Yes I can.", "text", None, "en").length == "short"
    empty = speaking_metrics("", "voice", 30, "vi")
    assert empty.length == "empty" and empty.words == 0


def test_metrics_fillers():
    text = "Ờ thì em nghĩ là, ờ, kiểu như em sẽ hỏi lại yêu cầu, à, rồi ờ chia việc ra, ừm, vậy thôi ạ."
    m = speaking_metrics(text, "voice", 20, "vi")
    assert m.fillers["ờ"] == 3 and m.fillers["kiểu như"] == 1 and m.filler_count >= 6
    assert any("từ đệm" in n for n in m.notes)
    # "à" trong chữ khác (vd "hàng") không bị đếm
    assert speaking_metrics("Tôi làm ngân hàng và bán hàng.", "text", None, "vi").filler_count == 0
    en = speaking_metrics("Um, I mean, I basically built the API, you know, um, with FastAPI.", "voice", 20, "en")
    assert en.fillers["um"] == 2 and en.fillers["you know"] == 1


# ---------- Chấm cả phiên ----------

def _answers(n=3, skip=(1,)):
    return [SessionAnswerIn(question=f"Câu hỏi {i}?", category="behavioral",
                            answer="" if i in skip else LONG_ANSWER, mode="voice", duration_s=60)
            for i in range(n)]


@pytest.fixture
def fake_llm(monkeypatch):
    calls = []

    async def fake(**kw):
        calls.append(kw)
        return SessionGradeOutput(
            answers=[{"index": 1, "score": 8, "verdict": "Tốt.", "tip": "Thêm kết quả đo được."},
                     {"index": 2, "score": 9, "verdict": "Bỏ qua mà vẫn chấm?", "tip": "Nói về trải nghiệm làm nhóm."},
                     {"index": 3, "score": 14, "verdict": "Rất tốt.", "tip": "Giữ nguyên."}],
            summary="Khá tốt.", strengths=["Có ví dụ cụ thể", " "], improvements=["Nói kết quả", "Ngắn gọn hơn"],
        )

    monkeypatch.setattr(llm, "complete_json", fake)
    return calls


def test_grade_session_single_call(fake_llm):
    jd = "Tuyển Backend Developer Python. " * 300   # JD rất dài → bị rút gọn khi gửi
    res = asyncio.run(mock_interview.grade_session(_answers(), jd, "CV ngắn"))
    assert len(fake_llm) == 1                       # cả phiên chỉ một lần gọi AI
    call = fake_llm[0]
    assert call["prefer"] == settings.mock_interview_provider
    assert len(call["user"]) < 3500 + 3 * len(LONG_ANSWER)
    assert "(skipped)" in call["user"]
    a = res.answers
    assert [x.score for x in a] == [8, 0, 10]       # câu bỏ qua = 0, điểm vượt thang bị chặn ở 10
    assert a[1].verdict == "Bỏ qua câu này." and a[1].tip == "Nói về trải nghiệm làm nhóm."
    assert res.overall_score == 60 and res.strengths == ["Có ví dụ cụ thể"]
    assert any("Bỏ qua 1/3" in d for d in res.delivery)
    assert a[0].metrics.words_per_min is not None


def test_grade_session_missing_grade_and_all_empty(fake_llm, monkeypatch):
    async def partial(**kw):
        return SessionGradeOutput(answers=[], summary="?", strengths=[], improvements=[])
    monkeypatch.setattr(llm, "complete_json", partial)
    res = asyncio.run(mock_interview.grade_session(_answers(2, skip=()), None, None))
    assert [x.score for x in res.answers] == [0, 0] and "Chưa chấm được" in res.answers[0].verdict
    with pytest.raises(llm.LLMError):
        asyncio.run(mock_interview.grade_session(_answers(2, skip=(0, 1)), None, None))


def test_providers_prefer(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "groq")
    monkeypatch.setattr(settings, "groq_api_key", "k")
    monkeypatch.setattr(settings, "gemini_api_key", "g")
    assert llm.providers("gemini")[0] == "gemini"
    assert llm.providers()[0] == "groq"
    monkeypatch.setattr(settings, "gemini_api_key", "")
    assert llm.providers("gemini")[0] == "groq"     # không có key Gemini → giữ nhà cung cấp chính


# ---------- API: hạn mức ----------

def _body(skip=()):
    return {"answers": [a.model_dump() for a in _answers(3, skip=skip)], "jd_text": "JD", "cv_text": None}


def test_grade_route_daily_cap_for_guests(fake_llm, monkeypatch):
    monkeypatch.setattr(settings, "mock_sessions_per_day", 2)
    c = TestClient(app)
    assert c.get("/api/interview/quota").json()["sessions_left"] == 2
    r = c.post("/api/interview/grade", json=_body())
    assert r.status_code == 200, r.text
    assert r.json()["remaining_sessions"] == 1
    assert c.post("/api/interview/grade", json=_body()).status_code == 200
    r = c.post("/api/interview/grade", json=_body())
    assert r.status_code == 429 and "Đăng nhập" in r.json()["detail"]
    assert len(fake_llm) == 2


def test_grade_route_failure_does_not_use_quota(monkeypatch):
    async def boom(**kw):
        raise llm.LLMError("Dịch vụ AI đang quá tải.", 503)
    monkeypatch.setattr(llm, "complete_json", boom)
    c = TestClient(app)
    assert c.post("/api/interview/grade", json=_body()).status_code == 503
    assert c.get("/api/interview/quota").json()["sessions_left"] == settings.mock_sessions_per_day


def test_logged_in_users_get_more_sessions(fake_llm):
    c = TestClient(app)
    c.post("/api/auth/register", json={"email": "mock@example.com", "password": "mat-khau-du-dai-1", "name": "A"})
    q = c.get("/api/interview/quota").json()
    assert q["sessions_per_day"] == settings.mock_sessions_per_day_user


def test_grade_route_validation():
    c = TestClient(app)
    assert c.post("/api/interview/grade", json={"answers": []}).status_code == 422
    too_many = {"answers": [{"question": "Q?", "answer": "A"}] * 13}
    assert c.post("/api/interview/grade", json=too_many).status_code == 422


# ---------- API: giọng nói → chữ ----------

@pytest.fixture
def fake_whisper(monkeypatch):
    calls = []

    class Transcriptions:
        async def create(self, **kw):
            calls.append(kw)
            return SimpleNamespace(text=" Xin chào, tôi là An. ", duration=12.4)

    monkeypatch.setattr(settings, "groq_api_key", "test-key")
    monkeypatch.setattr(openai_compat, "get_client", lambda: SimpleNamespace(audio=SimpleNamespace(transcriptions=Transcriptions())))
    return calls


def test_transcribe(fake_whisper, monkeypatch):
    monkeypatch.setattr(settings, "transcribe_per_day", 2)
    c = TestClient(app)
    assert c.get("/api/interview/quota").json()["server_transcribe"] is True
    send = lambda: c.post("/api/interview/transcribe", files={"file": ("a.webm", b"\x1a\x45\xdf\xa3" + b"0" * 100, "audio/webm")},  # noqa: E731
                          data={"language": "vi"})
    r = send()
    assert r.status_code == 200, r.text
    assert r.json() == {"text": "Xin chào, tôi là An.", "duration_s": 12.4}
    assert fake_whisper[0]["language"] == "vi" and fake_whisper[0]["model"] == settings.whisper_model
    assert fake_whisper[0]["file"][0] == "answer.webm"
    assert send().status_code == 200
    assert send().status_code == 429          # hết lượt trong ngày
    assert len(fake_whisper) == 2


def test_transcribe_rejects_bad_input(fake_whisper, monkeypatch):
    monkeypatch.setattr(settings, "transcribe_max_mb", 0.001)
    c = TestClient(app)
    big = c.post("/api/interview/transcribe", files={"file": ("a.webm", b"0" * 5000, "audio/webm")})
    assert big.status_code == 413
    bad = c.post("/api/interview/transcribe", files={"file": ("a.txt", b"hello", "text/plain")})
    assert bad.status_code == 415
    assert c.post("/api/interview/transcribe", files={"file": ("a.webm", b"", "audio/webm")}).status_code == 400
    assert fake_whisper == []


def test_transcribe_without_groq_key():
    c = TestClient(app)
    assert c.get("/api/interview/quota").json()["server_transcribe"] is False
    r = c.post("/api/interview/transcribe", files={"file": ("a.webm", b"0" * 10, "audio/webm")})
    assert r.status_code == 503
