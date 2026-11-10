"use client";

import { CircleAlert, CircleCheckBig, LoaderCircle, PenLine, RefreshCw, Sparkles, TrendingUp } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

import { CvEditor } from "@/components/cv/CvEditor";
import { suggestEdits } from "@/lib/api";
import { applySuggestion, pendingPlaceholders, PLACEHOLDER, type ApplyResult } from "@/lib/cvDocument";
import type { AnalysisResult, Suggestion } from "@/types/analysis";
import { SuggestionCard } from "./SuggestionCard";

const ORDER = { high: 0, medium: 1, low: 2 } as const;
const focusRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";

/** Trạng thái bản CV đang sửa — lưu cả gợi ý đã áp dụng và chỗ trống để "Hoàn tác" quay về đúng như trước. */
interface Draft { text: string; applied: number[]; tokens: string[] }
const MAX_UNDO = 50;
const TYPING_PAUSE_MS = 1500; // gõ liền một mạch tính là một bước hoàn tác

/** Mục 3 — Gợi ý chỉnh sửa CV (gọi AI khi người dùng bấm, để tiết kiệm lượt gọi) + sửa CV và tải về. */
export function SuggestionPanel({ cvText, analysis, onReanalyze, reanalyzing = false }: {
  cvText: string; analysis: AnalysisResult;
  /** "Theo dõi tiến bộ": phân tích lại CV đã sửa với cùng JD (trang /analyze truyền vào). */
  onReanalyze?: (text: string) => void; reanalyzing?: boolean;
}) {
  const [items, setItems] = useState<Suggestion[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [seconds, setSeconds] = useState(0);

  const [draft, setDraft] = useState<Draft>({ text: cvText, applied: [], tokens: [] });
  const [undo, setUndo] = useState<Draft[]>([]);
  const lastTyping = useRef(0);
  const editorRef = useRef<HTMLTextAreaElement>(null);
  const pending = useMemo(() => pendingPlaceholders(draft.text, draft.tokens), [draft.text, draft.tokens]);

  function commit(next: Draft) {
    setUndo((u) => [...u.slice(-(MAX_UNDO - 1)), draft]);
    setDraft(next);
  }

  function type(text: string) {
    const now = Date.now();
    if (now - lastTyping.current > TYPING_PAUSE_MS) commit({ ...draft, text });
    else setDraft({ ...draft, text });
    lastTyping.current = now;
  }

  function undoLast() {
    const prev = undo.at(-1);
    if (!prev) return;
    setUndo((u) => u.slice(0, -1));
    setDraft(prev);
    lastTyping.current = 0;
  }

  function apply(index: number, s: Suggestion, after: string): ApplyResult {
    const r = applySuggestion(draft.text, s, after);
    if (r.ok) {
      const tokens = [...new Set([...draft.tokens, ...(after.match(PLACEHOLDER) ?? [])])];
      commit({ text: r.text, applied: [...draft.applied, index], tokens });
      lastTyping.current = 0;
    }
    return r;
  }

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
      // Gợi ý dựa trên CV đang sửa (nếu đã sửa) để câu gốc còn tìm thấy khi áp dụng
      const { suggestions } = await suggestEdits(draft.text.trim() ? draft.text : cvText, analysis);
      setItems([...suggestions].sort((a, b) => ORDER[a.priority] - ORDER[b.priority]));
      setDraft((d) => ({ ...d, applied: [] }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  const high = items?.filter((s) => s.priority === "high").length ?? 0;
  const needInput = items?.filter((s) => s.needs_user_input).length ?? 0;

  return (
    <>
      <section aria-labelledby="suggest-title" className="rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 p-5 sm:p-7">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-cta text-brand-950 shadow-sm">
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
              className={`inline-flex min-h-12 items-center gap-2 rounded-xl bg-cta px-6 font-semibold text-brand-950 shadow-md transition hover:shadow-lg hover:brightness-110 disabled:cursor-not-allowed disabled:bg-none disabled:bg-slate-300 disabled:text-slate-600 disabled:shadow-none ${focusRing}`}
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
              {items.map((s, i) => (
                <SuggestionCard key={`${i}-${s.before ?? s.issue}`} s={s} applied={draft.applied.includes(i)}
                  onApply={(after) => apply(i, s, after)} />
              ))}
            </ul>
          </>
        )}
      </section>

      <CvEditor
        value={draft.text}
        onChange={type}
        original={cvText}
        canUndo={undo.length > 0}
        onUndo={undoLast}
        onReset={() => { commit({ text: cvText, applied: [], tokens: [] }); lastTyping.current = 0; }}
        pending={pending}
        jobTitle={analysis.job_title}
        editorRef={editorRef}
      />

      {onReanalyze && draft.text.trim() && draft.text.trim() !== cvText.trim() && (
        <section aria-labelledby="reanalyze-title"
          className="animate-fade-up flex flex-col gap-4 rounded-3xl border border-success-200 bg-gradient-to-br from-success-50 to-white p-5 shadow-lg shadow-success-900/5 sm:flex-row sm:items-center sm:p-6">
          <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-white text-success-700 shadow-sm">
            <TrendingUp className="h-6 w-6" aria-hidden />
          </span>
          <div className="min-w-0 flex-1">
            <h2 id="reanalyze-title" className="font-bold text-slate-900">Đã sửa CV? Xem điểm thay đổi thế nào</h2>
            <p className="mt-0.5 text-sm text-slate-600">
              Phân tích lại CV đã sửa với cùng JD và so với lần đầu (tốn 1 lượt phân tích).
              {pending.length > 0 && (
                <b className="text-warning-800"> Còn {pending.length} chỗ [số liệu] chưa điền — nên điền số thật trước.</b>
              )}
            </p>
          </div>
          <button type="button" disabled={reanalyzing} onClick={() => onReanalyze(draft.text)}
            className={`press inline-flex min-h-12 shrink-0 items-center justify-center gap-2 rounded-full bg-success-600 px-6 font-bold text-white shadow-md hover:-translate-y-0.5 hover:bg-success-700 disabled:translate-y-0 disabled:opacity-60 ${focusRing}`}>
            {reanalyzing ? <LoaderCircle className="h-5 w-5 animate-spin" aria-hidden /> : <RefreshCw className="h-5 w-5" aria-hidden />}
            {reanalyzing ? "Đang phân tích lại…" : "Phân tích lại với CV đã sửa"}
          </button>
        </section>
      )}
    </>
  );
}
