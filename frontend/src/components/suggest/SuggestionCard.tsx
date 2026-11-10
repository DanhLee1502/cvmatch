"use client";

import { ArrowDown, Check, CircleAlert, ClipboardCheck, Copy, FilePlus2, PenLine } from "lucide-react";
import { useId, useState } from "react";

import type { ApplyResult } from "@/lib/cvDocument";
import type { Suggestion } from "@/types/analysis";

const PRIORITY = {
  high: { label: "Ưu tiên cao", cls: "bg-danger-50 text-danger-700 ring-danger-200" },
  medium: { label: "Nên sửa", cls: "bg-warning-50 text-warning-800 ring-warning-200" },
  low: { label: "Tuỳ chọn", cls: "bg-slate-100 text-slate-700 ring-slate-200" },
};

// Khớp với _PLACEHOLDER trong backend/app/services/suggestion/suggester.py
const PLACEHOLDER = /\[[^[\]]+\]/g;

function placeholderLabel(p: string) {
  return p === "[?]" ? "Số liệu thật" : p.slice(1, -1);
}

/** Chia câu gợi ý thành các đoạn chữ và chỗ trống cần điền. */
function splitAfter(after: string): { text: string; slot: number | null }[] {
  const parts: { text: string; slot: number | null }[] = [];
  let last = 0;
  let slot = 0;
  for (const m of after.matchAll(PLACEHOLDER)) {
    if (m.index! > last) parts.push({ text: after.slice(last, m.index), slot: null });
    parts.push({ text: m[0], slot: slot++ });
    last = m.index! + m[0].length;
  }
  if (last < after.length) parts.push({ text: after.slice(last), slot: null });
  return parts;
}

const focusRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";

const APPLIED_TEXT = {
  replaced: "Đã thay câu cũ trong CV.",
  inserted: "Đã thêm vào cuối mục tương ứng trong CV.",
  appended: "CV chưa có mục này nên đã thêm mục mới ở cuối CV.",
};

/** Cuộn tới ô sửa CV (components/cv/CvEditor.tsx). */
function showEditor() {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.getElementById("cv-editor")?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
}

