"use client";

import { ArrowDownRight, ArrowLeft, ArrowRight, ArrowUpRight, CircleAlert, Info, Minus } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { RequireLogin } from "@/components/account/RequireLogin";
import { scoreTone } from "@/components/result/scoreColor";
import { Card, ErrorAlert, focusRing } from "@/components/ui";
import { getHistory } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { compareAnalyses, type AnalysisComparison, type RequirementChange } from "@/lib/compare";
import { fmtDate } from "@/types/account";
import type { Status } from "@/types/analysis";

export const STATUS_LABEL: Record<Status, { label: string; cls: string }> = {
  met: { label: "Đáp ứng", cls: "text-success-700" },
  partial: { label: "Một phần", cls: "text-warning-800" },
  missing: { label: "Còn thiếu", cls: "text-danger-700" },
};

export function HistoryCompareView() {
  return <RequireLogin what="so sánh"><Compare /></RequireLogin>;
}

function Compare() {
  const params = useSearchParams();
  const { user } = useAuth();
  const a = Number(params.get("a"));
  const b = Number(params.get("b"));
  const valid = Number.isInteger(a) && Number.isInteger(b) && a > 0 && b > 0 && a !== b;
  const [cmp, setCmp] = useState<AnalysisComparison | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user || !valid) return;
    let alive = true;
    Promise.all([getHistory(a), getHistory(b)])
      .then(([x, y]) => { if (alive) setCmp(compareAnalyses(x, y)); })
      .catch((e) => { if (alive) setError(e instanceof Error ? e.message : "Có lỗi xảy ra."); });
    return () => { alive = false; };
  }, [a, b, valid, user]);

  const back = (
    <Link href="/history" className={`inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-medium text-slate-700 hover:bg-slate-50 ${focusRing}`}>
      <ArrowLeft className="h-4 w-4" aria-hidden /> Lịch sử
    </Link>
  );

  if (!valid || error) {
    return (
      <div className="space-y-4">
        {back}
        <ErrorAlert message={error ?? "Hãy chọn đúng 2 lần phân tích khác nhau trong Lịch sử để so sánh."} />
      </div>
    );
  }
  if (!cmp) return <div className="h-64 animate-pulse rounded-3xl bg-white/80 shadow-lg shadow-brand-900/5" aria-busy="true" aria-label="Đang tải" />;

  const { before, after } = cmp;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        {back}
      </div>

      {/* Điểm tổng hai lần */}
      <section className="rounded-3xl border border-brand-100 bg-white p-5 shadow-xl shadow-brand-900/10 sm:p-7">
        <div className="grid items-center gap-4 sm:grid-cols-[1fr_auto_1fr]">
          <ScoreSide label="Lần trước" item={before} />
          <div className="flex justify-center">
            <Delta value={cmp.scoreDelta} big />
          </div>
          <ScoreSide label="Lần sau" item={after} />
        </div>
        <div className="mt-5 space-y-2 border-t border-brand-100 pt-4 text-sm">
          <p className="flex items-start gap-2 text-slate-700">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
            {cmp.sameCv ? "Hai lần dùng cùng một CV." : `CV đã thay đổi (${before.cv_text.length.toLocaleString("vi-VN")} → ${after.cv_text.length.toLocaleString("vi-VN")} ký tự).`}
            {" "}{cmp.sameJd ? "Cùng một JD." : ""}
          </p>
          {!cmp.sameJd && (
            <p className="flex items-start gap-2 rounded-xl bg-warning-50 p-3 text-warning-900 ring-1 ring-warning-200">
              <CircleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning-700" aria-hidden />
              Hai lần dùng JD khác nhau, nên chênh lệch điểm có thể do JD chứ không chỉ do CV. So sánh chính xác nhất khi giữ nguyên JD và chỉ sửa CV.
            </p>
          )}
          {cmp.sameCv && cmp.sameJd && (
            <p className="text-slate-600">CV và JD giống hệt nhau — chênh lệch (nếu có) là do AI chấm dao động giữa các lần.</p>
          )}
        </div>
      </section>

      <Card title="Điểm theo tiêu chí">
        <div>
          <table className="w-full table-fixed text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
                <th className="pb-2 font-semibold">Tiêu chí</th>
                <th className="w-12 pb-2 text-right font-semibold sm:w-20">Trước</th>
                <th className="w-12 pb-2 text-right font-semibold sm:w-20">Sau</th>
                <th className="w-16 pb-2 text-right font-semibold sm:w-24"><span className="sm:hidden">Đổi</span><span className="hidden sm:inline">Thay đổi</span></th>
              </tr>
            </thead>
            <tbody>
              {cmp.breakdown.map((r) => (
                <tr key={r.key} className="border-t border-slate-100">
                  <td className="py-2.5 pr-2 font-medium text-slate-800">{r.label}</td>
                  <td className="py-2.5 text-right text-slate-700">{r.before === null ? "—" : Math.round(r.before)}</td>
                  <td className="py-2.5 text-right font-semibold text-slate-900">{r.after === null ? "—" : Math.round(r.after)}</td>
                  <td className="py-2.5 text-right">{r.delta === null ? <span className="text-slate-400">—</span> : <Delta value={r.delta} />}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <ChangeList title={`Đã cải thiện (${cmp.improved.length})`} items={cmp.improved}
          empty="Chưa có yêu cầu nào chuyển sang trạng thái tốt hơn." />
        <ChangeList title={`Vẫn chưa đạt (${cmp.stillMissing.length})`} items={cmp.stillMissing}
          empty="Không còn yêu cầu nào thiếu ở cả hai lần." />
        {cmp.worsened.length > 0 && (
          <ChangeList title={`Bị đánh giá thấp hơn (${cmp.worsened.length})`} items={cmp.worsened} empty="" />
        )}
        <Card title="Từ khoá ATS">
          <div className="space-y-3 text-sm">
            <KeywordRow label="Mới có trong CV" items={cmp.keywordsGained} cls="bg-success-50 text-success-700 ring-success-200" />
            <KeywordRow label="Không còn tìm thấy" items={cmp.keywordsLost} cls="bg-danger-50 text-danger-700 ring-danger-200" />
            <p className="text-slate-600">
              Từ khoá đã có: {before.result.keywords.found.length} → <b className="text-slate-900">{after.result.keywords.found.length}</b>
              {" "}/ {after.result.keywords.found.length + after.result.keywords.missing.length}
            </p>
          </div>
        </Card>
      </div>

      {cmp.unchangedCount > 0 && (
        <p className="text-sm text-slate-600">{cmp.unchangedCount} yêu cầu vẫn đáp ứng ở cả hai lần.</p>
      )}

      {(cmp.onlyBefore.length > 0 || cmp.onlyAfter.length > 0) && (
        <Card title="Yêu cầu chỉ có ở một lần">
          <p className="mb-3 text-sm text-slate-600">
            AI tách yêu cầu từ JD ở mỗi lần nên cách diễn đạt có thể khác nhau, hoặc JD đã thay đổi. Những yêu cầu này không ghép cặp được.
          </p>
          <div className="grid gap-4 md:grid-cols-2">
            {[{ title: "Chỉ ở lần trước", items: cmp.onlyBefore }, { title: "Chỉ ở lần sau", items: cmp.onlyAfter }].map(({ title, items }) => (
              <div key={title}>
                <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">{title} ({items.length})</p>
                <ul className="space-y-1 text-sm">
                  {items.map((r, i) => (
                    <li key={i} className="flex justify-between gap-3">
                      <span className="text-slate-800">{r.requirement}</span>
                      <span className={`shrink-0 font-medium ${STATUS_LABEL[r.status].cls}`}>{STATUS_LABEL[r.status].label}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

function ScoreSide({ label, item }: { label: string; item: AnalysisComparison["before"] }) {
  const tone = scoreTone(item.result.overall_score);
  return (
    <Link href={`/history/${item.id}`} className={`group block rounded-2xl bg-brand-50/50 p-4 text-center ring-1 ring-brand-100 transition hover:bg-brand-50 ${focusRing}`}>
      <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">{label}</p>
      <p className={`mt-1 text-4xl font-extrabold ${tone.text}`}>{Math.round(item.result.overall_score)}</p>
      <p className={`text-sm font-semibold ${tone.text}`}>{item.result.verdict}</p>
      <p className="mt-1 truncate text-sm text-slate-700">{item.result.job_title || "(chưa rõ vị trí)"}</p>
      <p className="text-xs text-slate-500">{fmtDate(item.created_at)}</p>
      <span className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-brand-700 group-hover:underline">
        Xem chi tiết <ArrowRight className="h-3 w-3" aria-hidden />
      </span>
    </Link>
  );
}

export function Delta({ value, big = false }: { value: number; big?: boolean }) {
  const v = Math.round(value);
  const [Icon, cls, text] =
    v > 0 ? [ArrowUpRight, "bg-success-50 text-success-700 ring-success-200", `+${v}`]
      : v < 0 ? [ArrowDownRight, "bg-danger-50 text-danger-700 ring-danger-200", `${v}`]
        : [Minus, "bg-slate-100 text-slate-600 ring-slate-200", "0"];
  return (
    <span className={`inline-flex items-center gap-1 rounded-full font-bold ring-1 ${cls} ${big ? "px-4 py-2 text-lg" : "px-2 py-0.5 text-xs"}`}>
      <Icon className={big ? "h-5 w-5" : "h-3.5 w-3.5"} aria-hidden />
      {text}{big && " điểm"}
    </span>
  );
}

function ChangeList({ title, items, empty }: { title: string; items: RequirementChange[]; empty: string }) {
  return (
    <Card title={title}>
      {items.length === 0 ? (
        <p className="text-sm text-slate-600">{empty}</p>
      ) : (
        <ul className="space-y-2.5 text-sm">
          {items.map((c, i) => (
            <li key={i} className="border-b border-slate-100 pb-2 last:border-0 last:pb-0">
              <p className="font-medium text-slate-900">{c.requirement}</p>
              <p className="mt-0.5 flex flex-wrap items-center gap-1.5 text-xs">
                <span className={STATUS_LABEL[c.before].cls}>{STATUS_LABEL[c.before].label}</span>
                <ArrowRight className="h-3 w-3 text-slate-400" aria-hidden />
                <span className={`font-semibold ${STATUS_LABEL[c.after].cls}`}>{STATUS_LABEL[c.after].label}</span>
              </p>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function KeywordRow({ label, items, cls }: { label: string; items: string[]; cls: string }) {
  return (
    <div>
      <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">{label} ({items.length})</p>
      {items.length === 0 ? <p className="text-slate-500">Không có</p> : (
        <div className="flex flex-wrap gap-1.5">
          {items.map((k) => <span key={k} className={`rounded-full px-2.5 py-0.5 ring-1 ${cls}`}>{k}</span>)}
        </div>
      )}
    </div>
  );
}
