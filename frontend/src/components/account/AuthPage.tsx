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
    <main className="bg-sky-mesh flex flex-1 items-center">
      <div className="mx-auto grid w-full max-w-5xl items-center gap-10 px-4 py-10 sm:py-16 md:grid-cols-2">
      <section className="stagger-in hidden md:block">
        <h1 className="text-4xl font-extrabold leading-tight tracking-tight text-brand-950">
          {isRegister ? <>Tạo tài khoản <span className="text-gradient">CVMatch</span></> : <>Chào mừng <span className="text-gradient">trở lại</span></>}
        </h1>
        <p className="mt-3 text-lg text-slate-700">Không có tài khoản bạn vẫn phân tích CV được. Đăng nhập để:</p>
        <ul className="stagger-in mt-6 space-y-4 [--d:180ms]">
          {PERKS.map(({ icon: Icon, text }) => (
            <li key={text} className="group flex items-center gap-3 font-medium text-slate-800">
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-white/80 text-brand-700 shadow-sm transition-[translate,rotate,scale,box-shadow] duration-300 ease-[var(--ease-spring)] group-hover:-translate-y-0.5 group-hover:-rotate-6 group-hover:scale-110 group-hover:shadow-md">
                <Icon className="h-5 w-5" aria-hidden />
              </span>
              {text}
            </li>
          ))}
        </ul>
      </section>
      <section className="animate-pop-in rounded-3xl border border-brand-100 bg-white p-6 shadow-xl shadow-brand-900/10 [animation-delay:60ms] sm:p-8">
        <h1 className="mb-1 text-2xl font-bold text-slate-900 md:hidden">{isRegister ? "Tạo tài khoản" : "Đăng nhập"}</h1>
        <h2 className="mb-6 hidden text-xl font-semibold text-slate-900 md:block">{isRegister ? "Đăng ký" : "Đăng nhập"}</h2>
        <p className="mb-6 text-sm text-slate-600 md:hidden">Đăng nhập để lưu lịch sử phân tích và có hạn mức cao hơn.</p>
        <AuthForm mode={mode} />
      </section>
      </div>
    </main>
  );
}
