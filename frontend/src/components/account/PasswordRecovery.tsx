"use client";

import { ArrowLeft, ArrowRight, CircleCheck, Eye, EyeOff, KeyRound, MailCheck, Send, ShieldCheck, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useId, useState } from "react";

import { Button, ErrorAlert, cardSurface, focusRing } from "@/components/ui";
import { forgotPassword, resetPassword, verifyResetCode } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const MIN_PASSWORD = 8;
const CODE_LENGTH = 6;
const RESEND_WAIT_S = 60;
const STEPS = 3;

const inputCls = (bad: boolean) =>
  `min-h-12 w-full rounded-xl border-2 bg-white px-3.5 text-base text-slate-900 transition-[border-color,box-shadow] duration-200 focus:outline-none focus:ring-2 ${
    bad ? "border-danger-600 focus:ring-danger-200" : "border-slate-300 focus:border-brand-600 focus:ring-brand-200"
  }`;
const labelCls = "block text-[0.9375rem] font-semibold text-slate-800";
const hintCls = "text-sm";
const mainButton = "min-h-12 w-full !text-base [&_svg]:h-5 [&_svg]:w-5"; // ! vì Button có sẵn text-sm, cùng cấp ưu tiên
const textLink = `rounded font-semibold text-brand-700 hover:underline ${focusRing}`;

/** Khung chung: nền lưới màu, một thẻ trắng lớn ở giữa, thanh tiến độ khi đang ở một trong ba bước. */
function RecoveryShell({ icon: Icon, title, desc, step, children }: {
  icon: LucideIcon; title: string; desc: React.ReactNode; step?: number; children: React.ReactNode;
}) {
  return (
    <main className="bg-sky-mesh flex flex-1 items-center justify-center px-4 py-10 sm:py-16">
      <section key={title} className={`${cardSurface} animate-fade-up w-full max-w-lg p-6 shadow-xl shadow-brand-900/10 sm:p-9`}>
        {step && (
          <div className="mb-6">
            <p className="text-sm font-semibold text-brand-700">Bước {step}/{STEPS}</p>
            <div className="mt-1.5 flex gap-1.5" aria-hidden>
              {Array.from({ length: STEPS }, (_, i) => (
                <span key={i} className={`h-1.5 flex-1 rounded-full transition-colors duration-500 ${i < step ? "bg-brand-500" : "bg-brand-100"}`} />
              ))}
            </div>
          </div>
        )}
        <span className="grid h-15 w-15 place-items-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-brand-100">
          <Icon className="h-8 w-8" aria-hidden />
        </span>
        <h1 className="mt-5 text-2xl font-extrabold tracking-tight text-brand-950 sm:text-[1.6875rem]">{title}</h1>
        <div className="mb-6 mt-2 text-[0.9375rem] leading-relaxed text-slate-600">{desc}</div>
        {children}
      </section>
    </main>
  );
}

function BackToLogin() {
  return (
    <p className="mt-4 text-center text-sm">
      <Link href="/login" className={`inline-flex min-h-11 items-center gap-1.5 ${textLink}`}>
        <ArrowLeft className="h-4 w-4" aria-hidden /> Quay lại đăng nhập
      </Link>
    </p>
  );
}

/** Quên mật khẩu: nhập email → nhập mã 6 số (đúng mới sang bước sau) → đặt mật khẩu mới. */
export function ForgotPasswordForm() {
  const [email, setEmail] = useState<string | null>(null);
  const [code, setCode] = useState<string | null>(null);
  const [codeError, setCodeError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  if (done) return <Done />;
  if (email && code) {
    return (
      <PasswordStep email={email} code={code} onDone={() => setDone(true)}
        onCodeRejected={(message) => { setCode(null); setCodeError(message); }} />
    );
  }
  if (email) {
    return (
      <CodeStep email={email} initialError={codeError} onBack={() => { setEmail(null); setCodeError(null); }}
        onVerified={(value) => { setCode(value); setCodeError(null); }} />
    );
  }
  return <EmailStep onSent={setEmail} />;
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
    <RecoveryShell step={1} icon={KeyRound} title="Quên mật khẩu" desc="Nhập email bạn đã đăng ký, CVMatch sẽ gửi mã xác nhận gồm 6 số.">
      <form onSubmit={submit} noValidate className="space-y-4">
        <div className="space-y-1.5">
          <label htmlFor={`${id}-email`} className={labelCls}>Email</label>
          <input id={`${id}-email`} type="email" inputMode="email" autoComplete="email" required value={email}
            onChange={(e) => setEmail(e.target.value)} onBlur={() => setTouched(true)}
            aria-invalid={!!emailError} aria-describedby={emailError ? `${id}-err` : undefined} className={inputCls(!!emailError)} />
          {emailError && <p id={`${id}-err`} className={`${hintCls} text-danger-700`}>{emailError}</p>}
        </div>
        <ErrorAlert message={error} />
        <Button type="submit" loading={loading} icon={Send} className={mainButton}>Gửi mã xác nhận</Button>
      </form>
      <BackToLogin />
    </RecoveryShell>
  );
}

