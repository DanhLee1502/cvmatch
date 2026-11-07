"""Pydantic input models cho các tool của cvmatch_mcp.

Mọi ràng buộc (độ dài, số lượng, loại trừ lẫn nhau) đặt ở đây để SDK trả lỗi validate rõ ràng
trước khi tool chạy.
"""

from enum import Enum
from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.ranking import MAX_CANDIDATES

MAX_TEXT_CHARS = 50_000
MAX_PATH_CHARS = 1_000
MIN_JOBS, MAX_JOBS = 2, 5


class ResponseFormat(str, Enum):
    """Định dạng kết quả trả về."""

    MARKDOWN = "markdown"
    JSON = "json"


class DetailLevel(str, Enum):
    """Mức chi tiết của kết quả (giảm token cho agent)."""

    CONCISE = "concise"
    FULL = "full"


def _detail_field() -> Any:
    return Field(
        default=DetailLevel.CONCISE,
        description="'concise' (default, ~1/4 the size, enough to answer most questions) or 'full' "
        "(adds evidence quotes, notes and per-item details). Prefer concise; ask for full only when needed.",
    )


def _response_format_field() -> Any:
    return Field(
        default=ResponseFormat.MARKDOWN,
        description="Output format: 'markdown' (default, human-readable, Vietnamese) or 'json' (full structured data).",
    )


def _jd_text_field() -> Any:
    return Field(
        ...,
        min_length=1,
        max_length=MAX_TEXT_CHARS,
        description="Full job description text (Vietnamese or English). Use cvmatch_fetch_jd first if you only have a URL.",
    )


def _blank_to_none(value: str | None) -> str | None:
    return value if value and value.strip() else None


class StrictModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class CVSourceModel(StrictModel):
    """CV đưa vào bằng text HOẶC đường dẫn file — đúng một trong hai."""

    cv_required: ClassVar[bool] = True

    cv_text: str | None = Field(
        default=None,
        max_length=MAX_TEXT_CHARS,
        description="CV content as plain text. Provide exactly one of cv_text or cv_path.",
    )
    cv_path: str | None = Field(
        default=None,
        max_length=MAX_PATH_CHARS,
        description=(
            "Absolute path to a local CV file (.pdf, .docx, .png, .jpg, .jpeg, .webp), "
            r"e.g. 'C:\Users\me\Documents\cv.pdf'. Provide exactly one of cv_text or cv_path."
        ),
    )

    @model_validator(mode="after")
    def _one_cv_source(self) -> "CVSourceModel":
        self.cv_text, self.cv_path = _blank_to_none(self.cv_text), _blank_to_none(self.cv_path)
        if self.cv_text and self.cv_path:
            raise ValueError("Chỉ truyền một trong hai: cv_text hoặc cv_path, không truyền cả hai.")
        if self.cv_required and not (self.cv_text or self.cv_path):
            raise ValueError("Thiếu CV: truyền cv_text (nội dung CV) hoặc cv_path (đường dẫn tuyệt đối tới file CV).")
        return self


# ---------- 1. Trích xuất CV ----------

class ExtractCVInput(StrictModel):
    file_path: str = Field(
        ...,
        min_length=1,
        max_length=MAX_PATH_CHARS,
        description=r"Absolute path to the CV file (.pdf, .docx, .png, .jpg, .jpeg, .webp), e.g. 'D:\CVs\nguyen_van_a.pdf'.",
    )
    response_format: ResponseFormat = _response_format_field()


# ---------- 2. Lấy JD từ link ----------

class FetchJDInput(StrictModel):
    url: str = Field(
        ...,
        min_length=8,
        max_length=2_000,
        pattern=r"^https?://\S+$",
        description="Public http(s) URL of a job posting, e.g. 'https://www.topcv.vn/viec-lam/...'. "
        "Pages behind a login (LinkedIn, Facebook) are not supported.",
    )
    response_format: ResponseFormat = _response_format_field()


