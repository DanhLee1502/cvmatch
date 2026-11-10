import Link from "next/link";

// Không import từ @/components/ui ("use client") — đây là server component
const focusRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";

/** Chân trang: link Điều khoản sử dụng và Chính sách quyền riêng tư (bắt buộc khi chạy thật — xem docs/DEPLOY.md). */
export function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-brand-100 bg-white/70">
      {/* pr lớn để chữ không nằm dưới nút trợ lý chat cố định ở góc phải */}
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-6 pr-40 text-sm text-slate-500">
        <span>© CVMatch · Dự án cá nhân, phi lợi nhuận</span>
        <Link href="/cam-nang" className={`inline-flex min-h-11 items-center rounded font-medium text-slate-600 hover:text-brand-700 ${focusRing}`}>
          Cẩm nang
        </Link>
        <Link href="/about" className={`inline-flex min-h-11 items-center rounded font-medium text-slate-600 hover:text-brand-700 ${focusRing}`}>
          Giới thiệu
        </Link>
        <Link href="/terms" className={`inline-flex min-h-11 items-center rounded font-medium text-slate-600 hover:text-brand-700 ${focusRing}`}>
          Điều khoản sử dụng
        </Link>
        <Link href="/privacy" className={`inline-flex min-h-11 items-center rounded font-medium text-slate-600 hover:text-brand-700 ${focusRing}`}>
          Quyền riêng tư
        </Link>
        <span>Kết quả do AI tạo ra, chỉ mang tính tham khảo.</span>
      </div>
    </footer>
  );
}
