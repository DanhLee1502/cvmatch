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

const inputCls = (bad: boolean) =>
  `min-h-11 w-full rounded-xl border bg-white px-3 text-base text-slate-900 transition-[border-color,box-shadow] duration-200 focus:outline-none focus:ring-2 sm:text-sm ${
    bad ? "border-danger-600 focus:ring-danger-200" : "border-slate-300 focus:border-brand-600 focus:ring-brand-200"
  }`;
const textLink = `rounded font-semibold text-brand-700 hover:underline ${focusRing}`;

/** Khung chung cho hai trang quên / đặt lại mật khẩu: nền lưới màu, một thẻ trắng ở giữa. */
export function RecoveryShell({ icon: Icon, title, desc, children }: {
  icon: LucideIcon; title: string; desc: string; children: React.ReactNode;
}) {
  return (
    <main className="bg-sky-mesh flex flex-1 items-center justify-center px-4 py-10 sm:py-16">
      <section className={`${cardSurface} animate-fade-up w-full max-w-md p-6 shadow-xl shadow-brand-900/10 sm:p-8`}>
        <span className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-brand-100">
          <Icon className="h-7 w-7" aria-hidden />
        </span>
        <h1 className="mt-5 text-2xl font-extrabold tracking-tight text-brand-950">{title}</h1>
        <p className="mb-6 mt-2 text-slate-600">{desc}</p>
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

export function ForgotPasswordForm() {
  const id = useId();
  const [email, setEmail] = useState("");
  const [touched, setTouched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sentTo, setSentTo] = useState<string | null>(null);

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
      setSentTo(email.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  if (sentTo) {
    return (
      <RecoveryShell icon={MailCheck} title="Hãy kiểm tra hộp thư" desc="Yêu cầu của bạn đã được ghi nhận.">
        <div role="status" className="animate-fade-up space-y-3 rounded-2xl bg-brand-50 p-4 text-sm leading-relaxed text-slate-700 ring-1 ring-brand-100">
          <p>
            Nếu <b className="break-all text-slate-900">{sentTo}</b> đã đăng ký CVMatch, bạn sẽ nhận được email có liên kết đặt lại mật khẩu trong vài phút.
          </p>
          <p>Liên kết có hiệu lực 30 phút. Không thấy thư thì bạn xem thêm mục <b>Thư rác</b>.</p>
        </div>
        <Button variant="secondary" className="mt-4 w-full" onClick={() => setSentTo(null)}>Nhập email khác</Button>
        <BackToLogin />
      </RecoveryShell>
    );
  }

  return (
    <RecoveryShell icon={KeyRound} title="Quên mật khẩu" desc="Nhập email bạn đã đăng ký, CVMatch sẽ gửi liên kết để đặt mật khẩu mới.">
      <form onSubmit={submit} noValidate className="space-y-4">
        <div className="space-y-1">
          <label htmlFor={`${id}-email`} className="block text-sm font-medium text-slate-700">Email</label>
          <input id={`${id}-email`} type="email" inputMode="email" autoComplete="email" required value={email}
            onChange={(e) => setEmail(e.target.value)} onBlur={() => setTouched(true)}
            aria-invalid={!!emailError} aria-describedby={emailError ? `${id}-err` : undefined} className={inputCls(!!emailError)} />
          {emailError && <p id={`${id}-err`} className="text-sm text-danger-700">{emailError}</p>}
        </div>
        <ErrorAlert message={error} />
        <Button type="submit" loading={loading} icon={Send} className="min-h-12 w-full text-base">Gửi liên kết đặt lại</Button>
      </form>
      <BackToLogin />
    </RecoveryShell>
  );
}

export function ResetPasswordForm() {
  const id = useId();
  const router = useRouter();
  const { logout } = useAuth();
  const [token, setToken] = useState<string | null>(null); // null = chưa đọc địa chỉ trang, "" = liên kết thiếu mã
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [show, setShow] = useState(false);
  const [touched, setTouched] = useState({ next: false, confirm: false });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  useEffect(() => {
    // Mã nằm sau dấu # (không gửi tới máy chủ); đọc xong xoá khỏi thanh địa chỉ và lịch sử trình duyệt
    const value = new URLSearchParams(window.location.hash.slice(1)).get("token") ?? "";
    if (value) window.history.replaceState(null, "", window.location.pathname);
    // Effect có thể chạy lại (StrictMode, Next hiện lại trang đã ẩn) khi mã đã bị xoá khỏi địa chỉ → giữ mã đã đọc
    // eslint-disable-next-line react-hooks/set-state-in-effect -- window chỉ có ở trình duyệt
    setToken((current) => current || value);
  }, []);

  const nextError = touched.next && next.length < MIN_PASSWORD ? `Mật khẩu cần ít nhất ${MIN_PASSWORD} ký tự.` : null;
  const confirmError = touched.confirm && confirm !== next ? "Hai lần nhập mật khẩu chưa khớp." : null;
  const valid = next.length >= MIN_PASSWORD && confirm === next;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched({ next: true, confirm: true });
    if (!valid || !token) return;
    setError(null);
    setLoading(true);
    try {
      await resetPassword(token, next);
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  async function goToLogin() {
    // Trình duyệt này có thể đang đăng nhập bằng phiên vừa bị huỷ: xoá trạng thái cũ trước khi chuyển trang
    await logout().catch(() => {});
    router.push("/login");
  }

  if (done) {
    return (
      <RecoveryShell icon={CircleCheck} title="Đã đổi mật khẩu" desc="Mọi thiết bị đã được đăng xuất. Hãy đăng nhập lại bằng mật khẩu mới.">
        <Button className="min-h-12 w-full text-base" onClick={goToLogin}>Đi tới đăng nhập</Button>
      </RecoveryShell>
    );
  }

  if (token === "") {
    return (
      <RecoveryShell icon={KeyRound} title="Liên kết không hợp lệ" desc="Liên kết này thiếu mã xác nhận. Hãy mở đúng liên kết trong email, hoặc yêu cầu liên kết mới.">
        <Link href="/forgot-password"
          className={`press bg-cta inline-flex min-h-12 w-full items-center justify-center rounded-full font-semibold text-brand-950 shadow-md hover:brightness-105 ${focusRing}`}>
          Yêu cầu liên kết mới
        </Link>
      </RecoveryShell>
    );
  }

  const type = show ? "text" : "password";
  return (
    <RecoveryShell icon={KeyRound} title="Đặt mật khẩu mới" desc="Sau khi đổi, mọi thiết bị đang đăng nhập sẽ bị đăng xuất.">
      <form onSubmit={submit} noValidate className="space-y-4">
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
        {error && (
          <p className="text-sm text-slate-600">
            Liên kết đã hết hạn? <Link href="/forgot-password" className={textLink}>Yêu cầu liên kết mới</Link>
          </p>
        )}
        <Button type="submit" loading={loading} disabled={token === null} icon={KeyRound} className="min-h-12 w-full text-base">Lưu mật khẩu mới</Button>
      </form>
    </RecoveryShell>
  );
}
