import { History, ShieldCheck, TrendingUp } from "lucide-react";

import { AuthForm } from "./AuthForm";

const PERKS = [
  { icon: History, text: "Lưu lại mọi lần phân tích để xem lại và so sánh" },
  { icon: TrendingUp, text: "Hạn mức sử dụng cao hơn khách" },
  { icon: ShieldCheck, text: "Xoá lịch sử hoặc tài khoản bất cứ lúc nào" },
];

/** Khung trang đăng nhập / đăng ký. */
export function AuthPage({ mode }: { mode: "login" | "register" }) {
  const isRegister = mode === "register";
  return (
    <main className="mx-auto grid w-full max-w-5xl flex-1 items-center gap-10 px-4 py-10 sm:py-16 md:grid-cols-2">
      <section className="hidden md:block">
        <h1 className="text-3xl font-bold leading-tight text-slate-900">
          {isRegister ? <>Tạo tài khoản <span className="text-gradient">CVMatch</span></> : <>Chào mừng <span className="text-gradient">trở lại</span></>}
        </h1>
        <p className="mt-3 text-slate-600">Không có tài khoản bạn vẫn phân tích CV được. Đăng nhập để:</p>
        <ul className="mt-6 space-y-4">
          {PERKS.map(({ icon: Icon, text }) => (
            <li key={text} className="flex items-center gap-3 text-slate-700">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700">
                <Icon className="h-5 w-5" aria-hidden />
              </span>
              {text}
            </li>
          ))}
        </ul>
      </section>
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <h1 className="mb-1 text-2xl font-bold text-slate-900 md:hidden">{isRegister ? "Tạo tài khoản" : "Đăng nhập"}</h1>
        <h2 className="mb-6 hidden text-xl font-semibold text-slate-900 md:block">{isRegister ? "Đăng ký" : "Đăng nhập"}</h2>
        <p className="mb-6 text-sm text-slate-600 md:hidden">Đăng nhập để lưu lịch sử phân tích và có hạn mức cao hơn.</p>
        <AuthForm mode={mode} />
      </section>
    </main>
  );
}
