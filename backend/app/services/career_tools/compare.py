"""5.4 — So sánh 1 CV với nhiều JD, xếp hạng theo điểm phù hợp."""

import asyncio
import logging

from app.pipeline import analyze_pipeline
from app.schemas.career import JobComparison
from app.services.llm.client import LLMError

log = logging.getLogger(__name__)

MIN_JOBS, MAX_JOBS = 2, 5
CONCURRENCY = 3


async def compare_jobs(cv_text: str, jd_texts: list[str]) -> list[JobComparison]:
    if not MIN_JOBS <= len(jd_texts) <= MAX_JOBS:
        raise LLMError(f"Cần từ {MIN_JOBS} đến {MAX_JOBS} JD để so sánh.", 422)

    sem = asyncio.Semaphore(CONCURRENCY)
    errors: list[LLMError] = []

    async def one(index: int, jd_text: str) -> JobComparison:
        async with sem:
            try:
                r = await analyze_pipeline.run_analysis(cv_text, jd_text)
            except LLMError as e:
                errors.append(e)
                return JobComparison(index=index, error=e.message)
            except Exception:
                log.exception("compare_jobs: JD #%d failed", index)
                return JobComparison(index=index, error="Không phân tích được JD này, vui lòng thử lại.")
        return JobComparison(
            index=index,
            job_title=r.job_title,
            overall_score=r.overall_score,
            verdict=r.verdict,
            missing_required=list(r.missing_skills.required),
        )

    results = await asyncio.gather(*(one(i, jd) for i, jd in enumerate(jd_texts)))

    # Mọi JD đều lỗi cùng một kiểu (vd. chưa có API key) → báo lỗi chung thay vì danh sách toàn lỗi
    if len(errors) == len(results):
        raise errors[0]

    ok = sorted((r for r in results if r.error is None), key=lambda r: (-(r.overall_score or 0), r.index))
    failed = sorted((r for r in results if r.error is not None), key=lambda r: r.index)
    return ok + failed
