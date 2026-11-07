"""Chuẩn hoá text và phát hiện text bị lỗi font."""

import re
import unicodedata

_MULTI_SPACE = re.compile(r"[ \t ]+")
_MULTI_NEWLINE = re.compile(r"\n{3,}")
# Ký tự bullet hay gặp: Word/Symbol font (vùng private use), bullet Unicode, soft hyphen đầu dòng
_BULLETS = "•●▪■◦‣⁃∙·➢➔­"
_BULLET_LINE = re.compile(rf"^[ \t ]*[{_BULLETS}][ \t ]*")
_STRAY_BULLET = re.compile(rf"[{_BULLETS}]")
# Ký tự hay xuất hiện khi PDF tiếng Việt dùng font cũ (TCVN3/VNI) hoặc mapping hỏng
_MOJIBAKE = re.compile(r"[�-]|Ã.|Æ°|Ä‘")


def _normalize_bullets(text: str) -> str:
    lines = [_BULLET_LINE.sub("- ", line) for line in text.split("\n")]
    return _STRAY_BULLET.sub(" ", "\n".join(lines))


def normalize_text(text: str) -> str:
    """NFC (gộp dấu tiếng Việt tách rời), chuẩn hoá bullet, bỏ ký tự điều khiển, gọn khoảng trắng."""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _normalize_bullets(text)
    text = "".join(ch for ch in text if ch == "\n" or ch == "\t" or unicodedata.category(ch)[0] != "C")
    lines = [_MULTI_SPACE.sub(" ", line).strip() for line in text.split("\n")]
    return _MULTI_NEWLINE.sub("\n\n", "\n".join(lines)).strip()


def garbled_ratio(text: str) -> float:
    """Tỉ lệ ký tự nghi lỗi font (không tính bullet). > ~2% thường là text không đọc được."""
    text = _STRAY_BULLET.sub("", text)
    if not text:
        return 0.0
    return len(_MOJIBAKE.findall(text)) / len(text)
