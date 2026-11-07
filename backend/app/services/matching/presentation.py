"""Chấm phần trình bày bằng quy tắc đơn giản (không cần LLM)."""

import re

from app.schemas.analysis import ScoreItem

_BULLET = re.compile(r"^\s*[-+*]\s+\S")
_NUMBER = re.compile(r"\d")


def score_presentation(cv_text: str) -> ScoreItem:
    lines = [ln for ln in cv_text.splitlines() if ln.strip()]
    bullets = [ln for ln in lines if _BULLET.match(ln)]
    quantified = [b for b in bullets if _NUMBER.search(b)]
    words = len(cv_text.split())
    details: list[str] = []

    if len(bullets) >= 3:
        ratio = len(quantified) / len(bullets)
        bullet_score = min(1.0, ratio / 0.5) * 100
        details.append(f"{len(quantified)}/{len(bullets)} gạch đầu dòng có số liệu cụ thể")
    else:
        bullet_score = 40
        details.append("CV ít dùng gạch đầu dòng — khó đọc nhanh thành tích")

    if words < 150:
        length_score = 40
        details.append(f"CV khá ngắn ({words} từ)")
    elif words > 1500:
        length_score = 60
        details.append(f"CV khá dài ({words} từ) — nên gói gọn trong 1-2 trang")
    else:
        length_score = 100
        details.append(f"Độ dài hợp lý ({words} từ)")

    return ScoreItem(score=round(0.7 * bullet_score + 0.3 * length_score, 1), details=details)
