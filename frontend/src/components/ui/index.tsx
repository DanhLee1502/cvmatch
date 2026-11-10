"use client";

/** Component dùng chung theo design-system/cvmatch/MASTER.md (token màu, icon SVG, vùng bấm ≥ 44px, focus ring). */

import { CircleAlert, ClipboardCheck, Copy, LoaderCircle, TriangleAlert, type LucideIcon } from "lucide-react";
import { useEffect, useState } from "react";

export const focusRing =
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";

/** Bề mặt thẻ trắng kiểu Mẫu 5: bo lớn, viền xanh rất nhạt, bóng ánh navy. */
export const cardSurface = "rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5";

type ButtonProps =React.ButtonHTMLAttributes<HTMLButtonElement> & {
  ref?: React.Ref<HTMLButtonElement>; // React 19: ref là prop thường, được chuyển xuống <button> qua ...rest
  variant?: "primary" | "secondary";
  loading?: boolean;
  icon?: LucideIcon;
};

export function Button({ variant = "primary", loading, icon: Icon, className = "", children, disabled, ...rest }: ButtonProps) {
  const base = `press inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-5 text-sm font-semibold disabled:cursor-not-allowed ${focusRing}`;
  const styles =
    variant === "primary"
      ? "group relative overflow-hidden bg-cta text-brand-950 shadow-md shadow-brand-500/25 hover:-translate-y-0.5 hover:shadow-lg hover:shadow-brand-500/30 hover:brightness-105 disabled:translate-y-0 disabled:bg-none disabled:bg-slate-300 disabled:text-slate-600 disabled:shadow-none"
      : "border border-slate-300 bg-white text-slate-700 hover:-translate-y-0.5 hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700 disabled:translate-y-0 disabled:opacity-50";
  return (
    <button type="button" disabled={disabled || loading} className={`${base} ${styles} ${className}`} {...rest}>
      {/* Vệt sáng lướt qua khi di chuột (nút chính) */}
      {variant === "primary" && (
        <span aria-hidden className="pointer-events-none absolute inset-y-0 -left-1/2 w-1/3 -skew-x-12 bg-white/50 opacity-0 transition-[left,opacity] duration-700 ease-[var(--ease-out-soft)] group-enabled:group-hover:left-[120%] group-enabled:group-hover:opacity-100" />
      )}
      {loading ? <LoaderCircle className="relative h-4 w-4 animate-spin" aria-hidden /> : Icon && <Icon className="relative h-4 w-4 transition-transform duration-300 ease-[var(--ease-spring)] group-enabled:group-hover:scale-110" aria-hidden />}
      <span className="relative">{children}</span>
    </button>
  );
}

export function Card({ title, icon: Icon, children, className = "", actions }: {
  title?: string; icon?: LucideIcon; children: React.ReactNode; className?: string; actions?: React.ReactNode;
}) {
  return (
    <section className={`${cardSurface} p-5 sm:p-7 ${className}`}>
      {(title || actions) && (
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          {title && (
            <h2 className="flex items-center gap-3 text-lg font-bold text-slate-900">
              {Icon && (
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-brand-100">
                  <Icon className="h-5 w-5" aria-hidden />
                </span>
              )}
              {title}
            </h2>
          )}
          {actions}
        </div>
      )}
      {children}
    </section>
  );
}

export function ErrorAlert({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <p key={message} role="alert" className="animate-msg-in flex items-start gap-2 rounded-xl bg-danger-50 p-3 text-sm text-danger-700 ring-1 ring-danger-200">
      <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
      {message}
    </p>
  );
}

export function WarningList({ items, title }: { items: string[]; title?: string }) {
  if (!items.length) return null;
  return (
    <div className="rounded-xl border border-warning-200 bg-warning-50 p-3 text-sm text-warning-900">
      {title && <p className="mb-1 font-semibold">{title}</p>}
      <ul className="space-y-1.5">
        {items.map((w) => (
          <li key={w} className="flex items-start gap-2">
            <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning-700" aria-hidden />
            <span>{w}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function CopyButton({ text, label = "Sao chép" }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      /* trình duyệt chặn clipboard — người dùng vẫn bôi đen để chép được */
    }
  }
  return (
    <Button variant="secondary" icon={copied ? ClipboardCheck : Copy} onClick={copy}>
      {copied ? "Đã sao chép" : label}
    </Button>
  );
}

/** Ô nhập nhiều dòng có nhãn luôn hiển thị (không dùng placeholder làm nhãn). */
export function TextArea({ label, hint, id, className = "", ...rest }: React.TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string; hint?: string; id: string;
}) {
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-slate-700">{label}</label>
      {hint && <p className="text-xs text-slate-500">{hint}</p>}
      <textarea
        id={id}
        className={`w-full resize-y rounded-xl border border-slate-300 bg-white p-3 text-base leading-relaxed text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm ${className}`}
        {...rest}
      />
    </div>
  );
}

/** Nhóm nút chọn một (segmented control) có vai trò radio cho trình đọc màn hình. */
export function Segmented<T extends string>({ label, value, options, onChange }: {
  label: string; value: T; options: { value: T; label: string }[]; onChange: (v: T) => void;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex flex-wrap gap-1 rounded-xl bg-slate-100 p-1">
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={value === o.value}
          onClick={() => onChange(o.value)}
          className={`press min-h-9 rounded-lg px-3 text-sm font-medium ${focusRing} ${
            value === o.value ? "bg-white text-brand-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
          }`}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

/** Đếm số giây đã chờ khi đang gọi AI (hiển thị tiến độ). */
export function useElapsed(running: boolean) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (!running) return;
    const start = Date.now();
    const id = setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => { clearInterval(id); setSeconds(0); };
  }, [running]);
  return seconds;
}
