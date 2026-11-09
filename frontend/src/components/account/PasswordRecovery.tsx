"use client";

import { ArrowLeft, CircleCheck, Eye, EyeOff, KeyRound, MailCheck, Send, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useId, useState } from "react";

import { Button, ErrorAlert, cardSurface, focusRing } from "@/components/ui";
import { forgotPassword, resetPassword } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const MIN_PASSWORD = 8;
const CODE_LENGTH = 6;
const RESEND_WAIT_S = 60;

const inputCls = (bad: boolean) =>
  `min-h-11 w-full rounded-xl border bg-white px-3 text-base text-slate-900 transition-[border-color,box-shadow] duration-200 focus:outline-none focus:ring-2 sm:text-sm ${
    bad ? "border-danger-600 focus:ring-danger-200" : "border-slate-300 focus:border-brand-600 focus:ring-brand-200"
  }`;
const textLink = `rounded font-semibold text-brand-700 hover:underline ${focusRing}`;

function RecoveryShell({ icon: Icon, title, desc, children }: {
  icon: LucideIcon; title: string; desc: React.ReactNode; children: React.ReactNode;
}) {
  return (
    <main className="bg-sky-mesh flex flex-1 items-center justify-center px-4 py-10 sm:py-16">
      <section className={`${cardSurface} animate-fade-up w-full max-w-md p-6 shadow-xl shadow-brand-900/10 sm:p-8`}>
        <span className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-brand-100">
          <Icon className="h-7 w-7" aria-hidden />
        </span>
        <h1 className="mt-5 text-2xl font-extrabold tracking-tight text-brand-950">{title}</h1>
        <div className="mb-6 mt-2 text-slate-600">{desc}</div>
        {children}
      </section>
    </main>
  );
}

function BackToLogin() {
  return (
    <p className="mt-5 text-center text-sm">
      <Link href="/login" className={`inline-flex min-h-11 items-center gap-1.5 ${textLink}`}>
        <ArrowLeft className="h-4 w-4" aria-hidden /> Quay lại đăng nhập
      </Link>
    </p>
  );
}

/** Quên mật khẩu: bước 1 nhập email, bước 2 nhập mã 6 số trong thư cùng mật khẩu mới. */
export function ForgotPasswordForm() {
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  if (done) return <Done />;
  if (sentTo) return <CodeStep email={sentTo} onBack={() => setSentTo(null)} onDone={() => setDone(true)} />;
  return <EmailStep onSent={setSentTo} />;
}

