from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

ExtractMethod = Literal["pdf_text", "docx", "ocr", "plain_text", "web"]


class AtsIssue(BaseModel):
    """Vấn đề bố cục khiến hệ thống ATS đọc sai CV (mục 2.7)."""

    code: str  # multi_column | tables | images | textbox | header_footer_contact | scanned | garbled_font | too_long
    severity: Literal["high", "medium", "low"]
    message: str
    tip: str


class ExtractionResult(BaseModel):
    """Kết quả trích xuất — hiển thị cho người dùng xem trước và sửa (chức năng 1.6)."""

    text: str
    method: ExtractMethod
    char_count: int = 0
    page_count: int | None = None
    source: str | None = None  # tên file hoặc URL
    title: str | None = None  # tiêu đề trang (với JD từ link)
    warnings: list[str] = Field(default_factory=list)
    ats_issues: list[AtsIssue] = Field(default_factory=list)  # chỉ có khi đọc từ file CV


class TextInput(BaseModel):
    text: str = Field(..., min_length=1, max_length=50_000)


class UrlInput(BaseModel):
    url: HttpUrl
