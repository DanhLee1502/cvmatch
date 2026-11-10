"""Che thông tin cá nhân trước khi gửi CV cho LLM khi xếp hạng (công bằng + quyền riêng tư).

Bỏ họ tên (dòng đầu CV hoặc nhãn "Họ tên:"), email, số điện thoại và các trường không liên quan tới năng lực mà dễ gây thiên kiến:
ngày sinh/tuổi, giới tính, tình trạng hôn nhân, quê quán, dân tộc, tôn giáo, ngoại hình, ảnh, số giấy tờ.
Chỉ che "Nhãn: giá trị" (cần dấu ':' hoặc '-') để tránh xoá nhầm nội dung kinh nghiệm.
"""

import re
import unicodedata

EMAIL_TOKEN = "[email đã ẩn]"
PHONE_TOKEN = "[SĐT đã ẩn]"
FIELD_TOKEN = "[đã ẩn]"

_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}+@[\w-]{1,63}+(?:\.[\w-]{1,63}+)++")  # possessive + có giới hạn: tránh chạy chậm O(n²) (ReDoS) với chuỗi dài không có @

# Chuỗi số có thể là SĐT: bắt đầu bằng + hoặc chữ số, cho phép khoảng trắng . - ( ) ở giữa
_PHONE_CANDIDATE = re.compile(r"(?<![\w+/])\+?\(?\d[\d\s.\-()]{6,18}\d(?![\w/])")

_LABELS = [
    # Tiếng Việt
    "ngày tháng năm sinh", "ngày sinh", "năm sinh", "sinh ngày", "nơi sinh", "tuổi",
    "giới tính", "tình trạng hôn nhân", "tình trạng gia đình", "hôn nhân",
    "quê quán", "nguyên quán", "quê", "dân tộc", "tôn giáo", "chiều cao", "cân nặng",
    "ảnh đại diện", "ảnh chân dung", "ảnh thẻ", "ảnh", "cmnd", "cccd", "căn cước",
    # Không dấu
    "ngay sinh", "nam sinh", "gioi tinh", "tinh trang hon nhan", "hon nhan", "que quan",
    # Tiếng Anh
    "date of birth", "birth date", "birthday", "d.o.b", "dob", "born", "age", "gender", "sex",
    "marital status", "hometown", "home town", "place of birth", "religion", "ethnicity",
    "height", "weight", "photo",
]
_LABEL_ALT = "|".join(re.escape(label) for label in sorted(_LABELS, key=len, reverse=True))
# Giá trị kéo dài tới dấu phân cách (| ; •), hết dòng, hoặc nhãn kế tiếp dạng "Một vài từ:"
_FIELD = re.compile(
    rf"(?<!\w)(?:{_LABEL_ALT})[ \t]*(?:[:：]|[ \t][-–][ \t])[ \t]*(?:[^\n|;•]+?)?"
    r"(?=[ \t]*(?:[|;•]|$)|[ \t]+\w+(?:[ \t]+\w+){0,3}[ \t]*[:：])",
    re.IGNORECASE | re.MULTILINE,
)
_ONLY_REDACTED = re.compile(
    rf"^[\s|;•\-,]*(?:(?:{re.escape(FIELD_TOKEN)}|{re.escape(EMAIL_TOKEN)}|{re.escape(PHONE_TOKEN)})[\s|;•\-,]*)+$"
)


def _phone_sub(m: re.Match) -> str:
    raw = m.group(0)
    digits = re.sub(r"\D", "", raw)
    if not 9 <= len(digits) <= 13:
        return raw
    # SĐT VN bắt đầu bằng 0 hoặc 84; số quốc tế có dấu +
    if raw.startswith("+") or digits.startswith(("0", "84")):
        return PHONE_TOKEN
    return raw


# ---------- Họ tên ứng viên ----------
NAME_TOKEN = "[tên đã ẩn]"

_VN_SURNAMES = {
    "nguyen", "tran", "le", "pham", "hoang", "huynh", "phan", "vu", "vo", "dang", "bui", "do", "ho", "ngo",
    "duong", "ly", "dao", "doan", "vuong", "trinh", "truong", "lam", "phung", "mai", "to", "ha", "ta", "chau",
    "luong", "dinh", "cao", "quach", "tang", "thai", "la", "kieu", "luu", "diep", "trieu", "dam", "chu", "luc",
    "mac", "tong", "tu", "hua", "khuc", "nong", "au", "lo", "kim", "giang", "ton", "lai", "quan", "thach",
}
# Từ cho thấy dòng đầu là chức danh/tiêu đề chứ không phải tên người
_NOT_NAME_WORDS = {
    "cv", "resume", "curriculum", "vitae", "profile", "developer", "engineer", "manager", "designer", "analyst",
    "intern", "specialist", "consultant", "architect", "lead", "senior", "junior", "fresher", "backend",
    "frontend", "fullstack", "software", "data", "tester", "qa", "marketing", "sales", "accountant",
    "kinh", "nghiem", "thong", "tin", "ho", "so", "ung", "vien", "lap", "trinh", "nhan", "ky", "su",
}
_NAME_LABEL = re.compile(
    r"^[ \t\-•*]*(?:họ và tên|họ tên|ho va ten|ho ten|full name|candidate name|name|tên)[ \t]*[:：][ \t]*"
    r"([^\n|;•,]+?)[ \t]*(?=[|;•,]|$)",
    re.IGNORECASE | re.MULTILINE,
)
_HEADER_SPLIT = re.compile(r"\s+[—–\-|]\s+|\s*[|,]\s*")


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def _looks_like_name(candidate: str) -> bool:
    words = candidate.split()
    if not 2 <= len(words) <= 5 or not all(w.isalpha() and w[0].isupper() for w in words):
        return False
    folded = [_fold(w) for w in words]
    if folded[0] in _VN_SURNAMES:
        return not any(f in _NOT_NAME_WORDS - _VN_SURNAMES for f in folded)
    return len(words) <= 4 and not any(f in _NOT_NAME_WORDS for f in folded)


def find_names(text: str) -> list[str]:
    """Họ tên ứng viên: giá trị của nhãn "Họ tên:/Name:" và tên ở dòng đầu CV (nếu giống tên người)."""
    names = [m.group(1).strip() for m in _NAME_LABEL.finditer(text) if m.group(1).strip()]
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    if first:
        head = _HEADER_SPLIT.split(first, maxsplit=1)[0].strip()
        if _looks_like_name(head):
            names.append(head)
    return list(dict.fromkeys(n for n in names if len(n) >= 4))


def redact_names(text: str) -> str:
    for name in sorted(find_names(text), key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", NAME_TOKEN, text, flags=re.IGNORECASE)
    return text


def redact_pii(text: str) -> str:
    text = redact_names(text)
    text = _EMAIL.sub(EMAIL_TOKEN, text)
    text = _PHONE_CANDIDATE.sub(_phone_sub, text)
    text = _FIELD.sub(FIELD_TOKEN, text)
    # Dòng chỉ còn toàn thông tin đã che thì bỏ hẳn
    lines = [line for line in text.split("\n") if not _ONLY_REDACTED.match(line)]
    return "\n".join(lines).strip()
