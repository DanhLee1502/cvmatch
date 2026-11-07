"use client";

import { CircleAlert, CircleCheckBig, LoaderCircle, PenLine, RefreshCw, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";

import { suggestEdits } from "@/lib/api";
import type { AnalysisResult, Suggestion } from "@/types/analysis";
import { SuggestionCard } from "./SuggestionCard";

const ORDER = { high: 0, medium: 1, low: 2 } as const;
const focusRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2";

/** Mục 3 — Gợi ý chỉnh sửa CV (gọi AI khi người dùng bấm, để tiết kiệm lượt gọi). */
export function SuggestionPanel({ cvText, analysis }: { cvText: string; analysis: AnalysisResult }) {
  const [items, setItems] = useState<Suggestion[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    if (!loading) return;
    const start = Date.now();
    const id = setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => { clearInterval(id); setSeconds(0); };
  }, [loading]);

  async function run() {
    setError(null);
    setLoading(true);
    try {
      const { suggestions } = await suggestEdits(cvText, analysis);
      setItems([...suggestions].sort((a, b) => ORDER[a.priority] - ORDER[b.priority]));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  const high = items?.filter((s) => s.priority === "high").length ?? 0;
  const needInput = items?.filter((s) => s.needs_user_input).length ?? 0;

  return (
    <section aria-labelledby="suggest-title" className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand-600 to-accent-600 text-white shadow-sm">
            <Sparkles className="h-5 w-5" aria-hidden />
          </span>
          <div>
            <h2 id="suggest-title" className="text-lg font-semibold text-slate-900">Gợi ý chỉnh sửa CV</h2>
            <p className="mt-0.5 max-w-2xl text-sm leading-relaxed text-slate-600">
              Viết lại các dòng còn yếu và cách thể hiện yêu cầu JD mà CV chưa rõ. AI không được bịa số liệu — chỗ
              nào cần số thật sẽ để trống cho bạn điền.
            </p>
          </div>
        </div>
        {items && (
          <button
            type="button"
            onClick={run}
            disabled={loading}
            className={`inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-50 ${focusRing}`}
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} aria-hidden />
            Tạo lại
          </button>
        )}
      </div>

      {!items && (
        <div className="mt-5 flex flex-col items-center gap-2 rounded-2xl bg-gradient-to-br from-brand-50 to-accent-500/5 px-4 py-8 text-center">
          <button
            type="button"
            onClick={run}
            disabled={loading}
            className={`inline-flex min-h-12 items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-accent-600 px-6 font-semibold text-white shadow-md transition hover:shadow-lg hover:brightness-110 disabled:cursor-not-allowed disabled:from-slate-300 disabled:to-slate-300 disabled:shadow-none ${focusRing}`}
          >
            {loading ? <LoaderCircle className="h-5 w-5 animate-spin" aria-hidden /> : <Sparkles className="h-5 w-5" aria-hidden />}
            {loading ? "Đang soạn gợi ý…" : "Tạo gợi ý chỉnh sửa"}
          </button>
          <p className="text-sm text-slate-600" aria-live="polite">
            {loading ? `Đang soạn gợi ý (${seconds}s — thường mất 15–60 giây)` : "Mất thêm một lượt gọi AI."}
          </p>
        </div>
      )}

      {error && (
        <p role="alert" className="mt-4 flex items-start gap-2 rounded-xl bg-danger-50 p-3 text-sm text-danger-700 ring-1 ring-danger-200">
          <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          {error}
        </p>
      )}

      {items && items.length === 0 && (
        <p className="mt-4 flex items-center gap-2 rounded-xl bg-success-50 p-3 text-sm text-success-800 ring-1 ring-success-200">
          <CircleCheckBig className="h-4 w-4 shrink-0" aria-hidden />
          Không có gợi ý nào — CV đã thể hiện tốt các yêu cầu của JD.
        </p>
      )}

      {items && items.length > 0 && (
        <>
          <div className="mt-4 mb-3 flex flex-wrap gap-2 text-sm">
            <span className="rounded-full bg-slate-100 px-3 py-1 font-medium text-slate-700">{items.length} gợi ý</span>
            {high > 0 && (
              <span className="rounded-full bg-danger-50 px-3 py-1 font-medium text-danger-700">{high} ưu tiên cao</span>
            )}
            {needInput > 0 && (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-warning-50 px-3 py-1 font-medium text-warning-800">
                <PenLine className="h-3.5 w-3.5" aria-hidden />
                {needInput} cần bạn điền số liệu thật
              </span>
            )}
          </div>
          <ul className="space-y-3">
            {items.map((s, i) => <SuggestionCard key={`${i}-${s.before ?? s.issue}`} s={s} />)}
          </ul>
        </>
      )}
    </section>
  );
}
