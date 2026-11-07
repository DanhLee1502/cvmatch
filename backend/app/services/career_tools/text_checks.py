"""Kiểm tra bằng code cho output của LLM: số liệu bịa / bị mất, phát hiện ngôn ngữ."""

import re

# 1.000.000 · 1,5 · 40 · 2022 — dấu phân cách nghìn/thập phân được bỏ khi so sánh
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")
_VI_CHARS_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.IGNORECASE
)
_LETTER_RE = re.compile(r"[^\W\d_]")


def _normalize(token: str) -> str:
    digits = token.replace(".", "").replace(",", "")
    return digits.lstrip("0") or "0"


def find_numbers(text: str) -> list[str]:
    """Các số xuất hiện trong text (giữ nguyên dạng gốc, bỏ trùng, giữ thứ tự)."""
    seen: dict[str, None] = {}
    for m in _NUMBER_RE.finditer(text):
        seen.setdefault(m.group(), None)
    return list(seen)


def number_set(*texts: str) -> set[str]:
    return {_normalize(tok) for text in texts for tok in _NUMBER_RE.findall(text)}


def numbers_not_in(text: str, *sources: str) -> list[str]:
    """Số trong `text` không xuất hiện trong bất kỳ `sources` nào (so sánh sau khi bỏ dấu phân cách)."""
    allowed = number_set(*sources)
    return [tok for tok in find_numbers(text) if _normalize(tok) not in allowed]


def detect_language(text: str) -> str:
    """'vi' nếu text có dấu tiếng Việt đáng kể, ngược lại 'en' (text rỗng → 'vi')."""
    letters = len(_LETTER_RE.findall(text))
    if letters == 0:
        return "vi"
    return "vi" if len(_VI_CHARS_RE.findall(text)) / letters >= 0.01 else "en"


def word_count(text: str) -> int:
    return len(text.split())
