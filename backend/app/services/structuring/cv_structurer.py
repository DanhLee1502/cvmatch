"""② Cấu trúc hoá CV thành JSON bằng LLM."""

from app.schemas.cv import StructuredCV


async def structure_cv(cv_text: str) -> StructuredCV:
    # TODO: gọi llm.client với prompts/structure_cv.md, validate bằng StructuredCV
    raise NotImplementedError
