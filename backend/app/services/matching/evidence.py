"""Kiểm tra bằng chứng LLM trích dẫn có thật sự nằm trong CV (chống bịa)."""

import re
import unicodedata

from rapidfuzz import fuzz

FUZZY_THRESHOLD = 90
_WS = re.compile(r"\s+")
_EDGE = re.compile(r"^[\s\-•*+\"'“”‘’.,;:…]+|[\s\"'“”‘’.,;:…]+$")


def normalize_for_match(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    return _WS.sub(" ", text).strip()


def verify_quotes(quotes: list[str], cv_norm: str) -> list[str]:
    """Giữ lại các trích dẫn có trong CV (chính xác hoặc gần đúng ≥ 90%)."""
    verified: list[str] = []
    for quote in quotes:
        q = _EDGE.sub("", normalize_for_match(quote))
        if len(q) < 2:
            continue
        if q in cv_norm or (len(q) >= 12 and fuzz.partial_ratio(q, cv_norm) >= FUZZY_THRESHOLD):
            verified.append(_EDGE.sub("", quote.strip()))
    return verified