# ---------- 3–4. Phân tích & gợi ý ----------

class AnalyzeCVInput(CVSourceModel):
    jd_text: str = _jd_text_field()
    detail: DetailLevel = _detail_field()
    response_format: ResponseFormat = _response_format_field()


class SuggestImprovementsInput(CVSourceModel):
    jd_text: str = _jd_text_field()
    detail: DetailLevel = _detail_field()
    response_format: ResponseFormat = _response_format_field()


# ---------- 5–8. Công cụ bổ trợ ----------

class CoverLetterInput(CVSourceModel):
    jd_text: str = _jd_text_field()
    language: Literal["vi", "en"] = Field(default="vi", description="Letter language: 'vi' (Vietnamese) or 'en' (English).")
    tone: Literal["professional", "friendly", "concise"] = Field(
        default="professional", description="Writing tone: 'professional', 'friendly' or 'concise'."
    )
    company_name: str | None = Field(
        default=None, max_length=200, description="Hiring company name to address (optional), e.g. 'FPT Software'."
    )
    response_format: ResponseFormat = _response_format_field()


class InterviewQuestionsInput(CVSourceModel):
    cv_required: ClassVar[bool] = False

    jd_text: str = _jd_text_field()
    count: int = Field(default=10, ge=3, le=20, description="Number of questions to generate (3–20, default 10).")
    response_format: ResponseFormat = _response_format_field()


class CompareJobsInput(CVSourceModel):
    jd_texts: list[str] = Field(
        ...,
        min_length=MIN_JOBS,
        max_length=MAX_JOBS,
        description=f"{MIN_JOBS}–{MAX_JOBS} job description texts to compare the CV against.",
    )
    response_format: ResponseFormat = _response_format_field()

    @model_validator(mode="after")
    def _check_jds(self) -> "CompareJobsInput":
        for i, jd in enumerate(self.jd_texts, start=1):
            if not jd.strip():
                raise ValueError(f"JD thứ {i} trong jd_texts đang trống.")
            if len(jd) > MAX_TEXT_CHARS:
                raise ValueError(f"JD thứ {i} trong jd_texts dài quá {MAX_TEXT_CHARS} ký tự.")
        return self


class TranslateCVInput(CVSourceModel):
    target_language: Literal["vi", "en"] = Field(..., description="Target language: 'en' (English) or 'vi' (Vietnamese).")
    response_format: ResponseFormat = _response_format_field()


# ---------- 9. Xếp hạng ứng viên ----------

class RankCandidatesInput(StrictModel):
    jd_text: str = _jd_text_field()
    cv_paths: list[str] | None = Field(
        default=None,
        min_length=1,
        max_length=MAX_CANDIDATES,
        description=f"Absolute paths of 1–{MAX_CANDIDATES} CV files. Provide exactly one of cv_paths or cv_folder.",
    )
    cv_folder: str | None = Field(
        default=None,
        max_length=MAX_PATH_CHARS,
        description=(
            f"Absolute path of a folder of CVs (non-recursive; only .pdf/.docx/.png/.jpg/.jpeg/.webp; at most "
            f"{MAX_CANDIDATES} files). Provide exactly one of cv_paths or cv_folder."
        ),
    )
    detail: DetailLevel = _detail_field()
    response_format: ResponseFormat = _response_format_field()

    @model_validator(mode="after")
    def _one_source(self) -> "RankCandidatesInput":
        self.cv_folder = _blank_to_none(self.cv_folder)
        if self.cv_paths is not None:
            self.cv_paths = [p.strip() for p in self.cv_paths if p and p.strip()]
        if self.cv_paths and self.cv_folder:
            raise ValueError("Chỉ truyền một trong hai: cv_paths hoặc cv_folder, không truyền cả hai.")
        if not (self.cv_paths or self.cv_folder):
            raise ValueError("Thiếu CV: truyền cv_paths (danh sách đường dẫn file) hoặc cv_folder (đường dẫn thư mục).")
        return self
