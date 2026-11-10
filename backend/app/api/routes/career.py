"""Mục 5 — công cụ bổ trợ. Được mount tại prefix /api/career trong main.py."""

from fastapi import APIRouter, Request

from app.core.rate_limit import charge
from app.schemas.career import (
    CompareJobsRequest,
    CompareJobsResponse,
    CoverLetter,
    CoverLetterRequest,
    InterviewAnswerFeedback,
    InterviewAnswerRequest,
    InterviewQuestionsRequest,
    InterviewQuestionsResponse,
    TranslateCVRequest,
    TranslatedCV,
)
from app.services import career_tools

router = APIRouter()


@router.post("/cover-letter", response_model=CoverLetter)
async def cover_letter(req: CoverLetterRequest) -> CoverLetter:
    return await career_tools.write_cover_letter(
        req.cv_text, req.jd_text, language=req.language, tone=req.tone, company_name=req.company_name
    )


@router.post("/interview-questions", response_model=InterviewQuestionsResponse)
async def interview_questions(req: InterviewQuestionsRequest) -> InterviewQuestionsResponse:
    questions = await career_tools.generate_interview_questions(req.jd_text, req.cv_text, req.count)
    return InterviewQuestionsResponse(questions=questions)


@router.post("/interview-feedback", response_model=InterviewAnswerFeedback)
async def interview_feedback(req: InterviewAnswerRequest) -> InterviewAnswerFeedback:
    return await career_tools.grade_interview_answer(
        req.question, req.answer, category=req.category, jd_text=req.jd_text, cv_text=req.cv_text
    )


@router.post("/compare-jobs", response_model=CompareJobsResponse)
async def compare_jobs(req: CompareJobsRequest, request: Request) -> CompareJobsResponse:
    # Mỗi JD = một lần phân tích đầy đủ (2 lần gọi AI); router đã tính 1 đơn vị → tính thêm cho các JD còn lại
    await charge(request, "career", len(req.jd_texts) - 1)
    return CompareJobsResponse(jobs=await career_tools.compare_jobs(req.cv_text, req.jd_texts))


@router.post("/translate-cv", response_model=TranslatedCV)
async def translate_cv(req: TranslateCVRequest) -> TranslatedCV:
    return await career_tools.translate_cv(req.cv_text, req.target_language)
