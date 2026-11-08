import type { LucideIcon } from "lucide-react";

/** Khung trang con kiểu Mẫu 5: dải đầu trang nền lưới màu xanh trời + nội dung (thẻ trắng) chồng lên mép dưới.
 *  Dùng ở mọi trang con để bố cục đồng nhất với trang chủ. */

const WIDTH = { sm: "max-w-2xl", md: "max-w-3xl", lg: "max-w-4xl", xl: "max-w-6xl" } as const;

export function PageHero({
  eyebrow, icon: Icon, title, desc, actions, aside, width = "lg", children,
}: {
  eyebrow?: string;
  icon?: LucideIcon;
  title: React.ReactNode;
  desc?: React.ReactNode;
  /** Nút / liên kết đặt cạnh tiêu đề (bên phải trên desktop). */
  actions?: React.ReactNode;
  /** Nội dung phụ dưới mô tả: mục lục, chỉ báo bước… */
  aside?: React.ReactNode;
  width?: keyof typeof WIDTH;
  children: React.ReactNode;
}) {
  const w = WIDTH[width];
  return (
    <main className="flex-1 pb-16 sm:pb-20">
      <section className="bg-sky-mesh relative overflow-hidden pb-24 sm:pb-28">
        <div className={`relative mx-auto ${w} px-4 pt-10 sm:pt-14`}>
          <div className="animate-fade-up flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
            <div className="min-w-0 max-w-3xl">
              {eyebrow && (
                <p className="inline-flex items-center gap-2 rounded-full border border-white/80 bg-white/70 px-3.5 py-1 text-sm font-semibold text-brand-800 shadow-sm backdrop-blur">
                  {Icon && <Icon className="h-4 w-4" aria-hidden />} {eyebrow}
                </p>
              )}
              <h1 className="mt-4 text-3xl font-extrabold leading-tight tracking-tight text-brand-950 sm:text-4xl">{title}</h1>
              {desc && <div className="mt-3 text-base leading-relaxed text-slate-700 sm:text-lg">{desc}</div>}
            </div>
            {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
          </div>
          {aside && <div className="animate-fade-up mt-6 [animation-delay:80ms]">{aside}</div>}
        </div>
      </section>
      <div className={`animate-fade-up relative mx-auto -mt-16 ${w} px-4 [animation-delay:140ms] sm:-mt-20`}>{children}</div>
    </main>
  );
}

/** Nút phụ trong suốt dùng trên nền lưới màu (đặt ở `actions`). */
export const heroButton =
  "press inline-flex min-h-11 items-center gap-2 rounded-full border border-white bg-white/80 px-5 text-sm font-semibold text-brand-900 shadow-sm backdrop-blur hover:-translate-y-0.5 hover:bg-white hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";
