"""Mục 4 — tìm kiếm trong kho kiến thức knowledge_base/*.md bằng BM25 (Python thuần, không cần embedding).

Mỗi bài được chia theo mục "## ..."; một đoạn = tiêu đề bài + tiêu đề mục + nội dung.
So khớp trên chữ đã bỏ dấu, viết thường → gõ không dấu vẫn tìm được ("phong van" ~ "phỏng vấn").
"""

import math
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.core.config import BACKEND_DIR

KB_DIR = BACKEND_DIR / "knowledge_base"
K1, B = 1.5, 0.75
MIN_SCORE = 3.0  # thấp hơn → coi như không có tài liệu liên quan
UNIGRAM_WEIGHT = 0.4  # âm tiết đơn nhẹ hơn từ ghép
# Thuật ngữ một từ nhưng mang nghĩa rõ → giữ trọng số đầy đủ như từ ghép
KEY_TERMS = set("star xyz ats cv jd gross net offer fresher intern portfolio github linkedin pdf mentor "
                 "recruiter headhunter onboarding probation".split())
RELATIVE = 0.35  # bỏ các đoạn điểm thấp hơn 35% đoạn tốt nhất (khớp ngẫu nhiên vài từ)

# Từ rất phổ biến, không giúp phân biệt đoạn
_STOP = set("""
la cua va cac co cho de khi thi nay do mot nhung duoc voi trong khong nen ban toi em minh the nao gi
lam sao nhu ve tu hay hoac den da se dang can phai rat nhieu it hon cung chi neu vi ma o tai ra vao len
a an the of to in for and or is are be on with how what
""".split())


@dataclass(frozen=True)
class Chunk:
    source: str   # "Tên bài › Tên mục"
    text: str
    terms: tuple[str, ...]


def fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").lower()


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", fold(text))
    out = [w for w in words if w not in _STOP and len(w) > 1]
    # Cặp âm tiết liền nhau (từ ghép tiếng Việt: "phong van", "thu viec") — mang nghĩa rõ hơn âm tiết đơn,
    # vốn rất chung ("phan", "bao"…) và dễ khớp ngẫu nhiên. Bỏ cặp có từ phổ biến.
    out += [f"{a}_{b}" for a, b in zip(words, words[1:]) if a not in _STOP and b not in _STOP]
    return out


def _chunks_from(path: Path) -> list[Chunk]:
    text = path.read_text(encoding="utf-8")
    title_m = re.search(r"^# (.+)$", text, re.M)
    title = title_m.group(1).strip() if title_m else path.stem
    parts = re.split(r"^## ", text, flags=re.M)
    out = []
    for part in parts[1:]:
        heading, _, body = part.partition("\n")
        body = body.strip()
        if body:
            source = f"{title} › {heading.strip()}"
            out.append(Chunk(source=source, text=body, terms=tuple(tokenize(f"{title} {heading} {heading} {body}"))))
    return out


@lru_cache(maxsize=1)
def _index() -> tuple[list[Chunk], dict[str, float], float]:
    chunks = [c for p in sorted(KB_DIR.glob("*.md")) for c in _chunks_from(p)]
    df: dict[str, int] = {}
    for c in chunks:
        for t in set(c.terms):
            df[t] = df.get(t, 0) + 1
    n = len(chunks) or 1
    idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
    avg = sum(len(c.terms) for c in chunks) / n
    return chunks, idf, avg


def retrieve(query: str, k: int = 3) -> list[dict]:
    """Trả về tối đa k đoạn liên quan nhất: [{"source", "text", "score"}]."""
    chunks, idf, avg = _index()
    q = set(tokenize(query))
    scored = []
    for c in chunks:
        tf: dict[str, int] = {}
        for t in c.terms:
            if t in q:
                tf[t] = tf.get(t, 0) + 1
        if not tf:
            continue
        norm = K1 * (1 - B + B * len(c.terms) / avg)
        score = sum((1.0 if "_" in t or t in KEY_TERMS else UNIGRAM_WEIGHT) * idf[t] * f * (K1 + 1) / (f + norm) for t, f in tf.items())
        if score >= MIN_SCORE:
            scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    if scored:
        floor = scored[0][0] * RELATIVE
        scored = [x for x in scored if x[0] >= floor]
    return [{"source": c.source, "text": c.text, "score": round(s, 2)} for s, c in scored[:k]]


def reload() -> None:
    """Gọi sau khi sửa/thêm bài trong knowledge_base/ (không cần khởi động lại server)."""
    _index.cache_clear()
