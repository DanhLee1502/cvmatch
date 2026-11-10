"""Đọc kích thước ảnh từ phần đầu file (không giải mã) để chặn "bom giải nén": ảnh PNG một màu 16000×16000 chỉ
nặng vài trăm KB nhưng giải mã cần ~768MB RAM — đủ làm sập máy chủ 512MB. Gọi trước PyMuPDF / gửi ảnh đi OCR."""

import struct

_JPEG_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def image_size(data: bytes) -> tuple[int, int] | None:
    """(rộng, cao) của ảnh PNG / JPEG / WEBP / GIF; None nếu không nhận ra hoặc header hỏng."""
    try:
        if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
            return struct.unpack(">II", data[16:24])
        if data[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", data[6:10])
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            kind = data[12:16]
            if kind == b"VP8X":
                return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
            if kind == b"VP8L" and data[20] == 0x2F:
                bits = int.from_bytes(data[21:25], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
            if kind == b"VP8 ":
                w, h = struct.unpack("<HH", data[26:30])
                return w & 0x3FFF, h & 0x3FFF
            return None
        if data[:3] == b"\xff\xd8\xff":
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker == 0xFF:
                    i += 1
                    continue
                if marker in (0x01, 0xD8) or 0xD0 <= marker <= 0xD7:
                    i += 2
                    continue
                if marker in _JPEG_SOF:
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return w, h
                if marker == 0xD9:  # hết ảnh mà chưa thấy kích thước
                    return None
                i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
            return None
    except (struct.error, IndexError):
        return None
    return None


def check_pixels(data: bytes, max_pixels: int) -> tuple[int, int] | None:
    """Ảnh quá nhiều điểm ảnh → ValueError. Không đọc được kích thước → None (nơi gọi tự quyết định)."""
    size = image_size(data)
    if size and size[0] * size[1] > max_pixels:
        raise ValueError(f"image too large: {size[0]}x{size[1]}")
    return size