function CodeStep({ email, initialError, onBack, onVerified }: {
  email: string; initialError: string | null; onBack: () => void; onVerified: (code: string) => void;
}) {
  const id = useId();
  const [code, setCode] = useState("");
  const [touched, setTouched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(initialError);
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
      await verifyResetCode(email, code);
      onVerified(code);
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
      setTouched(false);
      setResent(true);
      setWait(RESEND_WAIT_S);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
    } finally {
      setResending(false);
    }
  }

  return (
    <RecoveryShell step={2} icon={MailCheck} title="Nhập mã xác nhận"
      desc={<>Nếu <b className="break-all text-slate-900">{email}</b> đã đăng ký CVMatch, mã 6 số sẽ tới trong vài phút. Mã có hiệu lực 10 phút. Không thấy thư thì bạn xem thêm mục <b>Thư rác</b>.</>}>
      <form onSubmit={submit} noValidate className="space-y-4">
        <div className="space-y-1.5">
          <label htmlFor={`${id}-code`} className={labelCls}>Mã xác nhận</label>
          <input id={`${id}-code`} type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={CODE_LENGTH} value={code} autoFocus
            onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} onBlur={() => setTouched(true)}
            aria-invalid={!!codeError} aria-describedby={codeError ? `${id}-code-err` : undefined}
            className={`w-full rounded-xl border-2 bg-white py-2.5 pl-[0.5em] text-center text-3xl font-extrabold tracking-[0.5em] text-brand-950 transition-[border-color,box-shadow] duration-200 focus:outline-none focus:ring-2 sm:text-4xl ${
              codeError ? "border-danger-600 focus:ring-danger-200" : "border-slate-300 focus:border-brand-600 focus:ring-brand-200"}`} />
          {codeError && <p id={`${id}-code-err`} className={`${hintCls} text-danger-700`}>{codeError}</p>}
          <p className={`${hintCls} text-slate-600`} aria-live="polite">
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
        <Button type="submit" loading={loading} icon={ArrowRight} className={mainButton}>Xác nhận mã</Button>
      </form>
      <Button variant="secondary" className="mt-3 w-full" onClick={onBack}>Nhập email khác</Button>
      <BackToLogin />
    </RecoveryShell>
  );
}

function PasswordStep({ email, code, onDone, onCodeRejected }: {
  email: string; code: string; onDone: () => void; onCodeRejected: (message: string) => void;
}) {
  const id = useId();
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [show, setShow] = useState(false);
  const [touched, setTouched] = useState({ next: false, confirm: false });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const nextError = touched.next && next.length < MIN_PASSWORD ? `Mật khẩu cần ít nhất ${MIN_PASSWORD} ký tự.` : null;
  const confirmError = touched.confirm && confirm !== next ? "Hai lần nhập mật khẩu chưa khớp." : null;
  const valid = next.length >= MIN_PASSWORD && confirm === next;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched({ next: true, confirm: true });
    if (!valid) return;
    setError(null);
    setLoading(true);
    try {
      await resetPassword(email, code, next);
      onDone();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Có lỗi xảy ra.";
      if (message.startsWith("Mã xác nhận")) onCodeRejected(message); // mã vừa hết hạn trong lúc nhập mật khẩu
      else setError(message);
    } finally {
      setLoading(false);
    }
  }

  const type = show ? "text" : "password";
  return (
    <RecoveryShell step={3} icon={ShieldCheck} title="Đặt mật khẩu mới" desc="Mã đã đúng. Sau khi đổi, mọi thiết bị đang đăng nhập sẽ bị đăng xuất.">
      <form onSubmit={submit} noValidate className="space-y-4">
        <div className="space-y-1.5">
          <label htmlFor={`${id}-new`} className={labelCls}>Mật khẩu mới</label>
          <div className="relative">
            <input id={`${id}-new`} type={type} autoComplete="new-password" value={next} autoFocus
              onChange={(e) => setNext(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, next: true }))}
              aria-invalid={!!nextError} aria-describedby={`${id}-new-msg`} className={`${inputCls(!!nextError)} pr-12`} />
            <button type="button" onClick={() => setShow((s) => !s)} aria-label={show ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
              className={`press absolute right-1 top-1/2 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 hover:text-slate-800 ${focusRing}`}>
              {show ? <EyeOff className="h-5 w-5" aria-hidden /> : <Eye className="h-5 w-5" aria-hidden />}
            </button>
          </div>
          <p id={`${id}-new-msg`} className={`${hintCls} ${nextError ? "text-danger-700" : "text-slate-500"}`}>
            {nextError ?? `Ít nhất ${MIN_PASSWORD} ký tự, không trùng mật khẩu dùng ở trang web khác.`}
          </p>
        </div>
        <div className="space-y-1.5">
          <label htmlFor={`${id}-confirm`} className={labelCls}>Nhập lại mật khẩu mới</label>
          <input id={`${id}-confirm`} type={type} autoComplete="new-password" value={confirm}
            onChange={(e) => setConfirm(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, confirm: true }))}
            aria-invalid={!!confirmError} aria-describedby={confirmError ? `${id}-confirm-err` : undefined} className={inputCls(!!confirmError)} />
          {confirmError && <p id={`${id}-confirm-err`} className={`${hintCls} text-danger-700`}>{confirmError}</p>}
        </div>
        <ErrorAlert message={error} />
        <Button type="submit" loading={loading} icon={KeyRound} className={mainButton}>Lưu mật khẩu mới</Button>
      </form>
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
      <Button className={mainButton} onClick={goToLogin}>Đi tới đăng nhập</Button>
    </RecoveryShell>
  );
}
