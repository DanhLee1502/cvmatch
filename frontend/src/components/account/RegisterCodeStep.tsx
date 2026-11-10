"use client";

import { ArrowLeft, MailCheck, UserPlus } from "lucide-react";
import { useEffect, useId, useState } from "react";

import { Button, ErrorAlert, focusRing } from "@/components/ui";
import { resendRegistrationCode } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const CODE_LENGTH = 6;
const RESEND_WAIT_S = 60;

/** Bước 2 của đăng ký: nhập mã 6 số gửi tới email. Đúng mã thì tài khoản mới được tạo và đăng nhập. */
export function RegisterCodeStep({ email, password, ttlMin, onBack, onDone }: {
  email: string; password: string; ttlMin: number; onBack: () => void; onDone: () => void;
}) {
  const id = useId();
  const { verifyRegistration } = useAuth();
  const [code, setCode] = useState("");
  const [touched, setTouched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [wait, setWait] = useState(RESEND_WAIT_S);
  const [resending, setResending] = useState(false);
  const [resent, setResent] = useState(false);

  useEffect(() => {
    if (wait <= 0) return;
    const timer = setTimeout(() => setWait((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);

  const codeError = touched && code.length !== CODE_LENGTH ? `Mã gồm ${CODE_LENGTH} chữ số.` : null;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (code.length !== CODE_LENGTH) return;
    setError(null);
    setResent(false);
    setLoading(true);
    try {
      await verifyRegistration(email, code, password);
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  async function resend() {
    setError(null);
    setResent(false);
    setResending(true);
    try {
      await resendRegistrationCode(email);
      setCode("");
      setTouched(false);
      setResent(true);
      setWait(RESEND_WAIT_S);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
    } finally {
      setResending(false);
    }
  }

  const textLink = `rounded font-semibold text-brand-700 hover:underline ${focusRing}`;

  return (
    <div className="animate-fade-up space-y-4">
      <div className="flex items-start gap-3">
        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-brand-100">
          <MailCheck className="h-6 w-6" aria-hidden />
        </span>
        <div>
          <p className="font-semibold text-slate-900">Kiểm tra email của bạn</p>
          <p className="mt-1 text-sm leading-relaxed text-slate-600">
            CVMatch đã gửi mã 6 số tới <b className="break-all text-slate-900">{email}</b>. Mã có hiệu lực {ttlMin} phút.
            Không thấy thư thì bạn xem thêm mục <b>Thư rác</b>. Nếu email này đã có tài khoản, thư sẽ hướng dẫn bạn đăng nhập.
          </p>
        </div>
      </div>
      <form onSubmit={submit} noValidate className="space-y-4">
        <div className="space-y-1.5">
          <label htmlFor={`${id}-code`} className="block text-sm font-medium text-slate-700">Mã xác nhận</label>
          <input id={`${id}-code`} type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={CODE_LENGTH} value={code} autoFocus
            onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} onBlur={() => setTouched(true)}
            aria-invalid={!!codeError} aria-describedby={codeError ? `${id}-code-err` : undefined}
            className={`w-full rounded-xl border-2 bg-white py-2.5 pl-[0.5em] text-center text-3xl font-extrabold tracking-[0.5em] text-brand-950 transition-[border-color,box-shadow] duration-200 focus:outline-none focus:ring-2 ${
              codeError ? "border-danger-600 focus:ring-danger-200" : "border-slate-300 focus:border-brand-600 focus:ring-brand-200"}`} />
          {codeError && <p id={`${id}-code-err`} className="animate-msg-in text-sm text-danger-700">{codeError}</p>}
          <p className="text-sm text-slate-600" aria-live="polite">
            {resent ? "Đã gửi lại mã mới, mã cũ không còn dùng được. " : "Chưa nhận được mã? "}
            {wait > 0 ? (
              <span className="text-slate-500">Gửi lại sau {wait} giây</span>
            ) : (
              <button type="button" onClick={resend} disabled={resending} className={`inline-flex min-h-11 items-center disabled:opacity-50 ${textLink}`}>
                {resending ? "Đang gửi…" : "Gửi lại mã"}
              </button>
            )}
          </p>
        </div>
        <ErrorAlert message={error} />
        <Button type="submit" loading={loading} icon={UserPlus} className="w-full min-h-12 text-base">Xác nhận và tạo tài khoản</Button>
      </form>
      <Button variant="secondary" icon={ArrowLeft} className="w-full" onClick={onBack}>Sửa email / mật khẩu</Button>
    </div>
  );
}
