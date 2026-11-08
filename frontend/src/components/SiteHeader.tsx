"use client";

import { BriefcaseBusiness, History, Info, LogIn, LogOut, Menu, ScanSearch, ShieldCheck, Sparkles, UserRound, Wrench, X, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { focusRing } from "@/components/ui";
import { adminMe } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useHydrated } from "@/lib/hydration";

const NAV: { href: string; label: string; icon: LucideIcon; auth?: boolean }[] = [
  { href: "/analyze", label: "Phân tích CV", icon: ScanSearch },
  { href: "/tools", label: "Công cụ", icon: Wrench },
  { href: "/recruiter", label: "Nhà tuyển dụng", icon: BriefcaseBusiness },
  { href: "/about", label: "Giới thiệu", icon: Info },
  { href: "/history", label: "Lịch sử", icon: History, auth: true },
];

/** Thanh điều hướng chung. `pathname` = null khi chưa biết (bản dự phòng trong Suspense) → không tô mục nào. */
export function SiteHeader({ pathname }: { pathname: string | null }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let alive = true;
    if (user) adminMe().then((r) => { if (alive) setIsAdmin(r.is_admin); }).catch(() => {});
    return () => { alive = false; };
  }, [user]);

  useEffect(() => {
    if (!menu) return;
    const close = (e: MouseEvent) => { if (!menuRef.current?.contains(e.target as Node)) setMenu(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setMenu(false); };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", esc); };
  }, [menu]);

  const items = NAV.filter((n) => !n.auth || user);
  const active = (href: string) => pathname !== null && (pathname === href || pathname.startsWith(`${href}/`));

  async function doLogout() {
    setMenu(false);
    setOpen(false);
    await logout();
    router.push("/");
  }

  const linkCls = (href: string) =>
    `inline-flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm font-medium transition ${focusRing} ${
      active(href) ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
    }`;

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/85 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-3 px-4">
        <Link href="/" className={`flex items-center gap-2 rounded-lg font-bold ${focusRing}`} onClick={() => setOpen(false)}>
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-600 to-accent-600 text-white">
            <Sparkles className="h-4 w-4" aria-hidden />
          </span>
          <span className="text-gradient text-lg">CVMatch</span>
        </Link>

        <nav aria-label="Điều hướng chính" className="ml-4 hidden items-center gap-1 md:flex">
          {items.map(({ href, label, icon: Icon }) => (
            <Link key={href} href={href} className={linkCls(href)} aria-current={active(href) ? "page" : undefined}>
              <Icon className="h-4 w-4" aria-hidden /> {label}
            </Link>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-2">
          {loading ? (
            <span className="h-9 w-24 animate-pulse rounded-xl bg-slate-100" aria-hidden />
          ) : user ? (
            <div className="relative" ref={menuRef}>
              <button type="button" onClick={() => setMenu((m) => !m)} aria-haspopup="menu" aria-expanded={menu}
                className={`inline-flex min-h-11 items-center gap-2 rounded-xl px-2 text-sm font-medium text-slate-700 hover:bg-slate-100 ${focusRing}`}>
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-100 font-semibold text-brand-700" aria-hidden>
                  {(user.name || user.email).charAt(0).toUpperCase()}
                </span>
                <span className="hidden max-w-[10rem] truncate sm:inline">{user.name || user.email}</span>
              </button>
              {menu && (
                <div role="menu" className="absolute right-0 mt-2 w-60 rounded-2xl border border-slate-200 bg-white p-2 shadow-lg">
                  <p className="truncate px-3 py-2 text-sm text-slate-500">{user.email}</p>
                  <Link href="/history" role="menuitem" onClick={() => setMenu(false)}
                    className={`flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm text-slate-700 hover:bg-slate-100 ${focusRing}`}>
                    <History className="h-4 w-4" aria-hidden /> Lịch sử phân tích
                  </Link>
                  <Link href="/account" role="menuitem" onClick={() => setMenu(false)}
                    className={`flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm text-slate-700 hover:bg-slate-100 ${focusRing}`}>
                    <UserRound className="h-4 w-4" aria-hidden /> Tài khoản
                  </Link>
                  {isAdmin && (
                    <Link href="/admin" role="menuitem" onClick={() => setMenu(false)}
                      className={`flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm text-slate-700 hover:bg-slate-100 ${focusRing}`}>
                      <ShieldCheck className="h-4 w-4" aria-hidden /> Quản trị
                    </Link>
                  )}
                  <button type="button" role="menuitem" onClick={doLogout}
                    className={`flex min-h-11 w-full items-center gap-2 rounded-xl px-3 text-sm text-slate-700 hover:bg-danger-50 hover:text-danger-700 ${focusRing}`}>
                    <LogOut className="h-4 w-4" aria-hidden /> Đăng xuất
                  </button>
                </div>
              )}
            </div>
          ) : (
            <>
              <Link href="/login" className={`hidden min-h-11 items-center rounded-xl px-3 text-sm font-medium text-slate-700 hover:bg-slate-100 sm:inline-flex ${focusRing}`}>
                Đăng nhập
              </Link>
              <Link href="/register"
                className={`inline-flex min-h-11 items-center gap-1.5 rounded-xl bg-gradient-to-r from-brand-600 to-accent-600 px-4 text-sm font-semibold text-white shadow-sm hover:brightness-110 ${focusRing}`}>
                <LogIn className="h-4 w-4 sm:hidden" aria-hidden /> Đăng ký
              </Link>
            </>
          )}
          <button type="button" onClick={() => setOpen((o) => !o)} aria-label={open ? "Đóng menu" : "Mở menu"} aria-expanded={open}
            className={`flex h-11 w-11 items-center justify-center rounded-xl text-slate-700 hover:bg-slate-100 md:hidden ${focusRing}`}>
            {open ? <X className="h-5 w-5" aria-hidden /> : <Menu className="h-5 w-5" aria-hidden />}
          </button>
        </div>
      </div>

      {open && (
        <nav aria-label="Điều hướng chính (di động)" className="border-t border-slate-200 bg-white px-4 py-2 md:hidden">
          {items.map(({ href, label, icon: Icon }) => (
            <Link key={href} href={href} onClick={() => setOpen(false)} className={`${linkCls(href)} w-full`}
              aria-current={active(href) ? "page" : undefined}>
              <Icon className="h-4 w-4" aria-hidden /> {label}
            </Link>
          ))}
          {!user && !loading && (
            <Link href="/login" onClick={() => setOpen(false)} className={`${linkCls("/login")} w-full`}>
              <LogIn className="h-4 w-4" aria-hidden /> Đăng nhập
            </Link>
          )}
        </nav>
      )}
    </header>
  );
}

/** Bản có tô sáng mục đang mở — usePathname cần Suspense ở route động (Cache Components).
 *  Chỉ tô sau khi hydrate: server có thể gửi cả bản dự phòng lẫn bản đã có đường dẫn, tô sớm sẽ lệch HTML. */
export function SiteHeaderWithPath() {
  const pathname = usePathname();
  const hydrated = useHydrated();
  return <SiteHeader pathname={hydrated ? pathname : null} />;
}
