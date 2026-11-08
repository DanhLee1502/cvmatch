"use client";

import { CircleCheck, Eye, EyeOff, KeyRound } from "lucide-react";
import { useId, useState } from "react";

import { Button, ErrorAlert, focusRing } from "@/components/ui";
import { changePassword } from "@/lib/api";

const MIN_PASSWORD = 8;

/** Đổi mật khẩu: nhập mật khẩu hiện tại + mật khẩu mới (2 lần). Thành công → các thiết bị khác bị đăng xuất. */
export function ChangePasswordForm() {
  const id = useId();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [show, setShow] = useState(false);
  const [touched, setTouched] = useState({ next: false, confirm: false });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const nextError = touched.next && next.length < MIN_PASSWORD ? `Mật khẩu mới cần ít nhất ${MIN_PASSWORD} ký tự.`
    : touched.next && next && next === current ? "Mật khẩu mới phải khác mật khẩu hiện tại." : null;
  const confirmError = touched.confirm && confirm !== next ? "Hai lần nhập mật khẩu mới chưa khớp." : null;
  const valid = current.length > 0 && next.length >= MIN_PASSWORD && next !== current && confirm === next;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched({ next: true, confirm: true });
    if (!valid) return;
    setError(null);
    setDone(false);
    setLoading(true);
    try {
      await changePassword(current, next);
      setDone(true);
      setCurrent(""); setNext(""); setConfirm("");
      setTouched({ next: false, confirm: false });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  const input = (bad: boolean) =>
    `min-h-11 w-full rounded-xl border bg-white px-3 text-base text-slate-900 focus:outline-none focus:ring-2 sm:text-sm ${
      bad ? "border-danger-600 focus:ring-danger-200" : "border-slate-300 focus:border-brand-500 focus:ring-brand-200"
    }`;
  const type = show ? "text" : "password";

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      <div className="space-y-1">
        <label htmlFor={`${id}-cur`} className="block text-sm font-medium text-slate-700">Mật khẩu hiện tại</label>
        <div className="relative">
          <input id={`${id}-cur`} type={type} autoComplete="current-password" value={current}
            onChange={(e) => setCurrent(e.target.value)} className={`${input(false)} pr-12`} />
          <button type="button" onClick={() => setShow((s) => !s)} aria-label={show ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
            className={`absolute right-1 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 hover:text-slate-800 ${focusRing}`}>
            {show ? <EyeOff className="h-4 w-4" aria-hidden /> : <Eye className="h-4 w-4" aria-hidden />}
          </button>
        </div>
      </div>
      <div className="space-y-1">
        <label htmlFor={`${id}-new`} className="block text-sm font-medium text-slate-700">Mật khẩu mới</label>
        <input id={`${id}-new`} type={type} autoComplete="new-password" value={next}
          onChange={(e) => setNext(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, next: true }))}
          aria-invalid={!!nextError} aria-describedby={`${id}-new-msg`} className={input(!!nextError)} />
        <p id={`${id}-new-msg`} className={`text-sm ${nextError ? "text-danger-700" : "text-slate-500"}`}>
          {nextError ?? `Ít nhất ${MIN_PASSWORD} ký tự, không trùng mật khẩu dùng ở trang web khác.`}
        </p>
      </div>
      <div className="space-y-1">
        <label htmlFor={`${id}-confirm`} className="block text-sm font-medium text-slate-700">Nhập lại mật khẩu mới</label>
        <input id={`${id}-confirm`} type={type} autoComplete="new-password" value={confirm}
          onChange={(e) => setConfirm(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, confirm: true }))}
          aria-invalid={!!confirmError} aria-describedby={confirmError ? `${id}-confirm-err` : undefined}
          className={input(!!confirmError)} />
        {confirmError && <p id={`${id}-confirm-err`} className="text-sm text-danger-700">{confirmError}</p>}
      </div>

      <ErrorAlert message={error} />
      {done && (
        <p role="status" className="flex items-start gap-2 rounded-xl bg-success-50 p-3 text-sm text-success-800 ring-1 ring-success-200">
          <CircleCheck className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          Đã đổi mật khẩu. Các thiết bị khác đã bị đăng xuất; thiết bị này vẫn đăng nhập.
        </p>
      )}
      <Button type="submit" loading={loading} icon={KeyRound}>Đổi mật khẩu</Button>
    </form>
  );
}
