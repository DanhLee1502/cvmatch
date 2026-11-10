"""2.7 Kiểm tra bố cục ATS — phát hiện những gì khiến hệ thống lọc CV (ATS) đọc sai, chỉ bằng code.

- Theo file (PDF/DOCX/ảnh): nhiều cột, bảng, ảnh, text box, liên hệ ở header/footer, scan, lỗi font, quá dài.
- Theo nội dung chữ (mọi nguồn, kể cả CV dán): thiếu email/SĐT, thiếu các mục chuẩn.
"""

import re
import unicodedata

import pymupdf as fitz

from app.schemas.extraction import AtsIssue

MAX_PAGES_OK = 2
_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}+@[\w-]{1,63}+(?:\.[\w-]{1,63}+)++")  # possessive + có giới hạn: tránh chạy chậm O(n²) (ReDoS) với chuỗi dài không có @
_PHONE = re.compile(r"(?<![\w/])(?:\+?84|0)(?:[\s.\-()]*\d){8,10}(?![\w/])")

# Tiêu đề mục chuẩn — so khớp trên dòng ngắn, không phân biệt hoa thường
_SECTIONS = {
    "Kinh nghiệm": r"kinh nghiệm|quá trình (công tác|làm việc)|experience|employment|work history|dự án|projects?",
    "Học vấn": r"học vấn|trình độ học vấn|education|academic",
    "Kỹ năng": r"kỹ năng|skills?|công nghệ|technical|technologies",
}


def issue(code: str, severity: str, message: str, tip: str) -> AtsIssue:
    return AtsIssue(code=code, severity=severity, message=message, tip=tip)


def _pages_text(pages: list[int]) -> str:
    return ", ".join(str(p) for p in pages)


# ---------- PDF ----------

def _line_boxes(page: fitz.Page) -> list[tuple[fitz.Rect, int]]:
    """(bbox, số ký tự) của các dòng chữ nhìn thấy được trên trang."""
    out = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(s["text"] for s in line["spans"]).strip()
            if text:
                out.append((fitz.Rect(line["bbox"]) & page.rect, len(text)))
    return out


