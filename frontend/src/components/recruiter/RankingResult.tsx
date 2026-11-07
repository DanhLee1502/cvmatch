"use client";

import { ChevronDown, CircleAlert, Download, ShieldCheck, Trophy } from "lucide-react";
import { useState } from "react";

import { scoreTone } from "@/components/result/scoreColor";
import { Button, Card, CopyButton, ErrorAlert } from "@/components/ui";
import { rankingMarkdown } from "@/lib/api";
import type { RankingReport } from "@/types/ranking";

/** 7.1 + 7.2 — Bảng xếp hạng ứng viên và xuất báo cáo Markdown. */
export function RankingResult({ report }: { report: RankingReport }) {
  const [markdown, setMarkdown] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function getMarkdown(): Promise<string | null> {
    if (markdown) return markdown;
    setError(null);
    setExporting(true);
    try {
      const md = (await rankingMarkdown(report)).markdown;
      setMarkdown(md);
      return md;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
      return null;
    } finally {
      setExporting(false);
    }
  }

  async function download() {
    const md = await getMarkdown();
    if (!md) return;
    const url = URL.createObjectURL(new Blob([md], { type: "text/markdown;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url;
    const slug = (report.job_title || "ung-vien").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-+|-+$/g, "");
    a.download = `xep-hang-${slug || "ung-vien"}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <Card
      title={report.job_title ? `Xếp hạng · ${report.job_title}` : "Kết quả xếp hạng"}
      actions={
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" icon={Download} loading={exporting} onClick={download}>Tải báo cáo (.md)</Button>
          {markdown && <CopyButton text={markdown} label="Sao chép báo cáo" />}
        </div>
      }
    >
      <p className="mb-4 flex items-start gap-2 rounded-xl bg-brand-50 p-3 text-sm text-brand-700 ring-1 ring-brand-100">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
        Đã chấm {report.ranked.length}/{report.total} CV. Thông tin cá nhân (họ tên, email, SĐT, ngày sinh, giới tính…) được ẩn
        trước khi AI chấm. Đây là công cụ hỗ trợ — hãy xem lại CV gốc trước khi quyết định.
      </p>
      <ErrorAlert message={error} />

      <ol className="space-y-3">
        {report.ranked.map((c) => {
          const tone = scoreTone(c.overall_score);
          const top = c.rank === 1;
          return (
            <li key={`${c.rank}-${c.label}`}>
              <details className={`group rounded-xl border ${top ? "border-brand-200 bg-brand-50/40" : "border-slate-200 bg-white"} open:shadow-sm`}>
                <summary className="flex min-h-14 cursor-pointer list-none flex-wrap items-center gap-3 rounded-xl p-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 [&::-webkit-details-marker]:hidden">
                  <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full font-bold ${top ? "bg-gradient-to-br from-brand-600 to-accent-600 text-white" : "bg-slate-100 text-slate-700"}`}>
                    {top ? <Trophy className="h-4 w-4" aria-label="Hạng 1" /> : c.rank}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block break-all font-semibold text-slate-900 sm:truncate sm:break-normal" title={c.label}>{c.label}</span>
                    <span className="block text-sm text-slate-600">
                      <span className={`font-medium ${tone.text}`}>{c.verdict}</span> · Kỹ năng bắt buộc {c.required_coverage}
                    </span>
                  </span>
                  <span className={`text-2xl font-bold ${tone.text}`}>
                    {Math.round(c.overall_score)}<span className="text-sm font-medium text-slate-500">/100</span>
                  </span>
                  <ChevronDown className="h-5 w-5 shrink-0 text-slate-400 transition group-open:rotate-180" aria-hidden />
                  <span className="block h-1.5 w-full overflow-hidden rounded-full bg-slate-100" aria-hidden>
                    <span className={`block h-full rounded-full ${tone.bar}`} style={{ width: `${c.overall_score}%` }} />
                  </span>
                </summary>
                <div className="space-y-3 px-4 pb-4 text-sm">
                  {c.summary && <p className="leading-relaxed text-slate-700">{c.summary}</p>}
                  {c.strengths.length > 0 && (
                    <div>
                      <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">Điểm mạnh</p>
                      <div className="flex flex-wrap gap-1.5">
                        {c.strengths.map((s) => (
                          <span key={s} className="rounded-full bg-success-50 px-2.5 py-0.5 text-success-700 ring-1 ring-success-200">{s}</span>
                        ))}
                      </div>
                    </div>
                  )}
                  {c.missing_required.length > 0 && (
                    <div>
                      <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">Kỹ năng bắt buộc chưa đáp ứng đủ</p>
                      <div className="flex flex-wrap gap-1.5">
                        {c.missing_required.map((s) => (
                          <span key={s} className="rounded-full bg-danger-50 px-2.5 py-0.5 text-danger-700 ring-1 ring-danger-200">{s}</span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </details>
            </li>
          );
        })}
      </ol>

      {report.failed.length > 0 && (
        <div className="mt-4 rounded-xl border border-danger-200 bg-danger-50 p-3 text-sm text-danger-700">
          <p className="mb-1 font-semibold">Không đọc/chấm được {report.failed.length} CV</p>
          <ul className="space-y-1">
            {report.failed.map((f) => (
              <li key={f.label} className="flex items-start gap-2">
                <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                <span><span className="font-medium">{f.label}:</span> {f.error}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  );
}
