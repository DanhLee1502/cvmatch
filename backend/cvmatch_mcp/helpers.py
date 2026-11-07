"""Tiện ích dùng chung: đọc file CV an toàn, chuyển lỗi service thành ToolError, báo tiến độ, xuất kết quả."""

import asyncio
import json
import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.schemas.extraction import ExtractionResult
from app.services.llm.client import LLMError
from app.services.parsing.errors import ExtractionError
from app.services.parsing.extractor import extract_cv_file, extract_plain_text

from cvmatch_mcp.inputs import ResponseFormat

log = logging.getLogger("cvmatch_mcp")

ALLOWED_EXTENSIONS = (".pdf", ".docx", ".png", ".jpg", ".jpeg", ".webp")
_ALLOWED_TEXT = ", ".join(ALLOWED_EXTENSIONS)


# ---------- Lỗi ----------

@contextmanager
def service_errors(action: str) -> Iterator[None]:
    """Chuyển lỗi của service CVMatch thành ToolError (is_error=True, message tiếng Việt cho agent đọc).

    ToolError do chính server ném ra được giữ nguyên; lỗi không lường trước được ghi log (stderr) kèm
    traceback và trả về một thông báo chung, không làm sập server.
    """
    try:
        yield
    except ToolError:
        raise
    except (ExtractionError, LLMError) as e:
        raise ToolError(e.message) from e
    except Exception as e:
        log.exception("Unexpected error while trying to %s", action)
        raise ToolError(
            f"Gặp sự cố không mong muốn khi {action} ({type(e).__name__}). "
            "Hãy thử lại; nếu vẫn lỗi, kiểm tra log (stderr) của cvmatch_mcp."
        ) from e


def _validation_reason(err: dict[str, Any]) -> str:
    ctx = err.get("ctx") or {}
    kind = err.get("type", "")
    match kind:
        case "missing":
            return "thiếu tham số bắt buộc"
        case "extra_forbidden":
            return "tham số không tồn tại (kiểm tra lại tên tham số trong schema của tool)"
        case "string_too_short":
            n = ctx.get("min_length", 1)
            return "không được để trống" if n <= 1 else f"quá ngắn (tối thiểu {n} ký tự)"
        case "string_too_long":
            return f"quá dài (tối đa {ctx.get('max_length')} ký tự)"
        case "too_short":
            return f"cần ít nhất {ctx.get('min_length')} phần tử"
        case "too_long":
            return f"chỉ được tối đa {ctx.get('max_length')} phần tử"
        case "literal_error" | "enum":
            return f"giá trị không hợp lệ, chỉ nhận {ctx.get('expected', '')}".rstrip()
        case "string_pattern_mismatch":
            return "sai định dạng (link phải bắt đầu bằng http:// hoặc https://)"
        case "greater_than_equal":
            return f"phải lớn hơn hoặc bằng {ctx.get('ge')}"
        case "less_than_equal":
            return f"phải nhỏ hơn hoặc bằng {ctx.get('le')}"
        case "int_parsing" | "int_type" | "int_from_float":
            return "phải là số nguyên"
        case "string_type":
            return "phải là chuỗi văn bản"
        case "list_type":
            return "phải là danh sách"
        case "model_type" | "dict_type" | "model_attributes_type":
            return "phải là một object"
        case "value_error":
            return str(err.get("msg", "")).removeprefix("Value error, ")
    return str(err.get("msg", "giá trị không hợp lệ"))


def validation_message(tool_name: str, exc: ValidationError) -> str:
    """Thông báo lỗi tham số bằng tiếng Việt. Chỉ nêu tên trường, không lặp lại giá trị (là dữ liệu người dùng)."""
    lines = []
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", ())]
        if loc and loc[0] == "params":
            loc = loc[1:]
        field = ".".join(loc)
        reason = _validation_reason(err)
        line = f"- {field}: {reason}" if field else f"- {reason}"
        if line not in lines:
            lines.append(line)
    return f"Tham số gọi {tool_name} không hợp lệ:\n" + "\n".join(lines)


# ---------- Đọc file CV ----------

def validate_cv_path(raw_path: str) -> Path:
    """Kiểm tra đường dẫn CV: tuyệt đối, tồn tại, là file, đúng đuôi, không vượt giới hạn dung lượng."""
    path = Path(raw_path.strip().strip('"')).expanduser()
    if not path.is_absolute():
        raise ToolError(
            f"'{raw_path}' không phải đường dẫn tuyệt đối. Hãy truyền đường dẫn đầy đủ, "
            r"vd 'C:\Users\ten\Documents\cv.pdf'."
        )
    if not path.exists():
        raise ToolError(f"Không tìm thấy file '{path}'. Hãy kiểm tra lại đường dẫn (có đúng ổ đĩa/thư mục không).")
    if not path.is_file():
        raise ToolError(f"'{path}' không phải là file (có thể là thư mục).")
    suffix = path.suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        hint = " File .doc (Word cũ) cần lưu lại thành .docx hoặc PDF." if suffix == ".doc" else ""
        raise ToolError(f"Định dạng '{suffix or '(không có đuôi)'}' không được hỗ trợ. Chỉ nhận {_ALLOWED_TEXT}.{hint}")
    size = path.stat().st_size
    if size == 0:
        raise ToolError(f"File '{path.name}' rỗng.")
    if size > settings.max_upload_mb * 1024 * 1024:
        raise ToolError(
            f"File '{path.name}' nặng {size / 1024 / 1024:.1f}MB, vượt giới hạn {settings.max_upload_mb}MB."
        )
    return path


async def read_cv_file(raw_path: str) -> ExtractionResult:
    """Đọc + trích xuất text từ file CV (PDF/DOCX/ảnh). Ném ToolError, ExtractionError hoặc LLMError."""
    path = validate_cv_path(raw_path)
    content = await asyncio.to_thread(path.read_bytes)
    result = await extract_cv_file(content, path.name)
    result.source = str(path)
    return result


async def resolve_cv(cv_text: str | None, cv_path: str | None) -> tuple[str, list[str]]:
    """Trả về (text CV, cảnh báo khi đọc) từ cv_text hoặc cv_path (input model đã đảm bảo có đúng một)."""
    result = await read_cv_file(cv_path) if cv_path else extract_plain_text(cv_text or "")
    return result.text, list(result.warnings)


# ---------- Tiến độ ----------

async def report_progress(ctx: Context | None, progress: float, total: float, message: str) -> None:
    """Báo tiến độ nếu client hỗ trợ; không bao giờ làm hỏng tool (vd khi gọi ngoài một request MCP)."""
    if ctx is None:
        return
    try:
        await ctx.report_progress(progress, total, message)
    except Exception:  # best-effort
        log.debug("Progress notification skipped", exc_info=True)


# ---------- Xuất kết quả ----------

def to_jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [to_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: to_jsonable(v) for k, v in value.items()}
    return value


def respond(response_format: ResponseFormat, payload: dict[str, Any], markdown: Callable[[], str]) -> str:
    """Một chỗ duy nhất quyết định markdown hay JSON cho mọi tool."""
    if response_format == ResponseFormat.JSON:
        return json.dumps(to_jsonable(payload), ensure_ascii=False, indent=2)
    return markdown()