def has_multiple_columns(page: fitz.Page) -> bool:
    """Có khe dọc trống ở giữa trang, hai bên đều nhiều chữ và cùng trải dài theo chiều dọc."""
    lines = [(r, n) for r, n in _line_boxes(page) if not r.is_empty]
    if len(lines) < 8:
        return False
    width, height = page.rect.width, page.rect.height
    bins = 100
    cover = [0] * bins
    for r, _ in lines:
        for b in range(max(0, int(r.x0 / width * bins)), min(bins, int(r.x1 / width * bins) + 1)):
            cover[b] += 1
    tolerance = max(1, len(lines) // 20)  # vài dòng tràn cả trang (tiêu đề) vẫn chấp nhận
    best: tuple[int, int] | None = None
    start = None
    for b in range(15, 86):
        if cover[b] <= tolerance:
            start = b if start is None else start
            if best is None or b - start > best[1] - best[0]:
                best = (start, b)
        else:
            start = None
    if best is None or best[1] - best[0] < 1:
        return False
    gutter = (best[0] + best[1] + 1) / 2 / bins * width
    left = [(r, n) for r, n in lines if r.x1 <= gutter]
    right = [(r, n) for r, n in lines if r.x0 >= gutter]
    total = sum(n for _, n in lines)
    if len(left) < 4 or len(right) < 4:
        return False
    if min(sum(n for _, n in left), sum(n for _, n in right)) < 0.15 * total:
        return False  # bên ít chữ chỉ là ngày tháng căn phải, không phải cột
    top = max(min(r.y0 for r, _ in left), min(r.y0 for r, _ in right))
    bottom = min(max(r.y1 for r, _ in left), max(r.y1 for r, _ in right))
    return bottom - top >= 0.25 * height


def _table_count(page: fitz.Page) -> int:
    # find_tables khá chậm (~1s/trang): bảng trong PDF luôn có đường kẻ → trang không có nét vẽ nào thì bỏ qua
    drawings = page.get_drawings()
    if sum(1 for d in drawings for item in d["items"] if item[0] in ("l", "re")) < 4:
        return 0
    try:
        return len(page.find_tables().tables)
    except Exception:  # noqa: BLE001 — phát hiện bảng chỉ là gợi ý, không được làm hỏng việc đọc CV
        return 0


def _image_count(page: fitz.Page) -> int:
    area = page.rect.width * page.rect.height
    return sum(1 for img in page.get_image_info() if fitz.Rect(img["bbox"]).get_area() > 0.002 * area)


def pdf_issues(doc: fitz.Document) -> list[AtsIssue]:
    out: list[AtsIssue] = []
    multi = [p.number + 1 for p in doc if has_multiple_columns(p)]
    tables = sum(_table_count(p) for p in doc)
    images = sum(_image_count(p) for p in doc)
    if multi:
        out.append(column_issue(multi))
    if tables:
        out.append(table_issue(tables))
    if images:
        out.append(image_issue(images))
    if doc.page_count > MAX_PAGES_OK:
        out.append(too_long_issue(doc.page_count))
    return out


# ---------- DOCX ----------

def _part_text(part) -> str:
    texts = [p.text for p in part.paragraphs]
    for table in part.tables:
        for row in table.rows:
            texts += [c.text for c in row.cells]
    return "\n".join(texts)


def docx_issues(document) -> list[AtsIssue]:
    out: list[AtsIssue] = []
    body = document.element.body
    cols = [int(c) for c in body.xpath(".//w:sectPr/w:cols/@w:num") if str(c).isdigit()]
    if any(n > 1 for n in cols):
        out.append(column_issue([]))
    if body.xpath(".//w:txbxContent"):
        out.append(issue(
            "textbox", "high",
            "CV có text box. Nhiều ATS bỏ qua hoàn toàn nội dung trong text box.",
            "Chuyển nội dung trong text box ra thành đoạn văn bình thường.",
        ))
    tables = len(body.xpath(".//w:tbl"))
    if tables:
        out.append(table_issue(tables))
    images = len(body.xpath(".//a:blip"))
    if images:
        out.append(image_issue(images))
    hf = "\n".join(_part_text(part) for s in document.sections for part in (s.header, s.footer))
    if _EMAIL.search(hf) or _PHONE.search(hf):
        out.append(issue(
            "header_footer_contact", "high",
            "Email/số điện thoại nằm ở header hoặc footer. Nhiều ATS không đọc header/footer nên nhà tuyển dụng "
            "có thể không thấy thông tin liên hệ.",
            "Đưa thông tin liên hệ vào phần thân CV, ngay dưới họ tên.",
        ))
    return out


# ---------- Dùng chung ----------

def column_issue(pages: list[int]) -> AtsIssue:
    where = f" (trang {_pages_text(pages)})" if pages else ""
    return issue(
        "multi_column", "high",
        f"CV chia nhiều cột{where}. Nhiều ATS đọc theo hàng ngang nên trộn lẫn nội dung các cột.",
        "Dùng bố cục 1 cột cho Kinh nghiệm và Kỹ năng; nếu giữ 2 cột, chỉ đặt thông tin phụ (liên hệ, ngôn ngữ, "
        "sở thích) ở cột hẹp.",
    )


def table_issue(n: int) -> AtsIssue:
    return issue(
        "tables", "medium",
        f"CV dùng {n} bảng. Một số ATS bỏ qua hoặc đọc sai thứ tự nội dung trong bảng.",
        "Chuyển nội dung trong bảng thành dòng chữ hoặc gạch đầu dòng thường.",
    )


def image_issue(n: int) -> AtsIssue:
    return issue(
        "images", "low",
        f"CV có {n} hình ảnh/biểu tượng. ATS bỏ qua hình ảnh — chữ nằm trong ảnh (logo, biểu đồ kỹ năng) "
        "sẽ không được đọc.",
        "Ghi kỹ năng và trình độ bằng chữ (vd \"Tiếng Anh: TOEIC 750\") thay vì thanh/biểu đồ; ảnh chân dung "
        "thì không sao.",
    )


def too_long_issue(pages: int) -> AtsIssue:
    return issue(
        "too_long", "low",
        f"CV dài {pages} trang. Nhà tuyển dụng thường chỉ đọc lướt 1–2 trang đầu.",
        "Gói gọn trong 1 trang (sinh viên/fresher) hoặc 2 trang (có kinh nghiệm), ưu tiên nội dung liên quan JD.",
    )


def scanned_issue(is_image: bool) -> AtsIssue:
    what = "CV là file ảnh" if is_image else "CV là PDF dạng ảnh scan"
    return issue(
        "scanned", "high",
        f"{what} — ATS không đọc được chữ, CV có thể bị loại tự động dù nội dung tốt.",
        "Xuất CV ra PDF trực tiếp từ Word/Google Docs/Canva (chọn PDF có chữ, không phải ảnh).",
    )


def garbled_issue() -> AtsIssue:
    return issue(
        "garbled_font", "high",
        "PDF bị lỗi font tiếng Việt — khi trích xuất, chữ có dấu biến thành ký tự lạ. ATS sẽ đọc sai.",
        "Dùng font Unicode phổ biến (Arial, Roboto, Times New Roman…) rồi xuất lại PDF; thử bôi đen và dán "
        "chữ trong PDF ra Notepad để kiểm tra.",
    )


# ---------- Tên file ----------

# Tên chung chung (cv.pdf, untitled.docx, scan_001.pdf…) hoặc kiểu bản nháp (final, v2, copy, (1)…)
_GENERIC_NAME = re.compile(r"^(?:cv|resume|untitled|document|tai lieu|new|scan|img|image|photo|screenshot|anh|file|"
                           r"download|bai lam|my cv|cv cua toi)[\W_\d]*$")
_DRAFT_NAME = re.compile(r"final|untitled|khong (?:co )?tieu de|(?:^|[\W_])v\d+(?:$|[\W_])|copy|ban sao|\(\d+\)|(?:^|[\W_])(?:new|moi|draft|nhap|"
                         r"sua|edit)(?:$|[\W_\d])")


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn").lower()


def file_name_issue(filename: str | None) -> AtsIssue | None:
    """Tên file nhà tuyển dụng nhìn thấy khi tải CV về. Chỉ áp dụng cho PDF/DOCX (ảnh chụp không gửi đi)."""
    if not filename:
        return None
    stem = _fold(re.sub(r"\.[A-Za-z0-9]{1,5}$", "", filename.strip()))
    if not stem or not (_GENERIC_NAME.match(stem) or _DRAFT_NAME.search(stem)):
        return None
    return issue(
        "file_name", "low",
        f"Tên file “{filename}” chưa chuyên nghiệp — nhà tuyển dụng thấy tên này khi tải CV về, và dễ lẫn với "
        "CV của người khác.",
        "Đặt tên theo họ tên và vị trí, không dấu, không chữ “final”/“v2”: ví dụ Nguyen_Van_An_CV_Backend.pdf.",
    )


# ---------- Theo nội dung chữ ----------

def text_warnings(cv_text: str) -> list[str]:
    """Cảnh báo ATS dựa trên nội dung (dùng cho mọi nguồn CV, kể cả dán text)."""
    out: list[str] = []
    if not _EMAIL.search(cv_text):
        out.append("Không thấy email trong CV — nhà tuyển dụng và ATS cần email để liên hệ.")
    if not _PHONE.search(cv_text):
        out.append("Không thấy số điện thoại trong CV.")
    short_lines = [ln.strip().lower() for ln in cv_text.splitlines() if 0 < len(ln.strip()) <= 60]
    missing = [name for name, pattern in _SECTIONS.items()
               if not any(re.search(rf"(?<!\w)(?:{pattern})(?!\w)", ln) for ln in short_lines)]
    if missing:
        out.append(f"Không thấy tiêu đề mục {', '.join(missing)}. ATS dựa vào tiêu đề chuẩn để chia CV thành các "
                   "phần — nên dùng tên mục quen thuộc như \"Kinh nghiệm làm việc\", \"Học vấn\", \"Kỹ năng\".")
    return out
