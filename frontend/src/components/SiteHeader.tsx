"use client";

import { BriefcaseBusiness, ClipboardList, FilePlus2, History, Info, LogIn, LogOut, Menu, ScanSearch, ShieldCheck, UserRound, Wrench, X, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { UserAvatar } from "@/components/account/UserAvatar";
import { Logo } from "@/components/Logo";
import { focusRing } from "@/components/ui";
import { adminMe } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useHydrated } from "@/lib/hydration";

// mobileOnly: chỉ hiện trong menu di động (bản máy tính đã có trong menu tài khoản — thanh menu không bị chật)
const NAV: { href: string; label: string; icon: LucideIcon; auth?: boolean; mobileOnly?: boolean }[] = [
  { href: "/analyze", label: "Phân tích CV", icon: ScanSearch },
  { href: "/cv-builder", label: "Tạo CV", icon: FilePlus2 },
  { href: "/tools", label: "Công cụ", icon: Wrench },
  { href: "/recruiter", label: "Nhà tuyển dụng", icon: BriefcaseBusiness },
  { href: "/about", label: "Giới thiệu", icon: Info },
  { href: "/history", label: "Lịch sử", icon: History, auth: true },
  { href: "/applications", label: "Đơn ứng tuyển", icon: ClipboardList, auth: true, mobileOnly: true },
];

