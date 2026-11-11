"use client";

import { Lock, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useId } from "react";

import { setConsent, useConsent } from "@/lib/consent";

const link =
  "rounded font-medium text-brand-700 underline underline-offset-4 hover:text-brand-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600";

/** Liên kết mở tab mới để không mất CV/JD đang nhập. */
export function PolicyLinks() {
  return (
    <>
      <Link href="/terms" target="_blank" rel="noopener" className={link}>Điều khoản sử dụng</Link> và{" "}
      <Link href="/privacy" target="_blank" rel="noopener" className={link}>Chính sách quyền riêng tư</Link>
    </>
  );
}

/** Ô tick đồng ý dùng chung (một lần cho cả trang web, lưu trên trình duyệt). */
export function ConsentCheckbox({ className = "" }: { className?: string }) {
  const agreed = useConsent();
  const id = useId();
  return (
    <div className={`flex items-start gap-3 ${className}`}>
      {/* Vùng bấm 44×44px bao quanh ô tick 20px */}
      <span className="-m-3 flex h-11 w-11 shrink-0 items-center justify-center">
        <input id={id} type="checkbox" checked={agreed} onChange={(e) => setConsent(e.target.checked)}
          className="h-5 w-5 cursor-pointer rounded accent-brand-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2" />
      </span>
      <label htmlFor={id} className="cursor-pointer text-sm leading-relaxed text-slate-700">
        Tôi đồng ý với <PolicyLinks />, gồm việc gửi nội dung CV/JD và câu hỏi tới dịch vụ AI
        (máy chủ ở nước ngoài) để phân tích.
      </label>
    </div>
  );
}

/** Đặt trước khu vực nhập CV: chưa đồng ý thì mọi ô nhập/nút bên trong bị khoá kèm lời nhắc. */
export function ConsentGate({ children }: { children: React.ReactNode }) {
  const agreed = useConsent();
  const hintId = useId();
  return (
    <div className="space-y-6">
      <div className={`rounded-3xl border bg-white p-4 shadow-lg shadow-brand-900/5 transition-colors sm:p-5 ${
        agreed ? "border-success-200" : "border-brand-200"}`}>
        <div className="flex items-start gap-3">
          <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-2xl ${agreed ? "bg-success-50 text-success-600" : "bg-brand-50 text-brand-700"}`}>
            <ShieldCheck className="h-5 w-5" aria-hidden />
          </span>
          <div className="min-w-0 flex-1 space-y-2">
            <p className="text-sm font-semibold text-slate-900">
              {agreed ? "Bạn đã đồng ý xử lý dữ liệu" : "Cần bạn đồng ý trước khi gửi CV"}
            </p>
            <ConsentCheckbox />
          </div>
        </div>
      </div>
      {!agreed && (
        <p id={hintId} className="flex items-center gap-2 text-sm text-slate-600" aria-live="polite">
          <Lock className="h-4 w-4 shrink-0 text-slate-500" aria-hidden /> Tick ô đồng ý ở trên để tải CV và dùng chức năng.
        </p>
      )}
      {/* inert: khoá cả vùng kéo thả dạng div (fieldset disabled chỉ khoá input/button) và bỏ khỏi thứ tự Tab */}
      <fieldset disabled={!agreed} inert={!agreed} aria-describedby={agreed ? undefined : hintId}
        className={`m-0 min-w-0 border-0 p-0 transition-opacity ${agreed ? "" : "select-none opacity-60"}`}>
        {children}
      </fieldset>
    </div>
  );
}
