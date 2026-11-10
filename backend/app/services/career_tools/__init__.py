"""Mục 5 — công cụ bổ trợ: thư xin việc, câu hỏi phỏng vấn, so sánh nhiều JD, dịch CV."""

from app.services.career_tools.compare import compare_jobs
from app.services.career_tools.cover_letter import write_cover_letter
from app.services.career_tools.interview import generate_interview_questions, grade_interview_answer
from app.services.career_tools.translate import translate_cv

__all__ = ["compare_jobs", "generate_interview_questions", "grade_interview_answer", "translate_cv", "write_cover_letter"]
