/** Logo CVMatch (phương án 4 — chữ C ôm dấu tích V), tông xanh da trời sáng.
 *  Bản gốc: design-system/cvmatch/brand/cvmatch-mark.svg; favicon: app/icon.svg. Chỉ dùng useId (chạy được cả ở Server Component). */

import { useId } from "react";

export function LogoMark({ size = 32, className = "" }: { size?: number; className?: string }) {
  // Mã gradient riêng cho từng logo: nếu dùng chung một id, trình duyệt lấy bản đầu tiên trong trang —
  // bản đó có thể nằm trong vùng bị ẩn (display:none, vd thanh menu chung ở trang chủ) → mọi logo mất nền.
  const GRADIENT_ID = `cvm-logo-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`; // bỏ ký tự đặc biệt để url(#…) luôn hợp lệ
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" className={`shrink-0 ${className}`} aria-hidden focusable="false">
      <defs>
        <linearGradient id={GRADIENT_ID} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#7dd3fc" />
          <stop offset=".55" stopColor="#38bdf8" />
          <stop offset="1" stopColor="#0ea5e9" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="16" fill={`url(#${GRADIENT_ID})`} />
      <path d="M33 17.5A15 15 0 1 0 33 46.5" fill="none" stroke="#fff" strokeWidth="6.5" strokeLinecap="round" />
      <path d="M28 31.5l7.5 8.5L50 21" fill="none" stroke="#082f49" strokeWidth="6.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** Logo kèm chữ: "CV" xanh đậm + "Match" navy. */
export function Logo({ size = 32, textClass = "text-lg", light = false }: { size?: number; textClass?: string; light?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark size={size} className={`transition-transform duration-500 ease-[var(--ease-spring)] group-hover:-rotate-6 group-hover:scale-110 group-active:scale-90 ${light ? "rounded-[10px] ring-2 ring-white/40" : ""}`} />
      <span className={`font-extrabold tracking-tight transition-transform duration-300 ease-[var(--ease-out-soft)] group-hover:translate-x-0.5 ${textClass}`}>
        {light
          ? <span className="text-white">CVMatch</span>
          : <><span className="text-brand-700">CV</span><span className="text-brand-950">Match</span></>}
      </span>
    </span>
  );
}
