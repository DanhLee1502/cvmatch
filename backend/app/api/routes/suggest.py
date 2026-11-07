from fastapi import APIRouter

from app.schemas.suggestion import SuggestRequest, SuggestResponse
from app.services.suggestion.suggester import suggest

router = APIRouter()


@router.post("", response_model=SuggestResponse)
async def suggest_edits(req: SuggestRequest) -> SuggestResponse:
    """Gợi ý chỉnh sửa CV (mục 3) dựa trên CV text và kết quả phân tích của /api/analyze."""
    return SuggestResponse(suggestions=await suggest(req.cv_text, req.analysis))
