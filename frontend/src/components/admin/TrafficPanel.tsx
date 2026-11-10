"use client";

import { Eye, MousePointerClick, Table2, Users } from "lucide-react";
import { useId, useState } from "react";

import { Card, focusRing } from "@/components/ui";
import type { AdminTraffic } from "@/types/account";

const fmt = (n: number) => n.toLocaleString("vi-VN");
const PAGE_LABEL: Record<string, string> = {
  "/": "Trang chủ", "/analyze": "Phân tích CV", "/tools": "Công cụ", "/recruiter": "Nhà tuyển dụng", "/about": "Giới thiệu",
  "/history": "Lịch sử", "/history/[id]": "Xem lại phân tích", "/history/compare": "So sánh phân tích", "/account": "Tài khoản",
  "/login": "Đăng nhập", "/register": "Đăng ký", "/forgot-password": "Quên mật khẩu", "/privacy": "Quyền riêng tư", "/terms": "Điều khoản",
};
const DEVICE_LABEL: Record<string, string> = { mobile: "Điện thoại", desktop: "Máy tính", tablet: "Máy tính bảng" };

function countryName(code: string) {
  if (!code) return "Không rõ";
  try { return new Intl.DisplayNames(["vi"], { type: "region" }).of(code) ?? code; } catch { return code; }
}

/** Biểu đồ cột một dãy số (không cần chú giải). Rê chuột / Tab vào cột để xem số; cột rỗng vẫn bấm được. */
function ColumnChart({ data, label }: {
  data: { key: string; tick: string; title: string; value: number; extra: string }[]; label: string;
}) {
  const id = useId();
  const [active, setActive] = useState<number | null>(null);
  const max = Math.max(1, ...data.map((d) => d.value));
  const step = Math.ceil(data.length / 8); // tối đa ~8 nhãn trục X để không chồng chữ
  const a = active === null ? null : data[active];

  return (
    <figure aria-labelledby={`${id}-cap`} className="space-y-2">
      <figcaption id={`${id}-cap`} className="sr-only">{label}</figcaption>
      <div className="flex min-h-6 items-start justify-between gap-3 text-sm text-slate-700">
        <span aria-live="polite">
          {a ? <><b className="text-slate-900">{a.title}</b> · {a.extra}</>
            : <span className="text-slate-500">Rê chuột hoặc chọn một cột để xem số</span>}
        </span>
        <span className="shrink-0 text-xs tabular-nums text-slate-500">Cao nhất {fmt(max)}</span>
      </div>
      <div className="relative">
        <div className="pointer-events-none absolute inset-x-0 top-0 border-t border-dashed border-slate-200" aria-hidden />
        <div className="flex h-44 items-end gap-[2px] border-b border-slate-300" onMouseLeave={() => setActive(null)}>
          {data.map((d, i) => (
            <button key={d.key} type="button" aria-label={`${d.title}: ${d.extra}`}
              onMouseEnter={() => setActive(i)} onFocus={() => setActive(i)} onBlur={() => setActive(null)}
              className={`group flex h-full min-w-0 flex-1 items-end rounded-t-[4px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 ${active === i ? "bg-brand-50" : ""}`}>
              <span className={`block w-full rounded-t-[4px] transition-colors ${active === i ? "bg-brand-700" : "bg-brand-500"}`}
                style={{ height: d.value ? `max(2px, ${(d.value / max) * 100}%)` : 0 }} />
            </button>
          ))}
        </div>
      </div>
      <div className="flex gap-[2px] text-[0.6875rem] tabular-nums text-slate-500" aria-hidden>
        {data.map((d, i) => <span key={d.key} className="min-w-0 flex-1 overflow-visible whitespace-nowrap text-center">{i % step === 0 ? d.tick : ""}</span>)}
      </div>
    </figure>
  );
}

/** Danh sách xếp hạng kèm thanh ngang (một màu, số liệu ghi bằng chữ bên cạnh). */
function BarList({ rows, unit = "khách" }: { rows: { name: string; value: number; sub?: string }[]; unit?: string }) {
  if (rows.length === 0) return <p className="text-sm text-slate-500">Chưa có dữ liệu.</p>;
  const max = Math.max(1, ...rows.map((r) => r.value));
  return (
    <ul className="space-y-2.5">
      {rows.map((r) => (
        <li key={r.name}>
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <span className="min-w-0 truncate text-slate-800" title={r.name}>{r.name}{r.sub && <span className="ml-1.5 text-xs text-slate-500">{r.sub}</span>}</span>
            <span className="shrink-0 tabular-nums text-slate-700">{fmt(r.value)} {unit}</span>
          </div>
          <div className="mt-1 h-2 rounded-full bg-slate-100" aria-hidden>
            <div className="h-full rounded-full bg-brand-500" style={{ width: `${(r.value / max) * 100}%` }} />
          </div>
        </li>
      ))}
    </ul>
  );
}

function DataTable({ caption, head, rows }: { caption: string; head: string[]; rows: (string | number)[][] }) {
  return (
    <div className="max-h-72 overflow-auto">
      <table className="w-full text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead><tr className="border-b border-slate-200 text-left text-slate-500">
          {head.map((h, i) => <th key={h} scope="col" className={`py-1.5 pr-3 font-medium ${i ? "text-right" : ""}`}>{h}</th>)}
        </tr></thead>
        <tbody className="divide-y divide-slate-100 tabular-nums text-slate-800">
          {rows.map((r) => <tr key={String(r[0])}>{r.map((c, i) => <td key={i} className={`py-1.5 pr-3 ${i ? "text-right" : ""}`}>{typeof c === "number" ? fmt(c) : c}</td>)}</tr>)}
        </tbody>
      </table>
    </div>
  );
}

