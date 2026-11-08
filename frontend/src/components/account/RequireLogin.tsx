"use client";

import { LockKeyhole } from "lucide-react";
import Link from "next/link";

import { focusRing } from "@/components/ui";
import { useAuth } from "@/lib/auth";

/** Hiện nội dung khi đã đăng nhập; chưa đăng nhập → lời mời đăng nhập (không chuyển trang đột ngột). */
export function RequireLogin({ children, what }: { children: React.ReactNode; what: string }) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="h-40 animate-pulse rounded-3xl bg-white/80 shadow-lg shadow-brand-900/5" aria-busy="true" aria-label="Đang tải" />;
  }
  if (!user) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 px-6 py-12 text-center">
        <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-700">
          <LockKeyhole className="h-6 w-6" aria-hidden />
        </span>
        <p className="font-semibold text-slate-900">Đăng nhập để xem {what}</p>
        <div className="flex flex-wrap justify-center gap-2">
          <Link href="/login" className={`inline-flex min-h-11 items-center rounded-xl bg-cta px-5 text-sm font-semibold text-brand-950 ${focusRing}`}>Đăng nhập</Link>
          <Link href="/register" className={`inline-flex min-h-11 items-center rounded-xl border border-slate-300 bg-white px-5 text-sm font-semibold text-slate-700 hover:bg-slate-50 ${focusRing}`}>Đăng ký</Link>
        </div>
      </div>
    );
  }
  return <>{children}</>;
}
