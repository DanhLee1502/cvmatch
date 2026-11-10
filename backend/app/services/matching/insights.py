"""Phân tích bổ sung theo quy tắc (không gọi AI, KHÔNG tính vào điểm):

1. Từ khoá chi tiết: JD nhắc bao nhiêu lần, CV có bao nhiêu lần, nằm ở mục nào của CV, có bị nhồi không.
2. Phân mức chỗ thiếu (nghiêm trọng / đáng kể / nhỏ) và lời khuyên có nên nộp hồ sơ.
3. Dấu hiệu cần cân nhắc trong JD (lương không rõ, áp lực, văn hoá, thu tiền ứng viên, JD sơ sài).
4. Kiểm tra trình bày theo chữ: ngày tháng không thống nhất, tên mục khó nhận diện.

Nguồn ý tưởng: quy trình tối ưu ATS và phân tích JD phổ biến, đã chỉnh cho CV/JD tiếng Việt và bỏ những lời khuyên
trái nguyên tắc của CVMatch (giấu chỗ thiếu, tự thêm số liệu).
"""

import re
import unicodedata

from app.schemas.analysis import (
    ExperienceFit,
    Gap,
    JdRedFlag,
    KeywordDetail,
    Recommendation,
    RequirementResult,
)
from app.schemas.jd import StructuredJD
from app.services.matching.evidence import normalize_for_match
from app.services.matching.keywords import _variants
from app.services.matching.rubric_scorer import LEVEL_ORDER

# ---------- Chuẩn hoá ----------

def fold(text: str) -> str:
    """Bỏ dấu tiếng Việt, chữ thường (để so khớp không phụ thuộc cách gõ dấu: thỏa/thoả)."""
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn").lower()


def _fold_with_map(text: str) -> tuple[str, list[int]]:
    """Chuỗi đã bỏ dấu + vị trí ký tự gốc của từng ký tự (để cắt lại đoạn gốc khi khớp)."""
    out: list[str] = []
    pos: list[int] = []
    for i, ch in enumerate(text):
        f = fold(ch)
        out.append(f)
        pos.extend([i] * len(f))
    return "".join(out), pos


# ---------- Các mục của CV ----------

SECTION_GROUPS: dict[str, list[str]] = {
    "Tóm tắt": ["tom tat", "gioi thieu", "muc tieu", "dinh huong", "summary", "objective", "profile", "about me",
                "career objective", "professional summary", "ve toi", "ve ban than"],
    "Kinh nghiệm": ["kinh nghiem", "qua trinh lam viec", "qua trinh cong tac", "experience", "work experience",
                    "employment", "work history", "professional experience"],
    "Dự án": ["du an", "projects", "project"],
    "Học vấn": ["hoc van", "trinh do hoc van", "dao tao", "education", "academic"],
    "Kỹ năng": ["ky nang", "skills", "technical skills", "core competencies", "cong nghe", "tech stack",
                "technologies"],
    "Chứng chỉ": ["chung chi", "bang cap", "certifications", "certificates", "licenses"],
    "Thành tích": ["giai thuong", "thanh tich", "danh hieu", "awards", "achievements", "honors"],
    "Hoạt động": ["hoat dong", "tinh nguyen", "activities", "volunteer", "extracurricular"],
    "Ngoại ngữ": ["ngoai ngu", "ngon ngu", "languages"],
    "Sở thích": ["so thich", "interests", "hobbies"],
    "Người tham chiếu": ["nguoi tham chieu", "tham chieu", "references"],
    "Thông tin cá nhân": ["thong tin lien he", "thong tin ca nhan", "lien he", "contact", "personal information",
                          "personal details"],
}
HEAD = "Phần đầu"  # các dòng trước tiêu đề mục đầu tiên (họ tên, liên hệ, đôi khi là tóm tắt)
OTHER = "Mục khác"

_BULLET = re.compile(r"^\s*[-+*•●▪◦‣–·]\s+")
_HEADING_TRIM = re.compile(r"^[\s#*•\-]+|[\s:.*]+$")
# Tên mục "sáng tạo" mà ATS không nhận ra (so trên chữ đã bỏ dấu)
_CREATIVE_HEADING = re.compile(
    r"hanh trinh|cau chuyen (cua )?toi|nhung gi toi|toi la ai|toi co the|my journey|my story|what i bring|"
    r"where i'?ve been|academic pursuits|nhung dieu toi"
)


