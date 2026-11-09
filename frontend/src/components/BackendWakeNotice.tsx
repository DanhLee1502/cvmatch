"use client";

import { LoaderCircle } from "lucide-react";

import { useBackendWaking } from "@/lib/backend";

/** Thông báo khi máy chủ miễn phí đang khởi động lại sau thời gian không có ai dùng. */
export function BackendWakeNotice() {
  const waking = useBackendWaking();
  return (
    <div role="status" aria-live="polite" className="pointer-events-none fixed inset-x-4 top-20 z-[60] flex justify-center">
      {waking && (
        <p className="animate-pop-in flex max-w-md items-start gap-3 rounded-2xl border border-brand-200 bg-white p-4 text-sm leading-relaxed text-slate-700 shadow-2xl shadow-brand-900/20">
          <LoaderCircle className="mt-0.5 h-5 w-5 shrink-0 animate-spin text-brand-700" aria-hidden />
          <span>
            <b className="block text-slate-900">Máy chủ đang khởi động</b>
            Máy chủ miễn phí sẽ nghỉ khi lâu không có ai dùng. Thường mất khoảng 1 phút, thao tác của bạn sẽ tự chạy tiếp.
          </span>
        </p>
      )}
    </div>
  );
}