/** Thanh điều hướng chung. `pathname` = null khi chưa biết (bản dự phòng trong Suspense) → không tô mục nào. */
/** variant "hero": thanh menu trong suốt, chữ trắng, đặt bên trong phần đầu trang chủ (không dính khi cuộn). */
export function SiteHeader({ pathname, variant = "default", fallback = false }: { pathname: string | null; variant?: "default" | "hero"; fallback?: boolean }) {
  const hero = variant === "hero";
  const { user, loading, slow, logout } = useAuth();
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

  // Next giữ trang đã rời ở dạng ẩn (Activity) và giữ nguyên state: đóng menu khi rời đi để quay lại không còn mở
  useEffect(() => () => { setOpen(false); setMenu(false); }, []);
  const [seenPath, setSeenPath] = useState(pathname);
  if (seenPath !== pathname) { setSeenPath(pathname); setOpen(false); setMenu(false); }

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
    `press inline-flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm font-medium ${focusRing} ${
      active(href) ? "bg-brand-100 text-brand-800" : "text-slate-600 hover:bg-brand-50 hover:text-brand-900"
    }`;
  /* Trên nền màu: chữ trắng, focus ring trắng */
  const heroRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-brand-700";
  const deskLink = (href: string) => hero
    ? `press inline-flex min-h-11 items-center gap-2 rounded-full px-3.5 text-[0.9375rem] font-semibold text-white hover:bg-white/15 ${heroRing}`
    : linkCls(href);
  const ring = hero ? heroRing : focusRing;

  return (
    <header className={hero ? "relative z-40" : `${fallback ? "site-header-fallback " : ""}sticky top-0 z-40 border-b border-brand-100 bg-white/80 backdrop-blur-md`}>
      <div className={`mx-auto flex max-w-6xl items-center gap-3 px-4 ${hero ? "h-20" : "h-16"}`}>
        <Link href="/" aria-label="CVMatch — Trang chủ" className={`press group rounded-lg ${ring}`} onClick={() => setOpen(false)}>
          <Logo size={hero ? 36 : 34} light={hero} textClass={hero ? "text-xl" : "text-lg"} />
        </Link>

        <nav aria-label="Điều hướng chính" className={`hidden items-center gap-1 lg:flex ${hero ? "ml-auto" : "ml-4"}`}>
          {items.filter((n) => !n.mobileOnly).map(({ href, label, icon: Icon }) => (
            <Link key={href} href={href} className={`${deskLink(href)} whitespace-nowrap`} aria-current={active(href) ? "page" : undefined}>
              {!hero && <Icon className="h-4 w-4 max-xl:hidden" aria-hidden />} {label}
            </Link>
          ))}
        </nav>

        <div className={`flex items-center gap-2 ${hero ? "ml-auto lg:ml-3" : "ml-auto"}`}>
          {loading && !slow ? (
            <span className={`h-9 w-24 animate-pulse rounded-xl ${hero ? "bg-white/20" : "bg-slate-100"}`} aria-hidden />
          ) : user ? (
            <div className="relative" ref={menuRef}>
              <button type="button" onClick={() => setMenu((m) => !m)} aria-haspopup="menu" aria-expanded={menu}
                className={`press inline-flex min-h-11 items-center gap-2 rounded-xl px-2 text-sm font-medium ${hero ? "text-white hover:bg-white/15" : "text-slate-700 hover:bg-slate-100"} ${ring}`}>
                <UserAvatar user={user} size="sm" />
                <span className="hidden max-w-[10rem] truncate sm:inline lg:hidden xl:inline">{user.name || user.email}</span>
              </button>
              {menu && (
                <div role="menu" className="absolute right-0 mt-2 w-60 rounded-2xl border border-slate-200 bg-white p-2 shadow-lg">
                  <p className="truncate px-3 py-2 text-sm text-slate-500">{user.email}</p>
                  <Link href="/history" role="menuitem" onClick={() => setMenu(false)}
                    className={`flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm text-slate-700 hover:bg-slate-100 ${focusRing}`}>
                    <History className="h-4 w-4" aria-hidden /> Lịch sử phân tích
                  </Link>
                  <Link href="/applications" role="menuitem" onClick={() => setMenu(false)}
                    className={`flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm text-slate-700 hover:bg-slate-100 ${focusRing}`}>
                    <ClipboardList className="h-4 w-4" aria-hidden /> Đơn ứng tuyển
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
              <Link href="/login" className={`press group hidden min-h-11 items-center gap-1.5 rounded-full px-3.5 text-sm sm:inline-flex ${hero ? "font-semibold text-white hover:bg-white/15" : "font-medium text-slate-700 hover:bg-brand-50 hover:text-brand-800"} ${ring}`}>
                <LogIn className="h-4 w-4 -translate-x-1 opacity-0 transition-all duration-300 ease-[var(--ease-out-soft)] group-hover:translate-x-0 group-hover:opacity-100" aria-hidden />
                Đăng nhập
              </Link>
              <Link href="/login"
                className={`press group relative inline-flex min-h-11 items-center gap-1.5 overflow-hidden rounded-full px-5 text-sm font-bold shadow-sm hover:-translate-y-0.5 sm:hidden ${hero ? "bg-white text-brand-800 hover:shadow-lg hover:shadow-brand-950/25" : "bg-cta text-brand-950 hover:shadow-lg hover:shadow-brand-500/35 hover:brightness-105"} ${ring}`}>
                <span aria-hidden className="pointer-events-none absolute inset-y-0 -left-1/2 w-1/3 -skew-x-12 bg-white/50 opacity-0 transition-[left,opacity] duration-700 ease-[var(--ease-out-soft)] group-hover:left-[120%] group-hover:opacity-100" />
                <LogIn className="relative h-4 w-4" aria-hidden /> <span className="relative">Đăng nhập</span>
              </Link>
              <Link href="/register"
                className={`press group relative hidden min-h-11 sm:inline-flex items-center gap-1.5 overflow-hidden text-sm font-semibold shadow-sm hover:-translate-y-0.5 ${hero ? "rounded-full bg-white px-5 font-bold text-brand-800 hover:shadow-lg hover:shadow-brand-950/25" : "rounded-full bg-cta px-5 text-brand-950 shadow-brand-500/25 hover:shadow-lg hover:shadow-brand-500/35 hover:brightness-105"} ${ring}`}>
                <span aria-hidden className="pointer-events-none absolute inset-y-0 -left-1/2 w-1/3 -skew-x-12 bg-white/50 opacity-0 transition-[left,opacity] duration-700 ease-[var(--ease-out-soft)] group-hover:left-[120%] group-hover:opacity-100" />
                <span className="relative">Đăng ký</span>
              </Link>
            </>
          )}
          <button type="button" onClick={() => setOpen((o) => !o)} aria-label={open ? "Đóng menu" : "Mở menu"} aria-expanded={open}
            className={`press flex h-11 w-11 items-center justify-center rounded-xl lg:hidden ${hero ? "text-white hover:bg-white/15" : "text-slate-700 hover:bg-slate-100"} ${ring}`}>
            {open ? <X className="animate-launcher-in h-5 w-5" aria-hidden /> : <Menu className="animate-launcher-in h-5 w-5" aria-hidden />}
          </button>
        </div>
      </div>

      {/* Luôn nằm trong DOM để trượt xuống / thu lên mượt; đóng thì ẩn hẳn (không focus được) */}
      {/* Hiệu ứng ở .drop-menu (globals.css): chỉ dùng opacity/translate/scale nên chạy trên GPU */}
      <nav aria-label="Điều hướng chính (di động)" aria-hidden={!open} data-open={open}
        className="drop-menu absolute inset-x-3 top-full z-50 rounded-2xl border border-brand-100 bg-white p-2 shadow-xl shadow-brand-950/15 lg:hidden">
        {items.map(({ href, label, icon: Icon }, i) => (
          <div key={href} style={{ "--i": i } as React.CSSProperties}>
            <Link href={href} onClick={() => setOpen(false)} className={`${linkCls(href)} w-full`}
              tabIndex={open ? undefined : -1}
              aria-current={active(href) ? "page" : undefined}>
              <Icon className="h-4 w-4" aria-hidden /> {label}
            </Link>
          </div>
        ))}
      </nav>
    </header>
  );
}

/** Bản có tô sáng mục đang mở — usePathname cần Suspense ở route động (Cache Components).
 *  Chỉ tô sau khi hydrate: server có thể gửi cả bản dự phòng lẫn bản đã có đường dẫn, tô sớm sẽ lệch HTML. */
export function SiteHeaderWithPath() {
  const pathname = usePathname();
  const hydrated = useHydrated();
  // Trang chủ tự vẽ thanh menu trong suốt. Phải dựa vào đường dẫn, không dựa vào CSS tìm trang chủ trong DOM:
  // Next giữ trang đã rời ở dạng ẩn (Activity) nên phần tử của trang chủ vẫn còn sau khi chuyển trang.
  if (pathname === "/") return null;
  return <SiteHeader pathname={hydrated ? pathname : null} />;
}
