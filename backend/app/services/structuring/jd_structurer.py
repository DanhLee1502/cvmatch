"""③ Cấu trúc hoá JD thành JSON bằng LLM."""

import re
import unicodedata

from app.schemas.jd import StructuredJD
from app.services.llm import client as llm
from app.services.llm.prompts import load_prompt


async def structure_jd(jd_text: str) -> StructuredJD:
    jd = await llm.complete_json(
        system=load_prompt("structure_jd"),
        user=llm.wrap_data("jd", jd_text) + "\n\nExtract the structured requirements from this JD.",
        schema=StructuredJD,
        effort="low",
    )
    # Kỹ năng mềm LLM lỡ xếp vào kỹ năng chấm điểm → chuyển sang soft_skills (không chấm)
    for field in ("required_skills", "nice_to_have_skills"):
        items = getattr(jd, field)
        jd.soft_skills += [s for s in items if is_soft_skill(s)]
        setattr(jd, field, [s for s in items if not is_soft_skill(s)])
    jd.education_requirements = merge_alternatives(jd.education_requirements)
    # Bỏ mục trùng/rỗng, giữ thứ tự
    for field in ("required_skills", "nice_to_have_skills", "responsibilities", "education_requirements", "keywords",
                  "soft_skills"):
        setattr(jd, field, _dedupe(getattr(jd, field)))
    jd.nice_to_have_skills = [s for s in jd.nice_to_have_skills if s.lower() not in {r.lower() for r in jd.required_skills}]
    return jd


_SOFT_TERMS = [
    "giao tiep", "lam viec nhom", "teamwork", "team work", "communication", "can than", "ti mi", "tu duy logic",
    "logical thinking", "chiu duoc ap luc", "chiu ap luc", "ap luc cong viec", "trung thuc", "chu dong",
    "ham hoc hoi", "nhiet tinh", "tinh than trach nhiem", "co trach nhiem", "ky nang trinh bay", "thuyet trinh", "presentation skill",
    "giai quyet van de", "problem solving", "problem-solving", "tu duy phan bien", "critical thinking", "quan ly thoi gian",
    "time management", "tinh than", "thai do", "attitude", "kien nhan", "linh hoat", "self-motivated", "proactive",
    "detail-oriented", "detail oriented", "attention to detail", "cau tien",
]
# Yêu cầu đo được dù có chữ "giao tiếp" (vd "Tiếng Anh giao tiếp tốt") → không phải kỹ năng mềm
_MEASURABLE = ["tieng anh", "english", "tieng nhat", "japanese", "tieng trung", "chinese", "tieng han", "korean",
               "toeic", "ielts", "toefl", "jlpt", "hsk", "topik", "ngoai ngu"]


MIN_SHARED_WORDS = 4


def merge_alternatives(items: list[str]) -> list[str]:
    """Gộp các mục LLM tách từ một danh sách lựa chọn thay thế nhau, nhận ra nhờ phần đầu giống nhau.

    "Tốt nghiệp ĐH các ngành Kinh tế" + "… ngành Thống kê" → "Tốt nghiệp ĐH các ngành Kinh tế, Thống kê".
    Chỉ gộp các mục LIỀN NHAU có chung ít nhất MIN_SHARED_WORDS từ đầu và khác nhau ở phần đuôi ngắn.
    """
    out: list[str] = []
    i = 0
    while i < len(items):
        words = items[i].split()
        group_tails = None
        j = i + 1
        while j < len(items):
            other = items[j].split()
            shared = 0
            while shared < min(len(words), len(other)) and words[shared].lower() == other[shared].lower():
                shared += 1
            if shared < MIN_SHARED_WORDS or len(other) - shared > 5 or len(words) - shared > 5:
                break
            if group_tails is None:
                prefix_len = shared
                group_tails = [" ".join(words[prefix_len:])]
            elif shared < prefix_len:
                break
            group_tails.append(" ".join(other[prefix_len:]))
            j += 1
        if group_tails and all(group_tails):
            head = " ".join(words[:prefix_len])
            tails = group_tails
            out.append(f"{head} {', '.join(tails[:-1])} hoặc {tails[-1]}")
            i = j
        else:
            out.append(items[i])
            i += 1
    return out


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def is_soft_skill(item: str) -> bool:
    f = _fold(item)
    if any(m in f for m in _MEASURABLE) or len(f.split()) > 8:
        return False
    return any(re.search(rf"(?<!\w){re.escape(t)}(?!\w)", f) for t in _SOFT_TERMS)


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for item in items:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out
