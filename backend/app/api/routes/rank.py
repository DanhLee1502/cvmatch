"""Mục 7 — Nhà tuyển dụng: xếp hạng nhiều CV theo một JD (mount tại /api/rank)."""

import asyncio
import math

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from app.core.config import settings
from app.core.rate_limit import charge, rate_limit, window_limit
from app.schemas.ranking import (
    RankingReportIn,
    MAX_CANDIDATES,
    MAX_TEXT_CHARS,
    CandidateInput,
    FailedCandidate,
    MarkdownReport,
    RankingReport,
    RankRequest,
)
from app.services.llm.client import LLMError
from app.services.parsing.errors import ExtractionError
from app.services.parsing.extractor import extract_cv_file
from app.services.ranking import RankingInputError, rank_candidates, render_ranking_markdown

router = APIRouter()

EXTRACT_CONCURRENCY = 3


RANK_BASE_COST = 1  # phân tích JD; mỗi CV gọi AI thêm một lần → tính thêm theo số CV (xem _extra_cost)


def _extra_cost(n: int, per: int) -> int:
    """Thêm 1 đơn vị cho mỗi `per` CV (30 CV dạng chữ = 1 + 10 đơn vị; file có thể cần OCR nên per nhỏ hơn)."""
    return math.ceil(n / per)


@router.post("", response_model=RankingReport, dependencies=[Depends(rate_limit("rank", RANK_BASE_COST))])
async def rank_texts(req: RankRequest, request: Request) -> RankingReport:
    """7.1: xếp hạng 1–30 CV (text đã trích xuất) theo một JD."""
    await charge(request, "rank", _extra_cost(len(req.candidates), 3))
    return await rank_candidates(req.jd_text, req.candidates)


@router.post("/files", response_model=RankingReport, dependencies=[Depends(rate_limit("rank", RANK_BASE_COST))])
async def rank_files(
    request: Request,
    jd_text: str = Form(..., min_length=1, max_length=MAX_TEXT_CHARS),
    files: list[UploadFile] = File(..., description="1–30 CV: PDF, DOCX, PNG, JPG, WEBP"),
) -> RankingReport:
    """7.1: upload nhiều file CV; file không đọc được được ghi vào `failed`, không làm hỏng cả lô."""
    if not files:
        raise RankingInputError("Cần ít nhất 1 CV để xếp hạng.")
    if len(files) > MAX_CANDIDATES:
        raise RankingInputError(f"Tối đa {MAX_CANDIDATES} CV mỗi lần xếp hạng.")
    await charge(request, "rank", _extra_cost(len(files), 2))  # file ảnh/PDF scan còn cần OCR

    sem = asyncio.Semaphore(EXTRACT_CONCURRENCY)
    max_read = settings.max_upload_mb * 1024 * 1024 + 1

    async def extract(index: int, file: UploadFile) -> CandidateInput | FailedCandidate:
        label = (file.filename or "").strip() or f"Ứng viên {index + 1}"
        try:
            content = await file.read(max_read)
            async with sem:  # ảnh/PDF scan cần OCR qua LLM
                result = await extract_cv_file(content, label)
            return CandidateInput(label=label, cv_text=result.text[:MAX_TEXT_CHARS])
        except (ExtractionError, LLMError) as e:
            return FailedCandidate(label=label, error=e.message)

    outcomes = await asyncio.gather(*(extract(i, f) for i, f in enumerate(files)))
    candidates = [o for o in outcomes if isinstance(o, CandidateInput)]
    failed = [o for o in outcomes if isinstance(o, FailedCandidate)]
    if not candidates:
        # Không có CV nào đọc được — trả về danh sách lỗi, không gọi LLM
        return RankingReport(total=len(files), failed=failed)
    return await rank_candidates(jd_text, candidates, prefailed=failed)


@router.post("/report", response_model=MarkdownReport, dependencies=[Depends(window_limit(
    "export", "export_per_hour", 3600, "Bạn đã xuất báo cáo nhiều lần. Vui lòng thử lại sau {minutes} phút."))])
async def ranking_report(report: RankingReportIn) -> MarkdownReport:
    """7.2: xuất báo cáo xếp hạng dạng Markdown."""
    return MarkdownReport(markdown=render_ranking_markdown(report))
