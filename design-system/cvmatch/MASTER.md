# CVMatch — Design System (Master)

> Nguồn: skill **ui-ux-pro-max**. Bản skill cài trên máy chỉ có `SKILL.md` (không có script tra cứu/bộ dữ liệu),
> nên hệ thống này dựng từ **bảng quy tắc ưu tiên có sẵn trong skill**, không phải kết quả tra cứu `--design-system`.
> Trang riêng có thể ghi đè trong `pages/<tên-trang>.md`.

## Định hướng
- Sản phẩm: công cụ (tool) đánh giá CV theo JD cho người tìm việc trẻ Việt Nam (sinh viên, fresher, junior).
- Phong cách (từ 08/11/2026): **Mẫu 5 — lưới màu + 3 bước**, tông **xanh da trời nhạt, sáng**. Phần đầu trang chủ
  nền lưới màu (`bg-sky-mesh`) kèm thẻ kết quả nổi, thẻ "3 bước" chồng lên; thẻ bo góc lớn (`rounded-3xl`), bóng đổ
  ánh xanh nhẹ; các trang con có ánh xanh phía trên (`bg-page-glow` trên body).
- Logo: phương án 4 — chữ C trắng ôm dấu tích V màu navy trên ô gradient xanh trời sáng (`components/Logo.tsx`,
  `app/icon.svg`, file gốc ở `design-system/cvmatch/brand/`).
- Giọng văn: tiếng Việt, xưng "bạn", ngắn gọn, khích lệ nhưng trung thực (không hứa hẹn, không bịa số liệu).

## Màu (token — không dùng mã màu trực tiếp trong component)
Khai báo trong `frontend/src/app/globals.css` (`@theme`), dùng qua class Tailwind:

| Vai trò | Token | Dùng cho |
|---|---|---|
| Thương hiệu | `brand-50 … brand-400` (#f0f9ff → #38bdf8) | Nền, mảng màu, chip chọn, viền nhạt |
| Thương hiệu đậm | `brand-600` #0284c7 · `brand-700` #0369a1 · `brand-800/900/950` | 600: viền focus, icon (≥ 3:1); 700: chữ, link (5.9:1); 950 #082f49: chữ trên nút sáng |
| Điểm nhấn | `accent-300 … 700` (xanh ngọc) | Điểm cuối gradient |
| Nút chính | `bg-cta` + `text-brand-950` | Gradient #38bdf8 → #0ea5e9 → #22d3ee, **chữ navy** (≥ 5:1). Không dùng chữ trắng trên xanh sáng |
| Thành công / Cảnh báo / Nguy hiểm | `success-*` `warning-*` `danger-*` | Đáp ứng / Một phần / Còn thiếu (giữ nguyên) |
| Trung tính | `slate-*` | Chữ phụ, viền |

- Chữ tiêu đề gradient (`.text-gradient`): brand-700 → accent-700 để vẫn đạt tương phản.
- Không truyền đạt ý nghĩa chỉ bằng màu: luôn kèm icon + chữ.
- Độ tương phản chữ ≥ 4.5:1 (chữ thường), ≥ 3:1 (chữ lớn, icon, viền focus).

## Chữ
- Font: Be Vietnam Pro (đã nạp qua `next/font`), cỡ chữ nội dung 16px (`text-base`), line-height ≥ 1.5.
- Chữ nhỏ nhất 12px (`text-xs`) chỉ cho nhãn/chip, không dùng cho đoạn văn.
- Tiêu đề trang: `text-2xl sm:text-3xl font-bold`; tiêu đề thẻ: `text-lg font-semibold`.

## Hình khối & khoảng cách
- Thẻ: `rounded-2xl` (trang chủ `rounded-3xl`) `border border-slate-200 bg-white shadow-sm`; viền ánh xanh `border-brand-100` ở trang chủ, padding `p-5 sm:p-6`.
- Chip/badge: `rounded-full px-2.5 py-0.5 text-xs font-medium ring-1`.
- Khoảng cách theo bội số 4px; giữa các thẻ `gap-6`.

## Icon
- Chỉ dùng SVG từ `lucide-react` (không emoji/ký tự ✓ ✕ ⚠ làm icon).
- Icon trang trí: `aria-hidden`; nút chỉ có icon: bắt buộc `aria-label`.
- Kích thước: 16px trong chip/dòng chữ, 20px trong nút và tiêu đề.

## Tương tác
- Vùng bấm tối thiểu 44×44px trên mobile (`min-h-11`), cách nhau ≥ 8px.
- Mọi phần tử bấm được có `focus-visible` ring (`focus-visible:ring-2 ring-brand-600 ring-offset-2`).
- Phản hồi ngay: trạng thái loading (spinner + chữ + thời gian đã chờ), disabled khi đang xử lý.
- Chuyển động 150–200ms (`transition`), không animate width/height; tôn trọng `prefers-reduced-motion`.

## Biểu mẫu
- Nhãn luôn hiển thị (không dùng placeholder làm nhãn); lỗi đặt ngay cạnh ô nhập.
- Ô bắt người dùng điền số liệu thật: nền `warning-50`, chặn nút "Sao chép" đến khi điền đủ.

## Bố cục & responsive
- Mobile-first; container `max-w-6xl px-4`; không cuộn ngang.
- Lưới 3 cột từ `lg`, 1 cột trên mobile.
- Trang con dùng `components/PageHero.tsx`: dải đầu trang `bg-sky-mesh` (nhãn nhỏ + tiêu đề + mô tả, nút phụ `heroButton`),
  nội dung chồng lên mép dưới (`-mt-16`). Phần tử đầu tiên chồng lên phải là thẻ trắng, không để chữ trần trên lưới màu.
- Thẻ: `cardSurface` trong `components/ui` (`rounded-3xl border-brand-100 bg-white shadow-lg shadow-brand-900/5`); nút bo tròn hẳn (`rounded-full`).
- Đăng nhập / đăng ký: cả trang nằm trên `bg-sky-mesh`, thẻ biểu mẫu trắng `shadow-xl`.

## Không được làm
- Emoji làm icon; chữ xám trên nền xám; chữ < 12px; bỏ focus ring; nút chỉ có icon mà không có nhãn;
  màu viết thẳng mã hex trong component; animation không tắt được.
