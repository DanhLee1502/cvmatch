"use client";

import { History, LogOut, UserRound, UserX } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { ConfirmButton } from "@/components/account/ConfirmButton";
import { RequireLogin } from "@/components/account/RequireLogin";
import { Button, Card, focusRing } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { fmtDate } from "@/types/account";

/** Mục 6 — thông tin tài khoản, đăng xuất, xoá tài khoản (kèm toàn bộ lịch sử). */
export default function AccountPage() {
  return (
    <main className="mx-auto w-full max-w-2xl px-4 py-8 sm:py-12">
      <h1 className="mb-8 flex items-center gap-2 text-2xl font-bold text-slate-900 sm:text-3xl">
        <UserRound className="h-7 w-7 text-brand-600" aria-hidden /> Tài khoản
      </h1>
      <RequireLogin what="tài khoản"><Account /></RequireLogin>
    </main>
  );
}

function Account() {
  const { user, logout, deleteAccount } = useAuth();
  const router = useRouter();
  if (!user) return null;
  return (
    <div className="space-y-6">
      <Card>
        <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-3 text-sm">
          <dt className="text-slate-500">Tên</dt><dd className="font-medium text-slate-900">{user.name || "—"}</dd>
          <dt className="text-slate-500">Email</dt><dd className="break-all font-medium text-slate-900">{user.email}</dd>
          <dt className="text-slate-500">Tham gia</dt><dd className="font-medium text-slate-900">{fmtDate(user.created_at)}</dd>
        </dl>
        <div className="mt-5 flex flex-wrap gap-2">
          <Link href="/history" className={`inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-semibold text-slate-700 hover:bg-slate-50 ${focusRing}`}>
            <History className="h-4 w-4" aria-hidden /> Lịch sử phân tích
          </Link>
          <Button variant="secondary" icon={LogOut} onClick={async () => { await logout(); router.push("/"); }}>Đăng xuất</Button>
        </div>
      </Card>

      <Card title="Xoá tài khoản" icon={UserX} className="border-danger-200">
        <p className="mb-4 text-sm leading-relaxed text-slate-600">
          Xoá vĩnh viễn tài khoản cùng <b className="text-slate-800">toàn bộ lịch sử phân tích</b> (gồm nội dung CV và JD đã lưu).
          Không thể hoàn tác.
        </p>
        <ConfirmButton label="Xoá tài khoản" confirmLabel="Xoá vĩnh viễn" question="Chắc chắn xoá tài khoản?" icon={UserX}
          onConfirm={async () => { await deleteAccount(); router.push("/"); }} />
      </Card>
    </div>
  );
}
