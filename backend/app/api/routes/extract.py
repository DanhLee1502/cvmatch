"""Mục 1 — Nhập dữ liệu: trích xuất text CV/JD để người dùng xem trước và sửa."""

from fastapi import APIRouter, Depends, File, UploadFile

from app.core.config import settings
from app.core.rate_limit import rate_limit, window_limit
from app.schemas.extraction import ExtractionResult, TextInput, UrlInput
from app.services.parsing.extractor import extract_cv_file, extract_plain_text, finalize
from app.services.parsing.url_fetcher import fetch_jd_from_url

router = APIRouter()

MIN_JD_CHARS = 150
JD_SHORT_WARNING = "JD khá ngắn — kết quả đánh giá sẽ chính xác hơn nếu có đủ yêu cầu và mô tả công việc."


@router.post("/cv/file", response_model=ExtractionResult, dependencies=[Depends(rate_limit("extract_file"))])
async def extract_cv_from_file(file: UploadFile = File(..., description="PDF, DOCX, PNG, JPG, WEBP")):
    """1.1 + 1.3: upload CV, tự OCR nếu là ảnh hoặc PDF scan."""
    content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    return await extract_cv_file(content, file.filename or "cv")


@router.post("/cv/text", response_model=ExtractionResult)
async def extract_cv_from_text(body: TextInput):
    """1.2: dán CV dạng text."""
    return extract_plain_text(body.text)


@router.post("/jd/text", response_model=ExtractionResult)
async def extract_jd_from_text(body: TextInput):
    """1.4: dán JD dạng text."""
    return extract_plain_text(body.text, MIN_JD_CHARS, JD_SHORT_WARNING)


@router.post("/jd/url", response_model=ExtractionResult, dependencies=[Depends(window_limit(
    "jd_url", "jd_url_per_hour", 3600,
    "Bạn đã lấy JD từ link nhiều lần. Hãy dán nội dung JD vào ô chữ, hoặc thử lại sau {minutes} phút."))])
async def extract_jd_from_url(body: UrlInput):
    """1.5: lấy JD từ link tin tuyển dụng."""
    return finalize(await fetch_jd_from_url(str(body.url)), MIN_JD_CHARS, JD_SHORT_WARNING)