/** Mục quản trị — lượt truy cập ẩn danh: theo ngày/giờ (giờ Việt Nam), trang, nguồn, thiết bị, quốc gia, chuyển đổi. */
export function TrafficPanel({ data }: { data: AdminTraffic }) {
  const [table, setTable] = useState(false);
  const f = data.funnel;
  const shortDay = (d: string) => `${d.slice(8, 10)}/${d.slice(5, 7)}`;

  const tiles = [
    { icon: Eye, label: "Lượt xem trang", value: fmt(data.totals.views), sub: data.totals.visitors ? `${(data.totals.views / data.totals.visitors).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} trang / khách` : "—" },
    { icon: Users, label: "Khách", value: fmt(data.totals.visitors), sub: "đếm không trùng trong từng ngày" },
    { icon: MousePointerClick, label: "Tỉ lệ bấm phân tích", value: f.rate === null ? "—" : `${Math.round(f.rate * 100)}%`,
      sub: `${fmt(f.analyze_runners)}/${fmt(f.analyze_viewers)} khách vào trang Phân tích · ${fmt(f.analyze_runs)} lượt chạy` },
  ];

  const toggle = (
    <button type="button" aria-pressed={table} onClick={() => setTable((t) => !t)}
      className={`inline-flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm font-medium text-slate-700 hover:bg-slate-100 ${focusRing}`}>
      <Table2 className="h-4 w-4" aria-hidden /> {table ? "Xem biểu đồ" : "Xem bảng số"}
    </button>
  );

  return (
    <section aria-labelledby="traffic-title" className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-3xl border border-brand-100 bg-white px-5 py-4 shadow-lg shadow-brand-900/5">
        <div>
          <h2 id="traffic-title" className="text-xl font-bold text-slate-900">Lượt truy cập</h2>
          <p className="text-sm text-slate-600">Ẩn danh: không cookie, không lưu IP. Giờ Việt Nam. Không tính bot và trang quản trị.</p>
        </div>
        {toggle}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        {tiles.map((t) => (
          <div key={t.label} className="rounded-3xl border border-brand-100 bg-white p-5 shadow-lg shadow-brand-900/5">
            <p className="flex items-center gap-2 text-sm text-slate-600"><t.icon className="h-4 w-4 text-brand-700" aria-hidden />{t.label}</p>
            <p className="mt-1 text-3xl font-semibold tabular-nums text-slate-900">{t.value}</p>
            <p className="mt-1 text-sm text-slate-500">{t.sub}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {data.days > 1 && (
          <Card title="Khách theo ngày">
            {table
              ? <DataTable caption="Lượt xem và khách theo ngày" head={["Ngày", "Lượt xem", "Khách"]} rows={data.daily.map((d) => [d.day, d.views, d.visitors])} />
              : <ColumnChart label="Số khách mỗi ngày" data={data.daily.map((d) => ({
                key: d.day, tick: shortDay(d.day), title: shortDay(d.day), value: d.visitors, extra: `${fmt(d.visitors)} khách · ${fmt(d.views)} lượt xem`,
              }))} />}
          </Card>
        )}
        <Card title={data.days > 1 ? "Khách theo giờ trong ngày" : "Khách theo giờ (hôm nay)"} className={data.days > 1 ? "" : "lg:col-span-2"}>
          {table
            ? <DataTable caption="Lượt xem và khách theo giờ" head={["Giờ", "Lượt xem", "Khách"]} rows={data.hourly.map((h) => [`${h.hour}h`, h.views, h.visitors])} />
            : <ColumnChart label="Số khách theo khung giờ" data={data.hourly.map((h) => ({
              key: String(h.hour), tick: `${h.hour}h`, title: `${h.hour}:00–${h.hour}:59`, value: h.visitors, extra: `${fmt(h.visitors)} khách · ${fmt(h.views)} lượt xem`,
            }))} />}
          <p className="mt-2 text-xs text-slate-500">Cộng dồn mọi ngày trong khoảng đã chọn — cho biết giờ nào nhiều người dùng nhất.</p>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Trang được xem nhiều nhất">
          {table
            ? <DataTable caption="Trang được xem" head={["Trang", "Lượt xem", "Khách"]} rows={data.pages.map((p) => [PAGE_LABEL[p.path] ?? p.path, p.views, p.visitors])} />
            : <BarList unit="lượt" rows={data.pages.map((p) => ({ name: PAGE_LABEL[p.path] ?? p.path, sub: `${p.path} · ${fmt(p.visitors)} khách`, value: p.views }))} />}
        </Card>
        <Card title="Nguồn truy cập">
          {table
            ? <DataTable caption="Nguồn truy cập" head={["Nguồn", "Khách"]} rows={data.sources.map((s) => [s.name, s.visitors])} />
            : <BarList rows={data.sources.map((s) => ({ name: s.name, value: s.visitors }))} />}
        </Card>
        <Card title="Thiết bị">
          <BarList rows={data.devices.map((d) => ({ name: DEVICE_LABEL[d.name] ?? d.name, value: d.visitors }))} />
        </Card>
        <Card title="Quốc gia">
          <BarList rows={data.countries.map((c) => ({ name: countryName(c.code), value: c.visitors }))} />
          <p className="mt-3 text-xs text-slate-500">Theo Vercel (tra từ IP, CVMatch không lưu IP). Hiếm khi thiếu thì đoán theo múi giờ và ngôn ngữ trình duyệt.</p>
        </Card>
      </div>
    </section>
  );
}