function EmailStep({ onSent }: { onSent: (email: string) => void }) {
  const id = useId();
  const [email, setEmail] = useState("");
  const [touched, setTouched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const valid = EMAIL.test(email.trim());
  const emailError = touched && !valid ? "Email chưa đúng định dạng (vd: ban@gmail.com)." : null;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (!valid) return;
    setError(null);
    setLoading(true);
    try {
      await forgotPassword(email.trim());
      onSent(email.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <RecoveryShell icon={KeyRound} title="Quên mật khẩu" desc="Nhập email bạn đã đăng ký, CVMatch sẽ gửi mã xác nhận gồm 6 số.">
      <form onSubmit={submit} noValidate className="space-y-4">
        <div className="space-y-1">
          <label htmlFor={`${id}-email`} className="block text-sm font-medium text-slate-700">Email</label>
          <input id={`${id}-email`} type="email" inputMode="email" autoComplete="email" required value={email}
            onChange={(e) => setEmail(e.target.value)} onBlur={() => setTouched(true)}
            aria-invalid={!!emailError} aria-describedby={emailError ? `${id}-err` : undefined} className={inputCls(!!emailError)} />
          {emailError && <p id={`${id}-err`} className="text-sm text-danger-700">{emailError}</p>}
        </div>
        <ErrorAlert message={error} />
        <Button type="submit" loading={loading} icon={Send} className="min-h-12 w-full text-base">Gửi mã xác nhận</Button>
      </form>
      <BackToLogin />
    </RecoveryShell>
  );
}

function CodeStep({ email, onBack, onDone }: { email: string; onBack: () => void; onDone: () => void }) {
  const id = useId();
  const [code, setCode] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [show, setShow] = useState(false);
  const [touched, setTouched] = useState({ code: false, next: false, confirm: false });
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

  const codeError = touched.code && code.length !== CODE_LENGTH ? `Mã gồm ${CODE_LENGTH} chữ số.` : null;
  const nextError = touched.next && next.length < MIN_PASSWORD ? `Mật khẩu cần ít nhất ${MIN_PASSWORD} ký tự.` : null;
  const confirmError = touched.confirm && confirm !== next ? "Hai lần nhập mật khẩu chưa khớp." : null;
  const valid = code.length === CODE_LENGTH && next.length >= MIN_PASSWORD && confirm === next;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched({ code: true, next: true, confirm: true });
    if (!valid) return;
    setError(null);
    setResent(false);
    setLoading(true);
    try {
      await resetPassword(email, code, next);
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
      await forgotPassword(email);
      setCode("");
      setResent(true);
      setWait(RESEND_WAIT_S);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
    } finally {
      setResending(false);
    }
  }

  const type = show ? "text" : "password";
  return (
    <RecoveryShell icon={MailCheck} title="Nhập mã xác nhận"
      desc={<>Nếu <b className="break-all text-slate-900">{email}</b> đã đăng ký CVMatch, mã 6 số sẽ tới trong vài phút. Mã có hiệu lực 10 phút. Không thấy thư thì bạn xem thêm mục <b>Thư rác</b>.</>}>
      <form onSubmit={submit} noValidate className="space-y-4">
        <div className="space-y-1">
          <label htmlFor={`${id}-code`} className="block text-sm font-medium text-slate-700">Mã xác nhận</label>
          <input id={`${id}-code`} type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={CODE_LENGTH} value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} onBlur={() => setTouched((t) => ({ ...t, code: true }))}
            aria-invalid={!!codeError} aria-describedby={codeError ? `${id}-code-err` : undefined}
            className={`${inputCls(!!codeError)} text-center text-2xl font-bold tracking-[0.5em] sm:text-2xl`} />
          {codeError && <p id={`${id}-code-err`} className="text-sm text-danger-700">{codeError}</p>}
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
        <div className="space-y-1">
          <label htmlFor={`${id}-new`} className="block text-sm font-medium text-slate-700">Mật khẩu mới</label>
          <div className="relative">
            <input id={`${id}-new`} type={type} autoComplete="new-password" value={next}
              onChange={(e) => setNext(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, next: true }))}
              aria-invalid={!!nextError} aria-describedby={`${id}-new-msg`} className={`${inputCls(!!nextError)} pr-12`} />
            <button type="button" onClick={() => setShow((s) => !s)} aria-label={show ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
              className={`absolute right-1 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 hover:text-slate-800 ${focusRing}`}>
              {show ? <EyeOff className="h-4 w-4" aria-hidden /> : <Eye className="h-4 w-4" aria-hidden />}
            </button>
          </div>
          <p id={`${id}-new-msg`} className={`text-sm ${nextError ? "text-danger-700" : "text-slate-500"}`}>
            {nextError ?? `Ít nhất ${MIN_PASSWORD} ký tự, không trùng mật khẩu dùng ở trang web khác.`}
          </p>
        </div>
        <div className="space-y-1">
          <label htmlFor={`${id}-confirm`} className="block text-sm font-medium text-slate-700">Nhập lại mật khẩu mới</label>
          <input id={`${id}-confirm`} type={type} autoComplete="new-password" value={confirm}
            onChange={(e) => setConfirm(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, confirm: true }))}
            aria-invalid={!!confirmError} aria-describedby={confirmError ? `${id}-confirm-err` : undefined} className={inputCls(!!confirmError)} />
          {confirmError && <p id={`${id}-confirm-err`} className="text-sm text-danger-700">{confirmError}</p>}
        </div>
        <ErrorAlert message={error} />
        <Button type="submit" loading={loading} icon={KeyRound} className="min-h-12 w-full text-base">Lưu mật khẩu mới</Button>
      </form>
      <Button variant="secondary" className="mt-3 w-full" onClick={onBack}>Nhập email khác</Button>
      <BackToLogin />
    </RecoveryShell>
  );
}

function Done() {
  const router = useRouter();
  const { logout } = useAuth();

  async function goToLogin() {
    // Trình duyệt này có thể đang đăng nhập bằng phiên vừa bị huỷ: xoá trạng thái cũ trước khi chuyển trang
    await logout().catch(() => {});
    router.push("/login");
  }

  return (
    <RecoveryShell icon={CircleCheck} title="Đã đổi mật khẩu" desc="Mọi thiết bị đã được đăng xuất. Hãy đăng nhập lại bằng mật khẩu mới.">
      <Button className="min-h-12 w-full text-base" onClick={goToLogin}>Đi tới đăng nhập</Button>
    </RecoveryShell>
  );
}
