"use client";

import { UserX } from "lucide-react";
import { useRouter } from "next/navigation";
import { useId, useState } from "react";

import { Button, ErrorAlert, focusRing } from "@/components/ui";
import { useAuth } from "@/lib/auth";

/** Xoá tài khoản: phải nhập lại mật khẩu (người cầm phiên đăng nhập trên máy dùng chung không xoá được). */
export function DeleteAccount() {
  const id = useId();
  const router = useRouter();
  const { deleteAccount } = useAuth();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!password) return;
    setError(null);
    setBusy(true);
    try {
      await deleteAccount(password);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <Button variant="secondary" icon={UserX} onClick={() => setOpen(true)}
        className="hover:border-danger-200 hover:bg-danger-50 hover:text-danger-700">Xoá tài khoản</Button>
    );
  }
  return (
    <form onSubmit={submit} role="alertdialog" aria-labelledby={`${id}-q`}
      className="animate-fade-up space-y-3 rounded-2xl bg-danger-50 p-4 ring-1 ring-danger-200">
      <p id={`${id}-q`} className="text-sm font-semibold text-danger-700">Chắc chắn xoá tài khoản? Nhập mật khẩu để xác nhận.</p>
      <div className="space-y-1">
        <label htmlFor={`${id}-pw`} className="text-sm font-medium text-slate-700">Mật khẩu</label>
        <input id={`${id}-pw`} type="password" value={password} autoComplete="current-password" autoFocus
          onChange={(e) => setPassword(e.target.value)}
          className="min-h-11 w-full max-w-sm rounded-xl border border-slate-300 bg-white px-3 text-base text-slate-900 focus:border-danger-600 focus:outline-none focus:ring-4 focus:ring-danger-100 sm:text-sm" />
      </div>
      <ErrorAlert message={error} />
      <div className="flex flex-wrap gap-2">
        <button type="submit" disabled={busy || !password}
          className={`min-h-11 rounded-xl bg-danger-600 px-4 text-sm font-semibold text-white hover:bg-danger-700 disabled:opacity-60 ${focusRing}`}>
          {busy ? "Đang xoá…" : "Xoá vĩnh viễn"}
        </button>
        <button type="button" disabled={busy} onClick={() => { setOpen(false); setPassword(""); setError(null); }}
          className={`min-h-11 rounded-xl px-4 text-sm font-medium text-slate-700 hover:bg-white ${focusRing}`}>Huỷ</button>
      </div>
    </form>
  );
}
