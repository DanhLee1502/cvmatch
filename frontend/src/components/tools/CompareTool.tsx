"use client";

import { CircleAlert, GitCompareArrows, Plus, Trophy, X } from "lucide-react";
import { useState } from "react";

import { scoreTone } from "@/components/result/scoreColor";
import { Button, Card, ErrorAlert, TextArea, focusRing, useElapsed } from "@/components/ui";
import { compareJobs } from "@/lib/api";
import type { JobComparison } from "@/types/career";

const MIN_JOBS = 2;
const MAX_JOBS = 5;

/** 5.3 — So sánh một CV với 2–5 JD, xếp theo mức phù hợp. */
export function CompareTool({ cvText, initialJd }: { cvText: string; initialJd: string }) {
  const [jds, setJds] = useState<string[]>(() => [initialJd, ""]);
  const [jobs, setJobs] = useState<JobComparison[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const elapsed = useElapsed(loading);

  const filled = jds.filter((j) => j.trim());
  const update = (i: number, v: string) => setJds((xs) => xs.map((x, j) => (j === i ? v : x)));

  async function run() {
    setError(null);
    setLoading(true);
    try {
      setJobs((await compareJobs(cvText, filled)).jobs);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  const ok = jobs?.filter((j) => !j.error && j.overall_score !== null)
    .sort((a, b) => (b.overall_score ?? 0) - (a.overall_score ?? 0)) ?? [];
  const failed = jobs?.filter((j) => j.error) ?? [];

  return (
    <div className="space-y-6">
      <Card title="So sánh nhiều JD" icon={GitCompareArrows}>
        <div className="space-y-4">
          <p className="text-sm text-slate-600">Dán 2–5 JD để biết CV của bạn hợp với vị trí nào nhất.</p>
          {jds.map((jd, i) => (
            <div key={i} className="relative">
              <TextArea id={`cmp-jd-${i}`} label={`JD ${i + 1}`} rows={5} value={jd} onChange={(e) => update(i, e.target.value)}
                placeholder="Dán nội dung JD…" />
              {jds.length > MIN_JOBS && (
                <button type="button" aria-label={`Xoá JD ${i + 1}`} onClick={() => setJds((xs) => xs.filter((_, j) => j !== i))}
                  className={`absolute right-1 top-0 flex h-9 w-9 items-center justify-center rounded-lg text-slate-500 hover:bg-danger-50 hover:text-danger-700 ${focusRing}`}>
                  <X className="h-4 w-4" aria-hidden />
                </button>
              )}
            </div>
          ))}
          <div className="flex flex-wrap items-center gap-3">
            {jds.length < MAX_JOBS && (
              <Button variant="secondary" icon={Plus} onClick={() => setJds((xs) => [...xs, ""])}>Thêm JD</Button>
            )}
            <Button onClick={run} loading={loading} disabled={!cvText.trim() || filled.length < MIN_JOBS}>
              {loading ? "Đang so sánh…" : `So sánh ${filled.length} JD`}
            </Button>
            <span className="text-sm text-slate-600" aria-live="polite">
              {loading ? `${elapsed}s — mỗi JD mất khoảng 15–40 giây` : filled.length < MIN_JOBS ? "Cần ít nhất 2 JD." : ""}
            </span>
          </div>
          <ErrorAlert message={error} />
        </div>
      </Card>

      {jobs && (
        <Card title="Kết quả so sánh">
          <ol className="space-y-3">
            {ok.map((j, rank) => {
              const tone = scoreTone(j.overall_score!);
              return (
                <li key={j.index} className={`rounded-xl border p-4 ${rank === 0 ? "border-brand-200 bg-brand-50/40" : "border-slate-200"}`}>
                  <div className="flex flex-wrap items-center gap-3">
                    <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full font-bold ${rank === 0 ? "bg-gradient-to-br from-brand-600 to-accent-600 text-white" : "bg-slate-100 text-slate-700"}`}>
                      {rank === 0 ? <Trophy className="h-4 w-4" aria-label="Phù hợp nhất" /> : rank + 1}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="font-semibold text-slate-900">{j.job_title || `JD ${j.index + 1}`}</p>
                      <p className="text-sm text-slate-500">JD {j.index + 1} · <span className={`font-medium ${tone.text}`}>{j.verdict}</span></p>
                    </div>
                    <span className={`text-2xl font-bold ${tone.text}`}>{Math.round(j.overall_score!)}<span className="text-sm font-medium text-slate-500">/100</span></span>
                  </div>
                  <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100" aria-hidden>
                    <div className={`h-full rounded-full ${tone.bar}`} style={{ width: `${j.overall_score}%` }} />
                  </div>
                  <p className="mt-2 text-sm text-slate-600">
                    <span className="font-medium text-slate-800">Kỹ năng bắt buộc còn thiếu: </span>
                    {j.missing_required.length ? j.missing_required.join(", ") : "không có"}
                  </p>
                </li>
              );
            })}
          </ol>
          {failed.map((j) => (
            <p key={j.index} className="mt-3 flex items-start gap-2 text-sm text-danger-700">
              <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              JD {j.index + 1}: {j.error}
            </p>
          ))}
        </Card>
      )}
    </div>
  );
}
