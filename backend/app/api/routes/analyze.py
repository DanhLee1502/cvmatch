from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.core.auth import current_user
from app.pipeline.analyze_pipeline import run_analysis
from app.schemas.analysis import AnalysisResult
from app.services.accounts import history
from app.services.accounts.auth import User
from app.api.routes.track import record_from_request

router = APIRouter()


class AnalyzeRequest(BaseModel):
    # Text đã được người dùng xem trước và chỉnh sửa (chức năng 1.6)
    cv_text: str = Field(..., min_length=1, max_length=50_000)
    jd_text: str = Field(..., min_length=1, max_length=50_000)


@router.post("", response_model=AnalysisResult)
async def analyze(req: AnalyzeRequest, request: Request, user: User | None = Depends(current_user)) -> AnalysisResult:
    """Phân tích độ phù hợp CV ↔ JD (mục 2). Đã đăng nhập → tự lưu vào lịch sử (mục 6)."""
    result = await run_analysis(req.cv_text, req.jd_text)
    if user is not None:
        result.history_id = await run_in_threadpool(history.save, user.id, req.cv_text, req.jd_text, result)
    await record_from_request(request, "analyze")  # tỉ lệ chuyển đổi trên trang quản trị (ẩn danh)
    return result
