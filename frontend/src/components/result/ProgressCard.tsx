"use client";

import { ArrowRight, GitCompareArrows, Info, TrendingUp } from "lucide-react";
import Link from "next/link";
import { useMemo } from "react";

import { Delta, STATUS_LABEL } from "@/components/account/HistoryCompareView";
import { scoreTone } from "@/components/result/scoreColor";
import { focusRing } from "@/components/ui";
import { compareAnalyses } from "@/lib/compare";
import type { AnalysisResult } from "@/types/analysis";

export interface Round {
  result: AnalysisResult;
  cvText: string;
  jdText: string;
  at: number; // unix giây
}

const SHOW = 6;

/** "Theo dõi tiến bộ": so lần phân tích đầu tiên (CV gốc) với lần mới nhất (CV đã sửa), cùng một JD.
 *  Chạy hoàn toàn ở trình duyệt bằng compareAnalyses — không gọi thêm AI. */
export function ProgressCard({ first, current, rounds }: { first: Round; current: Round; rounds: number }) {
  const cmp = useMemo(() => compareAnalyses(
    { id: first.result.history_id ?? -1, created_at: first.at, cv_text: first.cvText, jd_text: first.jdText, result: first.result },
    { id: current.result.history_id ?? -2, created_at: current.at, cv_text: current.cvText, jd_text: current.jdText, result: current.result },
  ), [first, current]);

  const delta = Math.round(cmp.scoreDelta);
  const before = Math.round(first.result.overall_score);
  const after = Math.round(current.result.overall_score);
  const compareHref = first.result.history_id && current.result.history_id
    ? `/history/compare?a=${first.result.history_id}&b=${current.result.history_id}` : null;
  const headline = delta >= 3
    ? `Điểm tăng từ ${before} lên ${after}`
    : delta <= -3 ? `Điểm giảm từ ${before} xuống ${after}` : `Điểm gần như không đổi (${before} → ${after})`;

  return (
    <section aria-labelledby="progress-title"
      className="animate-fade-up overflow-hidden rounded-3xl border border-success-200 bg-white shadow-xl shadow-success-900/10">
      <div className="flex flex-wrap items-center gap-4 bg-gradient-to-r from-success-50 to-brand-50 p-5 sm:p-6">
        <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-white text-success-700 shadow-sm">
          <TrendingUp className="h-6 w-6" aria-hidden />
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-xs font-bold uppercase tracking-wide text-success-700">Tiến bộ của CV · sau {rounds} lần sửa</p>
          <h2 id="progress-title" className="mt-0.5 text-xl font-extrabold text-slate-900 sm:text-2xl">{headline}</h2>
        </div>
        <div className="flex items-center gap-3" aria-hidden>
          <span className={`text-3xl font-extrabold ${scoreTone(before).text} opacity-60`}>{before}</span>
          <ArrowRight className="h-5 w-5 text-slate-400" />
          <span className={`text-4xl font-extrabold ${scoreTone(after).text}`}>{after}</span>
          <Delta value={cmp.scoreDelta} />
        </div>
      </div>

      <div className="grid gap-5 p-5 sm:p-6 md:grid-cols-2">
        <div>
          <p className="mb-2 text-sm font-bold text-slate-900">Đã cải thiện ({cmp.improved.length})</p>
          {cmp.improved.length === 0 ? (
            <p className="text-sm text-slate-600">Chưa có yêu cầu nào chuyển sang trạng thái tốt hơn.</p>
          ) : (
            <ul className="space-y-1.5 text-sm">
              {cmp.improved.slice(0, SHOW).map((c, i) => (
                <li key={i} className="flex flex-wrap items-baseline justify-between gap-x-3">
                  <span className="text-slate-800">{c.requirement}</span>
                  <span className="text-xs">
                    <span className={STATUS_LABEL[c.before].cls}>{STATUS_LABEL[c.before].label}</span>
                    {" → "}
                    <b className={STATUS_LABEL[c.after].cls}>{STATUS_LABEL[c.after].label}</b>
                  </span>
                </li>
              ))}
              {cmp.improved.length > SHOW && <li className="text-xs text-slate-500">và {cmp.improved.length - SHOW} yêu cầu khác</li>}
            </ul>
          )}
        </div>
        <div>
          <p className="mb-2 text-sm font-bold text-slate-900">Vẫn chưa đạt ({cmp.stillMissing.length})</p>
          {cmp.stillMissing.length === 0 ? (
            <p className="text-sm text-success-700">Không còn yêu cầu nào thiếu ở cả hai lần.</p>
          ) : (
            <ul className="space-y-1.5 text-sm">
              {cmp.stillMissing.slice(0, SHOW).map((c, i) => <li key={i} className="text-slate-800">{c.requirement}</li>)}
              {cmp.stillMissing.length > SHOW && <li className="text-xs text-slate-500">và {cmp.stillMissing.length - SHOW} yêu cầu khác</li>}
            </ul>
          )}
          {cmp.keywordsGained.length > 0 && (
            <p className="mt-3 text-sm text-slate-700">
              <b className="text-success-700">+{cmp.keywordsGained.length} từ khoá ATS</b>: {cmp.keywordsGained.slice(0, 8).join(", ")}
            </p>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 px-5 py-3 text-sm sm:px-6">
        <p className="flex items-start gap-2 text-slate-600">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
          Điểm có thể dao động vài điểm giữa các lần chấm; hãy nhìn vào các yêu cầu đã chuyển trạng thái.
        </p>
        {compareHref && (
          <Link href={compareHref} className={`inline-flex min-h-11 items-center gap-1.5 rounded-lg font-semibold text-brand-700 hover:underline ${focusRing}`}>
            <GitCompareArrows className="h-4 w-4" aria-hidden /> So sánh chi tiết
          </Link>
        )}
      </div>
    </section>
  );
}
