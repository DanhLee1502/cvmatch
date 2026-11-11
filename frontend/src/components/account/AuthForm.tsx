"use client";

import { ArrowRight, Eye, EyeOff, LogIn, UserPlus } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId, useRef, useState } from "react";

import { PolicyLinks } from "@/components/consent/ConsentGate";
import { Button, ErrorAlert, focusRing } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { setConsent } from "@/lib/consent";

import { RegisterCodeStep } from "./RegisterCodeStep";

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const MIN_PASSWORD = 8;

/** Đăng nhập / đăng ký bằng email + mật khẩu. Kiểm tra ngay tại ô nhập, lỗi máy chủ hiện phía trên nút. */
export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const isRegister = mode === "register";
  const { login, register } = useAuth();
  const router = useRouter();
  const id = useId();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [accept, setAccept] = useState(false);
  const [acceptTouched, setAcceptTouched] = useState(false);
  const [touched, setTouched] = useState({ email: false, password: false });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<{ email: string; ttlMin: number } | null>(null); // chờ nhập mã email
  const formRef = useRef<HTMLFormElement>(null);

  /** Rung form một lần (chạy lại được nếu bấm liên tiếp). */
  function shake() {
    const el = formRef.current;
    if (!el) return;
    el.classList.remove("animate-shake");
    void el.offsetWidth;
    el.classList.add("animate-shake");
  }

  const emailError = touched.email && !EMAIL.test(email.trim()) ? "Email chưa đúng định dạng (vd: ban@gmail.com)." : null;
  const passwordError = touched.password && isRegister && password.length < MIN_PASSWORD
    ? `Mật khẩu cần ít nhất ${MIN_PASSWORD} ký tự.` : touched.password && !password ? "Hãy nhập mật khẩu." : null;
  const acceptError = isRegister && acceptTouched && !accept
    ? "Bạn cần xác nhận đủ 16 tuổi và đồng ý điều khoản để tạo tài khoản." : null;
  const valid = EMAIL.test(email.trim()) && (isRegister ? password.length >= MIN_PASSWORD && accept : password.length > 0);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched({ email: true, password: true });
    setAcceptTouched(true);
    if (!valid) { shake(); return; }
    setError(null);
    setLoading(true);
    try {
      if (isRegister) {
        const r = await register(email.trim(), password, name.trim(), accept);
        setConsent(true); // ô đồng ý khi đăng ký gồm cả việc gửi CV tới AI → không hỏi lại ở trang phân tích
        if ("verification_required" in r) {
          setPending({ email: r.email, ttlMin: r.code_ttl_min }); // tài khoản được tạo sau khi nhập đúng mã
          return;
        }
      }
      else await login(email.trim(), password);
      router.push(isRegister ? "/analyze" : "/history");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
      shake();
    } finally {
      setLoading(false);
    }
  }

  const input = (bad: boolean) =>
    `min-h-11 w-full rounded-xl border bg-white px-3 text-base text-slate-900 transition-[border-color,box-shadow,background-color] duration-200 ease-[var(--ease-out-soft)] focus:outline-none focus:ring-4 sm:text-sm ${
      bad ? "border-danger-600 bg-danger-50/40 focus:ring-danger-100" : "border-slate-300 hover:border-brand-300 focus:border-brand-600 focus:ring-brand-100"
    }`;
  // Nhãn đổi màu khi ô bên dưới đang được nhập
  const label = "block text-sm font-medium text-slate-700 transition-colors duration-200 group-focus-within:text-brand-700";
  const errMsg = "animate-msg-in text-sm text-danger-700";

  if (pending) {
    return (
      <RegisterCodeStep email={pending.email} password={password} ttlMin={pending.ttlMin}
        onBack={() => { setPending(null); setError(null); }} onDone={() => router.push("/analyze")} />
    );
  }

  return (
    <form ref={formRef} onSubmit={submit} noValidate onAnimationEnd={(e) => { if (e.target === e.currentTarget) e.currentTarget.classList.remove("animate-shake"); }}
      className="stagger-in space-y-4 [--d:200ms]">
      {isRegister && (
        <div className="group space-y-1">
          <label htmlFor={`${id}-name`} className={label}>Tên hiển thị <span className="font-normal text-slate-500">(không bắt buộc)</span></label>
          <input id={`${id}-name`} value={name} onChange={(e) => setName(e.target.value)} maxLength={100}
            autoComplete="name" className={input(false)} />
        </div>
      )}
      <div className="group space-y-1">
        <label htmlFor={`${id}-email`} className={label}>Email</label>
        <input id={`${id}-email`} type="email" inputMode="email" autoComplete="email" required value={email}
          onChange={(e) => setEmail(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, email: true }))}
          aria-invalid={!!emailError} aria-describedby={emailError ? `${id}-email-err` : undefined} className={input(!!emailError)} />
        {emailError && <p id={`${id}-email-err`} className={errMsg}>{emailError}</p>}
      </div>
      <div className="group space-y-1">
        <label htmlFor={`${id}-password`} className={label}>Mật khẩu</label>
        <div className="relative">
          <input id={`${id}-password`} type={show ? "text" : "password"} required value={password}
            autoComplete={isRegister ? "new-password" : "current-password"}
            onChange={(e) => setPassword(e.target.value)} onBlur={() => setTouched((t) => ({ ...t, password: true }))}
            aria-invalid={!!passwordError}
            aria-describedby={[passwordError ? `${id}-pw-err` : "", isRegister ? `${id}-pw-hint` : ""].filter(Boolean).join(" ") || undefined}
            className={`${input(!!passwordError)} pr-12`} />
          <button type="button" onClick={() => setShow((s) => !s)} aria-label={show ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
            className={`press absolute right-1 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800 ${focusRing}`}>
            {show ? <EyeOff key="off" className="animate-launcher-in h-4 w-4" aria-hidden /> : <Eye key="on" className="animate-launcher-in h-4 w-4" aria-hidden />}
          </button>
        </div>
        {isRegister && !passwordError && <p id={`${id}-pw-hint`} className="text-sm text-slate-500">Ít nhất {MIN_PASSWORD} ký tự.</p>}
        {passwordError && <p id={`${id}-pw-err`} className={errMsg}>{passwordError}</p>}
        {!isRegister && (
          <p className="text-right text-sm">
            <Link href="/forgot-password" className={`inline-flex min-h-11 items-center rounded font-semibold text-brand-700 hover:underline ${focusRing}`}>
              Quên mật khẩu?
            </Link>
          </p>
        )}
      </div>

      {isRegister && (
        <div className="group space-y-1">
          <div className="flex items-start gap-3">
            <span className="-m-3 flex h-11 w-11 shrink-0 items-center justify-center">
              <input id={`${id}-accept`} type="checkbox" checked={accept}
                onChange={(e) => { setAccept(e.target.checked); setAcceptTouched(true); }}
                aria-invalid={!!acceptError} aria-describedby={acceptError ? `${id}-accept-err` : undefined}
                className={`h-5 w-5 cursor-pointer rounded accent-brand-600 transition-transform duration-200 ease-[var(--ease-spring)] active:scale-90 ${focusRing}`} />
            </span>
            <label htmlFor={`${id}-accept`} className="cursor-pointer text-sm leading-relaxed text-slate-700">
              Tôi <b>đủ 16 tuổi trở lên</b> và đồng ý với <PolicyLinks />, gồm việc gửi nội dung CV/JD tới dịch vụ AI
              (máy chủ ở nước ngoài) để phân tích.
            </label>
          </div>
          {acceptError && <p id={`${id}-accept-err`} className={errMsg}>{acceptError}</p>}
        </div>
      )}

      <ErrorAlert message={error} />
      <Button type="submit" loading={loading} icon={isRegister ? UserPlus : LogIn} className="w-full min-h-12 text-base">
        {isRegister ? "Tạo tài khoản" : "Đăng nhập"}
      </Button>

      <p className="text-center text-sm text-slate-600">
        {isRegister ? "Đã có tài khoản? " : "Chưa có tài khoản? "}
        <Link href={isRegister ? "/login" : "/register"} className={`group/sw inline-flex items-center gap-1 rounded font-semibold text-brand-700 hover:underline ${focusRing}`}>
          {isRegister ? "Đăng nhập" : "Đăng ký miễn phí"}
          <ArrowRight className="h-4 w-4 transition-transform duration-300 ease-[var(--ease-spring)] group-hover/sw:translate-x-1" aria-hidden />
        </Link>
      </p>
    </form>
  );
}
