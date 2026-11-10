"""Giới hạn kích thước cho dữ liệu "kết quả" do trình duyệt gửi lại (vd AnalysisResult khi xin gợi ý sửa CV / hỏi
chatbot). Schema của kết quả không đặt giới hạn độ dài (vì cũng dùng cho output của AI), nên một request có thể nhét
hàng chục nghìn "yêu cầu" giả → prompt cả triệu token và vòng lặp tốn CPU. Cắt mọi danh sách / chuỗi lồng nhau."""

from pydantic import BaseModel

MAX_ITEMS = 60
MAX_STR = 1000


def _clamp(value, max_items: int, max_str: int):
    if isinstance(value, BaseModel):
        for name in type(value).model_fields:
            object.__setattr__(value, name, _clamp(getattr(value, name), max_items, max_str))
        return value
    if isinstance(value, str):
        return value[:max_str]
    if isinstance(value, list):
        return [_clamp(v, max_items, max_str) for v in value[:max_items]]
    if isinstance(value, dict):
        return {k: _clamp(v, max_items, max_str) for k, v in list(value.items())[:max_items]}
    return value


def clamp_model(model, max_items: int = MAX_ITEMS, max_str: int = MAX_STR):
    """Cắt tại chỗ rồi trả về chính model (dùng trong field_validator mode="after")."""
    return _clamp(model, max_items, max_str) if model is not None else model
