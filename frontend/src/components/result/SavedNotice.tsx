"use client";

import { CircleCheck } from "lucide-react";
import Link from "next/link";

import { focusRing } from "@/components/ui";
import { useAuth } from "@/lib/auth";

/** Mục 6 — báo kết quả đã lưu vào lịch sử, hoặc mời khách đăng nhập để lưu. */
export function SavedNotice({ historyId }: { historyId: number | null }) {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (historyId) {
    return (
      <p className="mt-1 inline-flex items-center gap-1.5 text-sm text-success-700">
        <CircleCheck className="h-4 w-4" aria-hidden /> Đã lưu vào{" "}
        <Link href={`/history/${historyId}`} className={`rounded font-semibold underline-offset-4 hover:underline ${focusRing}`}>lịch sử</Link>
      </p>
    );
  }
  if (user) return null;
  return (
    <p className="mt-1 text-sm text-slate-600">
      <Link href="/register" className={`rounded font-semibold text-brand-700 underline-offset-4 hover:underline ${focusRing}`}>Đăng ký</Link>
      {" "}hoặc{" "}
      <Link href="/login" className={`rounded font-semibold text-brand-700 underline-offset-4 hover:underline ${focusRing}`}>đăng nhập</Link>
      {" "}để lưu kết quả này cho lần sau.
    </p>
  );
}
