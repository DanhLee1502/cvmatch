# CVMatch — Design System (Master)

> Nguồn: skill **ui-ux-pro-max**. Bản skill cài trên máy chỉ có `SKILL.md` (không có script tra cứu/bộ dữ liệu),
> nên hệ thống này dựng từ **bảng quy tắc ưu tiên có sẵn trong skill**, không phải kết quả tra cứu `--design-system`.
> Trang riêng có thể ghi đè trong `pages/<tên-trang>.md`.

## Định hướng
- Sản phẩm: công cụ (tool) đánh giá CV theo JD cho người tìm việc trẻ Việt Nam (sinh viên, fresher, junior).
- Phong cách: **hiện đại, trẻ trung, thân thiện** — nền sáng, thẻ bo góc lớn, chip dạng viên thuốc, điểm nhấn
  gradient tím → hồng cho tiêu đề/CTA chính; nội dung vẫn là trung tâm (không trang trí rườm rà).
- Giọng văn: tiếng Việt, xưng "bạn", ngắn gọn, khích lệ nhưng trung thực (không hứa hẹn, không bịa số liệu).

## Màu (token — không dùng mã màu trực tiếp trong component)
Khai báo trong `frontend/src/app/globals.css` (`@theme`), dùng qua class Tailwind:

| Vai trò | Token | Dùng cho |
|---|---|---|
| Thương hiệu | `brand-50 … brand-700` (tím indigo) | CTA, link, chip chọn, focus ring |
| Điểm nhấn | `accent-500/600` (hồng fuchsia) | Điểm cuối gradient, nhấn nhá nhỏ |
| Thành công | `success-50/100/600/700/800` | Đáp ứng, đã sửa, câu gợi ý |
| Cảnh báo | `warning-50/100/200/300/700/800/900` | Một phần, cần điền số liệu, ATS mức trung bình |
| Nguy hiểm | `danger-50/100/200/600/700` | Còn thiếu, ATS mức cao, lỗi |
| Trung tính | `slate-*` của Tailwind | Chữ, viền, nền phụ |

- Không truyền đạt ý nghĩa chỉ bằng màu: luôn kèm icon + chữ (vd chip "Còn thiếu").
- Độ tương phản chữ ≥ 4.5:1 (chữ thường), ≥ 3:1 (chữ lớn, icon).

## Chữ
- Font: Be Vietnam Pro (đã nạp qua `next/font`), cỡ chữ nội dung 16px (`text-base`), line-height ≥ 1.5.
- Chữ nhỏ nhất 12px (`text-xs`) chỉ cho nhãn/chip, không dùng cho đoạn văn.
- Tiêu đề trang: `text-2xl sm:text-3xl font-bold`; tiêu đề thẻ: `text-lg font-semibold`.

## Hình khối & khoảng cách
- Thẻ: `rounded-2xl border border-slate-200 bg-white shadow-sm`, padding `p-5 sm:p-6`.
- Chip/badge: `rounded-full px-2.5 py-0.5 text-xs font-medium ring-1`.
- Khoảng cách theo bội số 4px; giữa các thẻ `gap-6`.

## Icon
- Chỉ dùng SVG từ `lucide-react` (không emoji/ký tự ✓ ✕ ⚠ làm icon).
- Icon trang trí: `aria-hidden`; nút chỉ có icon: bắt buộc `aria-label`.
- Kích thước: 16px trong chip/dòng chữ, 20px trong nút và tiêu đề.

## Tương tác
- Vùng bấm tối thiểu 44×44px trên mobile (`min-h-11`), cách nhau ≥ 8px.
- Mọi phần tử bấm được có `focus-visible` ring (`focus-visible:ring-2 ring-brand-500 ring-offset-2`).
- Phản hồi ngay: trạng thái loading (spinner + chữ + thời gian đã chờ), disabled khi đang xử lý.
- Chuyển động 150–200ms (`transition`), không animate width/height; tôn trọng `prefers-reduced-motion`.

## Biểu mẫu
- Nhãn luôn hiển thị (không dùng placeholder làm nhãn); lỗi đặt ngay cạnh ô nhập.
- Ô bắt người dùng điền số liệu thật: nền `warning-50`, chặn nút "Sao chép" đến khi điền đủ.

## Bố cục & responsive
- Mobile-first; container `max-w-6xl px-4`; không cuộn ngang.
- Lưới 3 cột từ `lg`, 1 cột trên mobile.

## Không được làm
- Emoji làm icon; chữ xám trên nền xám; chữ < 12px; bỏ focus ring; nút chỉ có icon mà không có nhãn;
  màu viết thẳng mã hex trong component; animation không tắt được.
