"""Kiểm tra từ khoá JD có xuất hiện nguyên văn trong CV (cách hệ thống ATS lọc CV)."""

import re

from app.schemas.analysis import KeywordCoverage
from app.services.matching.evidence import normalize_for_match
from app.services.matching.skill_normalizer import ALIASES, normalize


def _variants(keyword: str) -> set[str]:
    canonical = normalize(keyword)
    variants = {keyword.lower(), canonical.lower()}
    variants |= {alias for alias, target in ALIASES.items() if target == canonical}
    return {v for v in variants if v}


def _contains(text: str, term: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text) is not None


def keyword_coverage(keywords: list[str], cv_text: str) -> KeywordCoverage:
    cv_norm = normalize_for_match(cv_text)
    found, missing = [], []
    for kw in keywords:
        (found if any(_contains(cv_norm, normalize_for_match(v)) for v in _variants(kw)) else missing).append(kw)
    return KeywordCoverage(found=found, missing=missing)
