"""Schema xuất CV đã sửa ra file (mục 3)."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

MAX_TOTAL_CHARS = 60_000


class CvBlock(BaseModel):
    type: Literal["name", "contact", "heading", "item", "bullet", "text", "gap"]
    text: str = Field("", max_length=3_000)


class CvExportRequest(BaseModel):
    blocks: list[CvBlock] = Field(..., min_length=1, max_length=1_500)
    title: str = Field("", max_length=200)

    @model_validator(mode="after")
    def _limit_size(self) -> "CvExportRequest":
        if sum(len(b.text) for b in self.blocks) > MAX_TOTAL_CHARS:
            raise ValueError("CV quá dài để xuất file.")
        if not any(b.text.strip() for b in self.blocks):
            raise ValueError("CV đang trống.")
        return self
