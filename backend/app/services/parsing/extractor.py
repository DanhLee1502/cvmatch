"""① Trích xuất text từ CV (PDF/DOCX/ảnh) và chuẩn hoá text dán vào (chức năng 1.1–1.4)."""

import asyncio
import io
import zipfile

import docx
import pymupdf as fitz

from app.core.config import settings
from app.schemas.extraction import ExtractionResult
from app.services.parsing import ats_layout
from app.services.parsing.errors import ExtractionError
from app.services.parsing.ocr import ocr_document
from app.services.parsing.text_utils import garbled_ratio, normalize_text

MIN_TEXT_CHARS_PER_PAGE = 80  # ít hơn → coi là PDF scan
GARBLED_THRESHOLD = 0.02
MIN_CV_CHARS = 100
MAX_PDF_PAGES = 10

_IMAGE_TYPES = {
    b"\x89PNG": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
}


# "Bom giải nén": DOCX là file zip — file 400KB có thể chứa phần giải nén ra hàng trăm MB (python-docx đọc hết vào RAM,
# máy chủ 512MB bị tắt). Kiểm tra kích thước khai báo của từng phần TRƯỚC khi mở.
ZIP_MAX_TOTAL = 40 * 1024 * 1024
ZIP_MAX_MEMBERS = 1000
ZIP_MAX_RATIO = 150          # tỉ lệ nén bất thường (XML thật thường < 20)
ZIP_RATIO_MIN_SIZE = 1024 * 1024


def _check_zip(z: zipfile.ZipFile) -> None:
    infos = z.infolist()
    if len(infos) > ZIP_MAX_MEMBERS or sum(i.file_size for i in infos) > ZIP_MAX_TOTAL:
        raise ExtractionError("File DOCX quá lớn hoặc có cấu trúc bất thường.", 413)
    for i in infos:
        if i.file_size > ZIP_RATIO_MIN_SIZE and i.file_size > ZIP_MAX_RATIO * max(i.compress_size, 1):
            raise ExtractionError("File DOCX có cấu trúc bất thường, không xử lý được.", 413)


def detect_file_type(content: bytes, filename: str) -> str:
    """Xác định loại file bằng magic bytes (không tin đuôi file)."""
    if content.startswith(b"%PDF"):
        return "application/pdf"
    for magic, mime in _IMAGE_TYPES.items():
        if content.startswith(magic):
            return mime
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    if content.startswith(b"PK"):
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                if "word/document.xml" in z.namelist():
                    _check_zip(z)
                    return "docx"
        except zipfile.BadZipFile:
            pass
    if filename.lower().endswith(".doc"):
        raise ExtractionError("File .doc (Word cũ) chưa được hỗ trợ. Hãy lưu lại dưới dạng .docx hoặc PDF.", 415)
    raise ExtractionError("Định dạng không hỗ trợ. Hãy dùng PDF, DOCX, PNG, JPG hoặc WEBP.", 415)


async def extract_cv_file(content: bytes, filename: str) -> ExtractionResult:
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if not content:
        raise ExtractionError("File rỗng.")
    if len(content) > max_bytes:
        raise ExtractionError(f"File vượt quá {settings.max_upload_mb}MB.", 413)

    kind = detect_file_type(content, filename)
    if kind == "application/pdf":
        result = await _extract_pdf(content)
    elif kind == "docx":
        result = await asyncio.to_thread(_extract_docx, content)  # tốn CPU: không chặn các request khác
    else:
        result = await _extract_image(content, kind)

    result.source = filename
    if kind in ("application/pdf", "docx") and (name_issue := ats_layout.file_name_issue(filename)):
        result.ats_issues.append(name_issue)
    return finalize(result)


def extract_plain_text(text: str, min_chars: int = MIN_CV_CHARS, short_warning: str | None = None) -> ExtractionResult:
    return finalize(ExtractionResult(text=text, method="plain_text"), min_chars, short_warning)


def finalize(
    result: ExtractionResult, min_chars: int = MIN_CV_CHARS, short_warning: str | None = None
) -> ExtractionResult:
    """Chuẩn hoá text, đếm ký tự, cảnh báo nếu quá ngắn — dùng chung cho mọi nguồn."""
    result.text = normalize_text(result.text)
    result.char_count = len(result.text)
    if not result.text:
        raise ExtractionError("Không tìm thấy nội dung nào.")
    if result.char_count < min_chars:
        result.warnings.append(short_warning or "Nội dung khá ngắn, hãy kiểm tra xem đã trích xuất đủ chưa.")
    return result


# ---------- PDF ----------

def _is_light(srgb: int) -> bool:
    r, g, b = (srgb >> 16) & 0xFF, (srgb >> 8) & 0xFF, srgb & 0xFF
    return min(r, g, b) >= 0xF0


def _background_rects(page: fitz.Page) -> list[fitz.Rect]:
    """Vùng có nền tối/ảnh — chữ trắng nằm trên đó là chữ bình thường (vd sidebar màu)."""
    rects: list[fitz.Rect] = []
    for d in page.get_drawings():
        fill = d.get("fill")
        if fill and min(fill) < 0.94:
            rects.append(fitz.Rect(d["rect"]))
    for img in page.get_image_info():
        rects.append(fitz.Rect(img["bbox"]))
    return rects


