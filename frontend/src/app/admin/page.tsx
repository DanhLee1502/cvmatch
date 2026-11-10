"use client";

import { LayoutDashboard, ShieldAlert, ThumbsDown, ThumbsUp } from "lucide-react";
import { useEffect, useState } from "react";

import { RequireLogin } from "@/components/account/RequireLogin";
import { TrafficPanel } from "@/components/admin/TrafficPanel";
import { PageHero } from "@/components/PageHero";
import { Card, ErrorAlert, Segmented } from "@/components/ui";
import { adminMe, adminOverview, adminTraffic, adminUsage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { compact, fmtDate, type AdminOverview, type AdminTraffic, type AdminUsage } from "@/types/account";

const FEATURE_LABEL: Record<string, string> = {
  analyze: "Phân tích CV", suggest: "Gợi ý chỉnh sửa", career: "Công cụ ứng tuyển", rank: "Xếp hạng CV",
  extract_file: "Đọc file CV", chat: "Chatbot", interview: "Phỏng vấn thử (chấm)", interview_stt: "Phỏng vấn thử (giọng nói)",
};
const PERIODS = [
  { value: "1", label: "24 giờ" }, { value: "7", label: "7 ngày" }, { value: "30", label: "30 ngày" }, { value: "90", label: "90 ngày" },
] as const;

/** Mục 8 — trang quản trị: người dùng, lượt dùng, token AI, phản hồi. Chỉ email trong ADMIN_EMAILS. */
export default function AdminPage() {
  return (
    <PageHero width="xl" eyebrow="Quản trị" icon={LayoutDashboard}
      title={<>Bảng điều khiển <span className="text-gradient">CVMatch</span></>}
      desc="Lượt truy cập, người dùng, lượt dùng, token AI và phản hồi.">
      <RequireLogin what="trang quản trị"><Admin /></RequireLogin>
    </PageHero>
  );
}

function Admin() {
  const { user } = useAuth();
  const [days, setDays] = useState<"1" | "7" | "30" | "90">("7");
  const [allowed, setAllowed] = useState<boolean | null>(null);
  const [ov, setOv] = useState<AdminOverview | null>(null);
  const [usage, setUsage] = useState<AdminUsage | null>(null);
  const [traffic, setTraffic] = useState<AdminTraffic | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let alive = true;
    adminMe().then((r) => { if (alive) setAllowed(r.is_admin); }).catch(() => { if (alive) setAllowed(false); });
    return () => { alive = false; };
  }, [user]);

  useEffect(() => {
    if (!allowed) return;
    let alive = true;
    Promise.all([adminOverview(Number(days)), adminUsage(Number(days)), adminTraffic(Number(days))])
      .then(([o, u, t]) => { if (alive) { setOv(o); setUsage(u); setTraffic(t); setError(null); } })
      .catch((e) => { if (alive) setError(e instanceof Error ? e.message : "Có lỗi xảy ra."); });
    return () => { alive = false; };
  }, [allowed, days]);

  if (allowed === false) {
    return (
      <p className="flex items-start gap-2 rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 p-5 text-slate-700">
        <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-warning-700" aria-hidden />
        Tài khoản này không có quyền quản trị. Thêm email vào <code className="rounded bg-slate-100 px-1">ADMIN_EMAILS</code> trong backend/.env rồi khởi động lại backend.
      </p>
    );
  }
  if (error) return <ErrorAlert message={error} />;
  if (!ov || !usage || !traffic) return <div className="h-48 animate-pulse rounded-3xl bg-white/80 shadow-lg shadow-brand-900/5" aria-busy="true" aria-label="Đang tải số liệu" />;

  const tokens = usage.llm_calls.reduce((s, r) => s + r.input_tokens + r.output_tokens, 0);
  const calls = usage.llm_calls.reduce((s, r) => s + r.calls, 0);
  const fb = ov.feedback.helpful + ov.feedback.not_helpful;
  const helpfulPct = fb ? Math.round((ov.feedback.helpful / fb) * 100) : null;
  const requests = usage.requests.reduce((s, r) => s + r.requests, 0);

  const tiles = [
    { label: "Lượt dùng chức năng AI", value: compact(requests), sub: `${usage.distinct_users} người dùng (IP/tài khoản)` },
    { label: "Lượt gọi AI", value: compact(calls), sub: `${compact(tokens)} token` },
    { label: "Tài khoản", value: compact(ov.users_total), sub: `+${ov.users_new} mới · ${ov.analyses_saved} lần phân tích đã lưu` },
    { label: "Phản hồi hữu ích", value: helpfulPct === null ? "—" : `${helpfulPct}%`, sub: `${ov.feedback.helpful} hữu ích · ${ov.feedback.not_helpful} chưa đúng` },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-slate-600">Số liệu trong khoảng</p>
        <Segmented label="Khoảng thời gian" value={days} onChange={setDays} options={[...PERIODS]} />
      </div>

      <TrafficPanel data={traffic} />

      <h2 className="pt-2 text-xl font-bold text-slate-900">Người dùng & AI</h2>
      <section aria-label="Chỉ số chính" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {tiles.map((t, i) => (
          <div key={t.label} className="rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 p-5">
            <p className="text-sm text-slate-600">{t.label}</p>
            <p className={`mt-1 font-semibold tabular-nums text-slate-900 ${i === 0 ? "text-5xl" : "text-3xl"}`}>{t.value}</p>
            <p className="mt-1 text-sm text-slate-500">{t.sub}</p>
          </div>
        ))}
      </section>

      <div className="grid gap-6 lg:grid-cols-5">
        <Card title="Token AI theo ngày và model" className="lg:col-span-3">
          {usage.llm_calls.length === 0 ? <p className="text-sm text-slate-500">Chưa có lượt gọi AI nào.</p> : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[32rem] text-sm">
                <caption className="sr-only">Số lượt gọi và token theo ngày, nhà cung cấp, model</caption>
                <thead><tr className="border-b border-slate-200 text-left text-slate-500">
                  <th scope="col" className="py-2 pr-3 font-medium">Ngày</th>
                  <th scope="col" className="py-2 pr-3 font-medium">Model</th>
                  <th scope="col" className="py-2 pr-3 text-right font-medium">Lượt</th>
                  <th scope="col" className="py-2 pr-3 text-right font-medium">Token vào</th>
                  <th scope="col" className="py-2 text-right font-medium">Token ra</th>
                </tr></thead>
                <tbody className="divide-y divide-slate-100 tabular-nums text-slate-800">
                  {usage.llm_calls.map((r) => (
                    <tr key={`${r.day}-${r.provider}-${r.model}`}>
                      <td className="py-2 pr-3">{r.day}</td>
                      <td className="py-2 pr-3"><span className="text-slate-500">{r.provider} · </span>{r.model}</td>
                      <td className="py-2 pr-3 text-right">{r.calls.toLocaleString("vi-VN")}</td>
                      <td className="py-2 pr-3 text-right">{r.input_tokens.toLocaleString("vi-VN")}</td>
                      <td className="py-2 text-right">{r.output_tokens.toLocaleString("vi-VN")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        <Card title="Lượt dùng theo chức năng" className="lg:col-span-2">
          {usage.requests.length === 0 ? <p className="text-sm text-slate-500">Chưa có lượt dùng nào.</p> : (
            <table className="w-full text-sm">
              <caption className="sr-only">Số yêu cầu, đơn vị hạn mức và số người dùng theo chức năng</caption>
              <thead><tr className="border-b border-slate-200 text-left text-slate-500">
                <th scope="col" className="py-2 pr-3 font-medium">Chức năng</th>
                <th scope="col" className="py-2 pr-3 text-right font-medium">Lượt</th>
                <th scope="col" className="py-2 text-right font-medium">Người</th>
              </tr></thead>
              <tbody className="divide-y divide-slate-100 tabular-nums text-slate-800">
                {usage.requests.map((r) => (
                  <tr key={r.feature}>
                    <td className="py-2 pr-3">{FEATURE_LABEL[r.feature] ?? r.feature}</td>
                    <td className="py-2 pr-3 text-right">{r.requests.toLocaleString("vi-VN")}</td>
                    <td className="py-2 text-right">{r.users.toLocaleString("vi-VN")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      </div>

      <Card title="Phản hồi gần đây">
        {ov.recent_feedback.length === 0 ? <p className="text-sm text-slate-500">Chưa có phản hồi nào trong khoảng này.</p> : (
          <ul className="divide-y divide-slate-100">
            {ov.recent_feedback.map((f) => (
              <li key={f.id} className="flex items-start gap-3 py-3 text-sm">
                {f.rating === "helpful"
                  ? <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-success-50 px-2.5 py-0.5 text-xs font-medium text-success-700 ring-1 ring-success-200"><ThumbsUp className="h-3.5 w-3.5" aria-hidden /> Hữu ích</span>
                  : <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-warning-50 px-2.5 py-0.5 text-xs font-medium text-warning-800 ring-1 ring-warning-200"><ThumbsDown className="h-3.5 w-3.5" aria-hidden /> Chưa đúng</span>}
                <div className="min-w-0 flex-1">
                  <p className="text-slate-800">{f.comment || <span className="text-slate-500">(không có góp ý)</span>}</p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {fmtDate(f.created_at)} · {f.email ?? "khách"} · trang {f.page || "—"}{f.analysis_id ? ` · phân tích #${f.analysis_id}` : ""}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
