"""Xuất CV đã sửa ra file Word (mount tại /api/export). Không gọi AI, không lưu nội dung."""

from urllib.parse import quote

from fastapi import APIRouter, Response
from starlette.concurrency import run_in_threadpool

from app.schemas.export import CvExportRequest
from app.services.export.cv_docx import build_cv_docx

router = APIRouter()

DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.post("/cv-docx")
async def export_cv_docx(req: CvExportRequest) -> Response:
    data = await run_in_threadpool(build_cv_docx, req.blocks, req.title)
    name = (req.title.strip() or "CV").replace('"', "")[:120]
    return Response(
        content=data,
        media_type=DOCX_MEDIA_TYPE,
        headers={"Content-Disposition": f"attachment; filename=\"CV.docx\"; filename*=UTF-8''{quote(name)}.docx"},
    )