def _is_hidden_span(span: dict, page_rect: fitz.Rect, backgrounds: list[fitz.Rect]) -> bool:
    """Chữ trắng trên nền trắng, quá nhỏ hoặc nằm ngoài trang — thủ thuật nhồi từ khoá/prompt injection."""
    bbox = fitz.Rect(span["bbox"])
    if not bbox.intersects(page_rect):
        return True
    if span.get("size", 12) < 3:
        return True
    if _is_light(span.get("color", 0)):
        return not any(bg.contains(bbox) or bg.intersects(bbox) for bg in backgrounds)
    return False


def _pdf_visible_text(doc: fitz.Document) -> tuple[str, int]:
    pages_text: list[str] = []
    hidden_chars = 0
    for page in doc:
        backgrounds = _background_rects(page)
        lines_out: list[str] = []
        for block in page.get_text("dict", sort=True)["blocks"]:
            for line in block.get("lines", []):
                parts = []
                for span in line["spans"]:
                    if _is_hidden_span(span, page.rect, backgrounds):
                        hidden_chars += len(span["text"].strip())
                    else:
                        parts.append(span["text"])
                if "".join(parts).strip():
                    lines_out.append("".join(parts))
            lines_out.append("")
        pages_text.append("\n".join(lines_out))
    return "\n".join(pages_text), hidden_chars


def _parse_pdf(content: bytes) -> tuple[str, int, int, list]:
    """Phần tốn CPU (đọc chữ, đo bố cục) — chạy ở luồng phụ để không chặn các request khác."""
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as e:
        raise ExtractionError("Không mở được file PDF (file hỏng hoặc có mật khẩu).") from e

    with doc:
        if doc.needs_pass:
            raise ExtractionError("PDF có mật khẩu. Hãy gỡ mật khẩu rồi upload lại.")
        page_count = doc.page_count
        if page_count > MAX_PDF_PAGES:
            raise ExtractionError(f"CV dài {page_count} trang, vượt giới hạn {MAX_PDF_PAGES} trang.")
        text, hidden_chars = _pdf_visible_text(doc)
        issues = ats_layout.pdf_issues(doc)
    return text, hidden_chars, page_count, issues


async def _extract_pdf(content: bytes) -> ExtractionResult:
    text, hidden_chars, page_count, issues = await asyncio.to_thread(_parse_pdf, content)

    warnings: list[str] = []
    if hidden_chars > 20:
        warnings.append(
            f"Phát hiện {hidden_chars} ký tự bị ẩn (chữ trắng/rất nhỏ/ngoài trang) và đã loại bỏ. "
            "Nhà tuyển dụng có thể coi đây là gian lận."
        )

    is_scanned = len(text.strip()) < MIN_TEXT_CHARS_PER_PAGE * page_count
    is_garbled = garbled_ratio(text) > GARBLED_THRESHOLD
    if is_scanned or is_garbled:
        reason = "PDF dạng ảnh scan" if is_scanned else "PDF bị lỗi font tiếng Việt"
        ocr_text = await ocr_document(content, "application/pdf")
        warnings.append(f"{reason} — đã dùng OCR để đọc. Hãy kiểm tra kỹ nội dung bên dưới.")
        # Bố cục của PDF scan không đo được bằng text → chỉ giữ cảnh báo scan/lỗi font và độ dài
        issues = [ats_layout.scanned_issue(False) if is_scanned else ats_layout.garbled_issue()]
        if page_count > ats_layout.MAX_PAGES_OK:
            issues.append(ats_layout.too_long_issue(page_count))
        return ExtractionResult(text=ocr_text, method="ocr", page_count=page_count, warnings=warnings,
                                ats_issues=issues)

    return ExtractionResult(text=text, method="pdf_text", page_count=page_count, warnings=warnings,
                            ats_issues=issues)


# ---------- DOCX ----------

def _extract_docx(content: bytes) -> ExtractionResult:
    try:
        document = docx.Document(io.BytesIO(content))
    except Exception as e:
        raise ExtractionError("Không mở được file DOCX.") from e

    lines: list[str] = []
    seen_cells: set[int] = set()

    def add_paragraphs(paragraphs) -> None:
        for p in paragraphs:
            if p.text.strip():
                lines.append(p.text)

    def add_tables(tables) -> None:
        # Nhiều CV dùng bảng để chia cột — đọc từng ô theo thứ tự
        for table in tables:
            for row in table.rows:
                for cell in row.cells:
                    if id(cell._tc) in seen_cells:  # ô gộp (merged) lặp lại
                        continue
                    seen_cells.add(id(cell._tc))
                    add_paragraphs(cell.paragraphs)
                    add_tables(cell.tables)

    for section in document.sections:
        add_paragraphs(section.header.paragraphs)
    add_paragraphs(document.paragraphs)
    add_tables(document.tables)

    warnings: list[str] = []
    if _has_textboxes(document):
        warnings.append("CV có text box — nội dung trong text box có thể bị thiếu hoặc sai thứ tự, hãy kiểm tra lại.")

    return ExtractionResult(text="\n".join(lines), method="docx", warnings=warnings,
                            ats_issues=ats_layout.docx_issues(document))


def _has_textboxes(document) -> bool:
    return bool(document.element.body.xpath(".//w:txbxContent"))


# ---------- Ảnh ----------

async def _extract_image(content: bytes, media_type: str) -> ExtractionResult:
    text = await ocr_document(content, media_type)
    return ExtractionResult(
        text=text,
        method="ocr",
        page_count=1,
        warnings=["CV dạng ảnh — đã dùng OCR để đọc. Hãy kiểm tra kỹ nội dung bên dưới."],
        ats_issues=[ats_layout.scanned_issue(True)],
    )