def section_group(line: str) -> str | None:
    f = _HEADING_TRIM.sub("", fold(line.strip()))
    if not f or len(f) > 45 or re.search(r"\d", f) or len(f.split()) > 6:
        return None
    for name, aliases in SECTION_GROUPS.items():
        for a in aliases:
            if f == a or f.startswith((a + " ", a + "/", a + " &", a + " va ", a + " and ")):
                return name
    return None


def _is_caps_heading(line: str) -> bool:
    t = line.strip()
    letters = [c for c in t if c.isalpha()]
    return (len(letters) >= 4 and len(t) <= 45 and len(t.split()) <= 6 and not re.search(r"[\d@|:/]", t)
            and t == t.upper() and t != t.lower() and not _BULLET.match(t))


def split_sections(cv_text: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Gán mỗi dòng CV vào một mục. Trả về ([(tên mục, dòng)], [tiêu đề mục khó nhận diện])."""
    lines = cv_text.splitlines()
    out: list[tuple[str, str]] = []
    unusual: list[str] = []
    current = HEAD
    seen_known = False
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line:
            continue
        group = section_group(line) if not _BULLET.match(line) else None
        if group:
            current, seen_known = group, True
            continue
        nxt = next((ln.strip() for ln in lines[i + 1:] if ln.strip()), "")
        short = len(line) <= 45 and not _BULLET.match(line)
        creative = short and _CREATIVE_HEADING.search(fold(line)) is not None
        # Dòng VIẾT HOA sau tiêu đề chuẩn đầu tiên, không đứng ngay trước gạch đầu dòng (tên công ty thường vậy)
        caps = seen_known and _is_caps_heading(line) and not _BULLET.match(nxt)
        if creative or caps:
            current = OTHER
            if line not in unusual:
                unusual.append(line)
            continue
        out.append((current, line))
    return out, unusual


# ---------- 1. Từ khoá chi tiết ----------

STUFF_TOTAL = 8      # một từ khoá lặp từ bấy nhiêu lần trở lên → nghi nhồi
STUFF_PER_LINE = 3   # hoặc lặp ≥ 3 lần trên cùng một dòng
_IMPORTANCE_ORDER = {"critical": 0, "important": 1, "normal": 2}


def _count(text_norm: str, variants: set[str]) -> int:
    """Số lần xuất hiện (lấy biến thể xuất hiện nhiều nhất để không đếm trùng "js"/"javascript" chồng nhau)."""
    best = 0
    for v in variants:
        v = normalize_for_match(v)
        if v:
            best = max(best, len(re.findall(rf"(?<!\w){re.escape(v)}(?!\w)", text_norm)))
    return best


def _related(keyword: str, items: list[str]) -> bool:
    k = normalize_for_match(keyword)
    for item in items:
        x = normalize_for_match(item)
        if len(x) >= 2 and len(k) >= 2 and (re.search(rf"(?<!\w){re.escape(k)}(?!\w)", x) or x == k):
            return True
    return False


def keyword_details(jd: StructuredJD, jd_text: str, cv_text: str) -> tuple[list[KeywordDetail], list[str]]:
    """Chi tiết từng từ khoá JD + cảnh báo nhồi từ khoá."""
    jd_norm = normalize_for_match(jd_text or "\n".join(
        [jd.title, *jd.required_skills, *jd.nice_to_have_skills, *jd.responsibilities, *jd.education_requirements]))
    sections, _ = split_sections(cv_text)
    section_lines = [(name, normalize_for_match(line)) for name, line in sections]

    details: list[KeywordDetail] = []
    stuffed: list[str] = []
    seen: set[str] = set()
    for kw in jd.keywords:
        key = normalize_for_match(kw)
        if not key or key in seen:
            continue
        seen.add(key)
        variants = _variants(kw)
        jd_count = max(1, _count(jd_norm, variants))  # từ khoá do AI trích từ JD nên ít nhất 1 lần
        per_line = [(name, _count(line, variants)) for name, line in section_lines]
        cv_count = sum(n for _, n in per_line)
        found_in = list(dict.fromkeys(name for name, n in per_line if n))

        if _related(kw, jd.required_skills) or jd_count >= 3:
            importance = "critical"
        elif _related(kw, jd.nice_to_have_skills) or jd_count == 2:
            importance = "important"
        else:
            importance = "normal"

        too_many = cv_count >= STUFF_TOTAL or any(n >= STUFF_PER_LINE for _, n in per_line)
        if too_many:
            stuffed.append(kw)
        if cv_count == 0:
            tip = ("Từ khoá quan trọng — nếu bạn thật sự có kỹ năng này, hãy thêm vào mục Kỹ năng và một kinh nghiệm cụ thể."
                   if importance == "critical" else "Thêm vào CV nếu bạn thật sự có kỹ năng này.")
        elif too_many:
            tip = f"Lặp lại {cv_count} lần — có thể bị coi là nhồi từ khoá. Giữ 2–4 lần ở các mục khác nhau là đủ."
        elif set(found_in) <= {"Kỹ năng", HEAD}:
            tip = "Mới chỉ liệt kê, chưa có ở kinh nghiệm hay dự án nào — nên cho thấy bạn đã dùng nó vào việc gì."
        elif importance == "critical" and cv_count == 1:
            tip = "Từ khoá quan trọng nhưng chỉ xuất hiện 1 lần — nên nhắc tự nhiên 2–4 lần (tóm tắt, kỹ năng, kinh nghiệm)."
        else:
            tip = ""
        details.append(KeywordDetail(keyword=kw, importance=importance, jd_count=jd_count, cv_count=cv_count,
                                     sections=found_in, tip=tip))

    details.sort(key=lambda d: _IMPORTANCE_ORDER[d.importance])  # sort ổn định: giữ thứ tự JD trong cùng mức
    warnings = []
    if stuffed:
        warnings.append(f"Có thể đang nhồi từ khoá: {', '.join(stuffed)} lặp lại quá nhiều. ATS hiện đại và nhà tuyển "
                        "dụng đánh giá thấp CV lặp từ máy móc — hãy để từ khoá xuất hiện tự nhiên trong kinh nghiệm.")
    return details, warnings


# ---------- 2. Phân mức chỗ thiếu + lời khuyên ----------

_MANDATORY = re.compile(r"chung chi hanh nghe|giay phep|bat buoc|license|licence|required|must")
_SEVERITY_ORDER = {"critical": 0, "major": 1, "minor": 2}


def _years(y: float) -> str:
    return f"{round(y, 1):g}".replace(".", ",")


def build_gaps(reqs: list[RequirementResult], fit: ExperienceFit) -> list[Gap]:
    gaps: list[Gap] = []
    for r in reqs:
        if r.status == "met":
            continue
        sev: str | None = None
        if r.category == "education":
            if r.status == "missing":
                sev = "critical" if _MANDATORY.search(fold(r.requirement)) else "major"
            else:
                sev = "minor"
        elif r.category == "required_skill":
            sev = "major" if r.status == "missing" else "minor"
        elif r.status == "missing":  # kỹ năng ưu tiên, trách nhiệm công việc
            sev = "minor"
        if sev:
            reason = r.note.strip() or ("CV chưa thể hiện yêu cầu này." if r.status == "missing" else "Mới đáp ứng một phần.")
            gaps.append(Gap(requirement=r.requirement, severity=sev, reason=reason))

    if fit.required_years and fit.relevant_years is not None and fit.relevant_years < fit.required_years:
        need, have = fit.required_years, fit.relevant_years
        critical = have < need * 0.5
        gaps.append(Gap(
            requirement=f"{_years(need)}+ năm kinh nghiệm",
            severity="critical" if critical else "minor",
            reason=(f"Kinh nghiệm liên quan khoảng {_years(have)} năm, chưa bằng một nửa yêu cầu." if critical else
                    f"Kinh nghiệm liên quan khoảng {_years(have)} năm, hơi thấp hơn yêu cầu — vẫn có thể nộp nếu "
                    "kinh nghiệm của bạn sát với công việc."),
        ))
    gap = _level_gap(fit)
    if gap is not None and gap <= -2:
        gaps.append(Gap(requirement="Cấp bậc", severity="major",
                        reason="Cấp bậc hiện tại thấp hơn yêu cầu từ hai bậc trở lên."))
    gaps.sort(key=lambda g: _SEVERITY_ORDER[g.severity])
    return gaps


def _level_gap(fit: ExperienceFit) -> int | None:
    if fit.jd_level not in LEVEL_ORDER or fit.cv_level not in LEVEL_ORDER:
        return None
    return LEVEL_ORDER.index(fit.cv_level) - LEVEL_ORDER.index(fit.jd_level)


def recommend(score: float, gaps: list[Gap], fit: ExperienceFit) -> Recommendation:
    critical = [g.requirement for g in gaps if g.severity == "critical"]
    level = _level_gap(fit)
    if critical:
        return Recommendation(
            level="not_yet", title="Cân nhắc kỹ trước khi nộp",
            message=f"Còn thiếu điểm mà nhà tuyển dụng thường coi là bắt buộc: {'; '.join(critical[:3])}. Nếu vẫn muốn "
                    "nộp, hãy nói thẳng trong thư xin việc cách bạn bù đắp; nếu không, nên ưu tiên vị trí phù hợp hơn.")
    if level is not None and level >= 2 and score >= 60:
        return Recommendation(
            level="overqualified", title="Bạn có thể vượt yêu cầu",
            message="Cấp bậc của bạn cao hơn mức JD tìm. Vẫn có thể nộp, nhưng nên hỏi rõ mức lương và cơ hội phát "
                    "triển, và giải thích lý do ứng tuyển trong thư xin việc.")
    if score >= 75:
        return Recommendation(level="apply_now", title="Nên nộp sớm",
                              message="CV đáp ứng phần lớn yêu cầu. Chỉnh theo gợi ý bên dưới rồi nộp sớm khi tin còn mới.")
    if score >= 60:
        return Recommendation(level="apply_with_letter", title="Nên nộp, kèm thư xin việc",
                              message="Khá phù hợp. Dùng thư xin việc để nói về những điểm còn thiếu và cách bạn bù đắp "
                                      "— nói thật, không giấu.")
    if score >= 50:
        return Recommendation(level="stretch", title="Vị trí hơi vượt sức",
                              message="Chỉ nên nộp nếu bạn thật sự muốn vị trí này. Bổ sung các kỹ năng còn thiếu và "
                                      "thể hiện rõ những kinh nghiệm liên quan nhất.")
    return Recommendation(level="not_yet", title="Chưa nên nộp",
                          message="CV còn thiếu nhiều yêu cầu chính. Nên ưu tiên vị trí phù hợp hơn hoặc bổ sung kỹ năng "
                                  "trước khi nộp.")


# ---------- 3. Dấu hiệu cần cân nhắc trong JD ----------

_FLAGS: list[tuple[str, re.Pattern[str], str]] = [
    ("scam", re.compile(r"dat coc|phi dao tao|phi ho so|phi giu cho|ung vien (?:phai |can |se )?(?:nop|dong|chuyen) (?:tien|phi)"
                        r"|mua (?:san pham|hang|goi) (?:truoc|de bat dau)"),
     "Nhà tuyển dụng đàng hoàng không thu tiền của ứng viên. Đây là dấu hiệu lừa đảo việc làm phổ biến — đừng chuyển tiền."),
    ("salary", re.compile(r"(?:luong|thu nhap|muc luong)\s*:?\s*(?:thoa thuan|canh tranh|hap dan|theo nang luc)"
                          r"|competitive salary|negotiable|salary\s*:?\s*doe\b"),
     "JD không nêu khoảng lương cụ thể — nên hỏi khoảng lương ở vòng đầu để tránh mất thời gian."),
    ("salary", re.compile(r"(?:chi|100%)\s*(?:huong\s+)?hoa hong|khong (?:co )?luong cung|commission[- ](?:only|based)"),
     "Thu nhập có thể phụ thuộc hoàn toàn vào hoa hồng — hỏi rõ lương cứng trước khi nhận việc."),
    ("workload", re.compile(r"chiu (?:duoc )?ap luc(?: cong viec)?(?: cao| lon)?|ap luc cao|high[- ]pressure"),
     "Công việc có thể nhiều áp lực — hỏi về khối lượng việc và giờ làm thực tế."),
    ("workload", re.compile(r"lam them gio|tang ca|lam ngoai gio|lam viec cuoi tuan|lam ca dem|overtime|\bot\b"),
     "Có thể phải làm thêm giờ — hỏi rõ tần suất và cách tính lương làm thêm."),
    ("workload", re.compile(r"kiem nhiem|kiem nhieu|da nhiem|wear many hats|lam nhieu viec"),
     "Phạm vi công việc rộng — hỏi rõ trách nhiệm chính để tránh ôm quá nhiều việc."),
    ("workload", re.compile(r"fast[- ]paced|hit the ground running|nhip do (?:lam viec )?nhanh|bat nhip ngay"),
     "Môi trường gấp gáp, ít thời gian làm quen — hỏi về quy trình hướng dẫn người mới."),
    ("culture", re.compile(r"nhu (?:mot )?gia dinh|like a family|work hard,? play hard|rock ?star|ninja|\bguru\b|chien binh"),
     "Cách nói này đôi khi đi kèm ranh giới công việc – đời sống mờ nhạt. Nên tìm đánh giá của nhân viên cũ."),
]
# Ngữ cảnh làm cụm từ trở nên vô hại (vd "công ty chi trả phí đào tạo")
_BENIGN_BEFORE = re.compile(r"(?:ho tro|chi tra|tai tro|mien|cong ty tra|khong thu|free|mien phi|duoc)\s*\S*\s*$")
MAX_FLAGS = 8
VAGUE_WORDS = 80


def jd_red_flags(jd_text: str, jd: StructuredJD) -> list[JdRedFlag]:
    """Dấu hiệu cần hỏi thêm/cân nhắc. Chỉ để tham khảo — không tính vào điểm."""
    flags: list[JdRedFlag] = []
    folded, pos = _fold_with_map(jd_text)
    seen: set[tuple[str, str]] = set()
    for category, pattern, note in _FLAGS:
        for m in pattern.finditer(folded):
            if category == "scam" and _BENIGN_BEFORE.search(folded[max(0, m.start() - 30):m.start()]):
                continue
            start, end = pos[m.start()], pos[m.end() - 1] + 1
            phrase = " ".join(jd_text[start:end].split())
            key = (category, note)
            if key in seen:
                continue
            seen.add(key)
            flags.append(JdRedFlag(category=category, phrase=phrase, note=note))
            break
    n_reqs = len(jd.required_skills) + len(jd.responsibilities) + len(jd.education_requirements)
    if jd_text and (len(jd_text.split()) < VAGUE_WORDS or n_reqs < 3):
        flags.append(JdRedFlag(category="vague", phrase="",
                               note="JD khá sơ sài (ít thông tin về công việc, yêu cầu hoặc quyền lợi). Nên hỏi thêm "
                                    "trước khi nộp, và cẩn thận với tin tuyển dụng không rõ công ty."))
    return flags[:MAX_FLAGS]


# ---------- 4. Trình bày: ngày tháng, tên mục ----------

_MONTH = r"(?:0?[1-9]|1[0-2])"
_YEAR = r"(?:19|20)\d{2}"
_DATE_STYLES: list[tuple[str, re.Pattern[str]]] = [
    ("Tháng M/YYYY", re.compile(rf"\b(?:thang|t)\s*\.?\s*{_MONTH}\s*[/\-.,]?\s*(?:nam\s*)?{_YEAR}\b")),
    ("tên tháng tiếng Anh", re.compile(rf"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,?\s+{_YEAR}\b")),
    ("YYYY-MM", re.compile(rf"\b{_YEAR}\s*[-/.]\s*(?:0[1-9]|1[0-2])\b(?!\s*[-/.]\s*\d)")),
    ("MM/YYYY", re.compile(rf"\b{_MONTH}\s*/\s*{_YEAR}\b")),
    ("MM-YYYY", re.compile(rf"\b{_MONTH}\s*-\s*{_YEAR}\b")),
    ("MM.YYYY", re.compile(rf"\b{_MONTH}\.{_YEAR}\b")),
]


def date_styles(cv_text: str) -> dict[str, str]:
    """Các kiểu ghi ngày tháng có trong CV → một ví dụ của mỗi kiểu (bỏ qua kiểu chỉ ghi năm)."""
    work, pos = _fold_with_map(cv_text)
    found: dict[str, str] = {}
    for name, pattern in _DATE_STYLES:
        for m in pattern.finditer(work):
            if name not in found:
                found[name] = " ".join(cv_text[pos[m.start()]:pos[m.end() - 1] + 1].split())
        work = pattern.sub(lambda m: " " * len(m.group(0)), work)  # không để kiểu sau khớp lại phần đã nhận
    return found


def format_warnings(cv_text: str) -> list[str]:
    out: list[str] = []
    styles = date_styles(cv_text)
    if len(styles) >= 2:
        examples = ", ".join(f"“{v}”" for v in list(styles.values())[:3])
        out.append(f"Ngày tháng viết theo {len(styles)} kiểu khác nhau ({examples}). Nên thống nhất một kiểu, ví dụ "
                   "03/2022 – 12/2023, để ATS tính đúng thời gian làm việc.")
    _, unusual = split_sections(cv_text)
    if unusual:
        names = ", ".join(f"“{u}”" for u in unusual[:3])
        out.append(f"Tiêu đề mục khó nhận diện: {names}. ATS dựa vào tên mục quen thuộc để chia CV — nên đổi thành "
                   "“Kinh nghiệm làm việc”, “Dự án”, “Học vấn”, “Kỹ năng”…")
    return out
