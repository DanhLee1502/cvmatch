"""7.1 Xếp hạng nhiều CV theo một JD: cấu trúc hoá JD một lần, chấm từng CV song song (giới hạn 3)."""

import asyncio
import logging

from app.schemas.analysis import AnalysisResult
from app.schemas.ranking import (
    MAX_CANDIDATES,
    CandidateInput,
    FailedCandidate,
    RankedCandidate,
    RankingReport,
)
from app.services.llm.client import LLMError
from app.services.matching.matcher import match
from app.services.parsing.errors import ExtractionError
from app.services.parsing.text_utils import normalize_text
from app.services.ranking.privacy import redact_pii
from app.services.structuring.jd_structurer import structure_jd

log = logging.getLogger(__name__)

CONCURRENCY = 3
MAX_STRENGTHS = 5


class RankingInputError(LLMError):
    """Đầu vào không hợp lệ (số CV, JD rỗng...). Kế thừa LLMError để dùng chung exception handler trả 4xx."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message, status_code)


async def rank_candidates(
    jd_text: str,
    candidates: list[CandidateInput],
    prefailed: list[FailedCandidate] | None = None,
) -> RankingReport:
    """Xếp hạng ứng viên (1..30 CV).

    `prefailed`: CV đã lỗi ở bước trước (vd trích xuất file) — chỉ được ghi vào `failed`, tính vào tổng.
    """
    prefailed = list(prefailed or [])
    if not candidates:
        raise RankingInputError("Cần ít nhất 1 CV để xếp hạng.")
    if len(candidates) + len(prefailed) > MAX_CANDIDATES:
        raise RankingInputError(f"Tối đa {MAX_CANDIDATES} CV mỗi lần xếp hạng.")
    jd_text = normalize_text(jd_text)
    if not jd_text:
        raise RankingInputError("JD trống.")

    # ③ Cấu trúc hoá JD — MỘT lần cho cả lô
    jd = await structure_jd(jd_text)
    if not (jd.required_skills or jd.nice_to_have_skills or jd.responsibilities):
        raise LLMError("Không tìm thấy yêu cầu công việc trong JD. Hãy kiểm tra lại nội dung JD.", 422)

    sem = asyncio.Semaphore(CONCURRENCY)

    async def evaluate(c: CandidateInput) -> AnalysisResult | str:
        # Che thông tin cá nhân TRƯỚC khi gửi cho LLM
        text = redact_pii(normalize_text(c.cv_text))
        if not text:
            return "CV trống, không có nội dung để đánh giá."
        try:
            async with sem:
                return await match(jd, text)
        except (LLMError, ExtractionError) as e:
            return e.message
        except Exception:  # một CV lỗi không được làm hỏng cả lô
            log.exception("Ranking failed for candidate %r", c.label)
            return "Lỗi không xác định khi đánh giá CV này."

    outcomes = await asyncio.gather(*(evaluate(c) for c in candidates))

    scored: list[tuple[str, AnalysisResult]] = []
    failed = list(prefailed)
    for c, outcome in zip(candidates, outcomes):
        if isinstance(outcome, str):
            failed.append(FailedCandidate(label=c.label, error=outcome))
        else:
            scored.append((c.label, outcome))

    # sort ổn định → điểm bằng nhau giữ thứ tự đầu vào
    scored.sort(key=lambda item: -item[1].overall_score)
    return RankingReport(
        job_title=jd.title,
        total=len(candidates) + len(prefailed),
        ranked=[to_ranked(i + 1, label, result) for i, (label, result) in enumerate(scored)],
        failed=failed,
    )


def to_ranked(rank: int, label: str, result: AnalysisResult) -> RankedCandidate:
    required = [r for r in result.requirements if r.category == "required_skill"]
    met_required = sum(1 for r in required if r.status == "met")
    # Điểm mạnh: yêu cầu đã đáp ứng, ưu tiên kỹ năng bắt buộc
    order = {"required_skill": 0, "experience": 1, "nice_to_have": 2, "education": 3}
    met = sorted((r for r in result.requirements if r.status == "met"), key=lambda r: order.get(r.category, 9))
    return RankedCandidate(
        rank=rank,
        label=label,
        overall_score=result.overall_score,
        verdict=result.verdict,
        required_coverage=f"{met_required}/{len(required)}",
        # Chưa đáp ứng đầy đủ: "missing" ghi nguyên tên, "partial" ghi chú thêm
        missing_required=[
            r.requirement if r.status == "missing" else f"{r.requirement} (một phần)"
            for r in required if r.status != "met"
        ],
        strengths=[r.requirement for r in met[:MAX_STRENGTHS]],
        summary=result.summary,
    )
