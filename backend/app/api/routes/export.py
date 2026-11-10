"""Xuất CV đã sửa ra file Word (mount tại /api/export). Không gọi AI, không lưu nội dung."""

from urllib.parse import quote

from fastapi import APIRouter, Depends, Response
from starlette.concurrency import run_in_threadpool

from app.core.rate_limit import window_limit
from app.schemas.export import CvExportRequest
from app.services.export.cv_docx import build_cv_docx

router = APIRouter()

DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


# Mỗi lần có thể tới ~4,5MB chữ và tốn CPU dựng file Word → giới hạn để không làm nghẽn máy chủ nhỏ
@router.post("/cv-docx", dependencies=[Depends(window_limit(
    "export", "export_per_hour", 3600, "Bạn đã tải CV dạng Word nhiều lần. Vui lòng thử lại sau {minutes} phút."))])
async def export_cv_docx(req: CvExportRequest) -> Response:
    data = await run_in_threadpool(build_cv_docx, req.blocks, req.title)
    name = (req.title.strip() or "CV").replace('"', "")[:120]
    return Response(
        content=data,
        media_type=DOCX_MEDIA_TYPE,
        headers={"Content-Disposition": f"attachment; filename=\"CV.docx\"; filename*=UTF-8''{quote(name)}.docx"},
    )
