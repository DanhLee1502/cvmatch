/** Logo trợ lý CVMatch: linh vật cú (phương án 7). Bản gốc: design-system/cvmatch/brand/cvmatch-assistant-owl.svg.
 *  Kích thước theo `className` (mặc định h-9 w-9) để to theo giao diện; id gradient riêng cho mỗi logo (useId). */

import { useId } from "react";

export function AssistantMark({ className = "h-9 w-9" }: { className?: string }) {
  const id = `cvm-owl-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;
  return (
    <svg viewBox="0 0 64 64" className={`shrink-0 ${className}`} aria-hidden focusable="false">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#7dd3fc" />
          <stop offset=".55" stopColor="#38bdf8" />
          <stop offset="1" stopColor="#0ea5e9" />
        </linearGradient>
      </defs>
      <circle cx="32" cy="32" r="32" fill={`url(#${id})`} />
      <path d="M17 20.5c0-3.5 3.5-5.8 6.6-4.2L32 21l8.4-4.7c3.1-1.6 6.6.7 6.6 4.2V37c0 8.8-6.7 14.5-15 14.5S17 45.8 17 37z" fill="#082f49" />
      <circle cx="25.5" cy="32" r="6.5" fill="#fff" />
      <circle cx="38.5" cy="32" r="6.5" fill="#fff" />
      <circle cx="26.5" cy="32.5" r="3" fill="#082f49" />
      <circle cx="39.5" cy="32.5" r="3" fill="#082f49" />
      <circle cx="27.6" cy="31.3" r="1" fill="#fff" />
      <circle cx="40.6" cy="31.3" r="1" fill="#fff" />
      <path d="M30 40h4l-2 3.6z" fill="#7dd3fc" />
    </svg>
  );
}