export function SuggestionCard({ s, applied, onApply }: {
  s: Suggestion; applied: boolean; onApply: (after: string) => ApplyResult;
}) {
  const id = useId();
  const parts = s.after ? splitAfter(s.after) : [];
  const slots = parts.filter((p) => p.slot !== null);
  const [values, setValues] = useState<string[]>(() => slots.map(() => ""));
  const [copied, setCopied] = useState(false);
  const [checked, setChecked] = useState(false);
  const [result, setResult] = useState<ApplyResult | null>(null);
  const done = checked || applied;

  const missing = values.filter((v) => !v.trim()).length;
  const finalText = parts.map((p) => (p.slot === null ? p.text : values[p.slot].trim() || p.text)).join("");
  const prio = PRIORITY[s.priority];

  async function copy() {
    try {
      await navigator.clipboard.writeText(finalText);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      /* trình duyệt chặn clipboard — người dùng vẫn có thể bôi đen để chép */
    }
  }

  return (
    <li
      className={`rounded-2xl border p-4 transition sm:p-5 ${
        done ? "border-success-200 bg-success-50/50" : "border-slate-200 bg-white hover:border-brand-200 hover:shadow-sm"
      }`}
    >
      <div className="mb-3 flex flex-wrap items-center gap-2 text-xs font-medium">
        <span className={`rounded-full px-2.5 py-0.5 ring-1 ${prio.cls}`}>{prio.label}</span>
        <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-brand-700 ring-1 ring-brand-200">{s.section}</span>
        <label className="ml-auto inline-flex min-h-9 cursor-pointer items-center gap-2 rounded-lg px-2 text-sm text-slate-700 hover:bg-slate-50">
          <input
            type="checkbox"
            checked={done}
            onChange={(e) => setChecked(e.target.checked)}
            className="h-4 w-4 rounded accent-success-600"
          />
          Đã sửa
        </label>
      </div>

      {s.issue && <p className={`leading-relaxed ${done ? "text-slate-500" : "text-slate-800"}`}>{s.issue}</p>}

      {(s.before || s.after) && (
        <div className="mt-3 space-y-1.5 text-sm">
          {s.before && (
            <div className="rounded-xl bg-slate-50 px-3 py-2.5 text-slate-600 ring-1 ring-slate-200">
              <span className="mb-0.5 block text-xs font-semibold uppercase tracking-wide text-slate-500">Hiện tại</span>
              <span className="line-through decoration-danger-600/40">{s.before}</span>
            </div>
          )}
          {s.before && s.after && (
            <div className="flex justify-center" aria-hidden>
              <ArrowDown className="h-4 w-4 text-slate-400" />
            </div>
          )}
          {s.after && (
            <div className="rounded-xl bg-success-50 px-3 py-2.5 text-success-800 ring-1 ring-success-200">
              <span className="mb-0.5 block text-xs font-semibold uppercase tracking-wide text-success-700">Gợi ý</span>
              <span className="leading-relaxed">
                {parts.map((p, i) =>
                  p.slot === null ? (
                    <span key={i}>{p.text}</span>
                  ) : values[p.slot].trim() ? (
                    <mark key={i} className="rounded bg-success-200 px-1 text-success-800">{values[p.slot].trim()}</mark>
                  ) : (
                    <mark key={i} className="rounded bg-warning-200 px-1 font-semibold text-warning-900">{p.text}</mark>
                  ),
                )}
              </span>
            </div>
          )}
        </div>
      )}

      {s.needs_user_input && (
        <div className="mt-3 rounded-xl border border-warning-200 bg-warning-50 p-3 text-sm text-warning-900">
          <p className="flex items-center gap-1.5 font-semibold">
            <PenLine className="h-4 w-4" aria-hidden />
            Cần thông tin thật từ bạn
          </p>
          {s.question_for_user && <p className="mt-1 leading-relaxed">{s.question_for_user}</p>}
          {slots.length > 0 && (
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {slots.map((p, i) => (
                <div key={i} className="flex flex-col gap-1">
                  <label htmlFor={`${id}-slot-${i}`} className="text-xs font-medium text-warning-800">
                    {placeholderLabel(p.text)}
                  </label>
                  <input
                    id={`${id}-slot-${i}`}
                    value={values[i]}
                    onChange={(e) => setValues((v) => v.map((x, j) => (j === i ? e.target.value : x)))}
                    placeholder="Vd: 30%, 5 người, 2 tháng…"
                    className="min-h-11 rounded-lg border border-warning-300 bg-white px-3 text-base text-slate-900 outline-none transition focus:border-brand-600 focus:ring-2 focus:ring-brand-200"
                  />
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {s.after && (
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => setResult(onApply(finalText))}
            disabled={applied}
            className={`inline-flex min-h-11 items-center gap-2 rounded-xl bg-brand-700 px-4 text-sm font-semibold text-white transition hover:bg-brand-800 disabled:cursor-not-allowed disabled:bg-success-600 ${focusRing}`}
          >
            {applied ? <Check className="h-4 w-4" aria-hidden /> : <FilePlus2 className="h-4 w-4" aria-hidden />}
            {applied ? "Đã áp dụng vào CV" : "Áp dụng vào CV"}
          </button>
          <button
            type="button"
            onClick={copy}
            disabled={missing > 0}
            className={`inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-medium text-slate-800 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:border-slate-300 disabled:hover:bg-white disabled:hover:text-slate-800 ${focusRing}`}
          >
            {copied ? <ClipboardCheck className="h-4 w-4 text-success-600" aria-hidden /> : <Copy className="h-4 w-4" aria-hidden />}
            {copied ? "Đã sao chép" : "Sao chép câu gợi ý"}
          </button>
          {missing > 0 && !applied && (
            <span className="text-sm text-warning-800" aria-live="polite">
              Còn {missing} chỗ cần điền. Có thể điền ở trên, hoặc áp dụng trước rồi điền trong CV. Không có số liệu thật
              thì bỏ phần đó — đừng tự bịa.
            </span>
          )}
        </div>
      )}

      {result && (
        <p role="status" className={`mt-3 flex flex-wrap items-start gap-x-2 gap-y-1 text-sm ${result.ok ? "text-success-700" : "text-danger-700"}`}>
          {result.ok ? <Check className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /> : <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />}
          <span>
            {result.ok
              ? APPLIED_TEXT[result.mode]
              : "Không tìm thấy câu gốc trong CV (có thể bạn đã sửa dòng này). Hãy sao chép câu gợi ý rồi dán vào CV."}
          </span>
          <button type="button" onClick={showEditor}
            className={`rounded font-semibold underline underline-offset-4 hover:no-underline ${focusRing}`}>
            Xem trong CV
          </button>
        </p>
      )}
    </li>
  );
}
