import { CircleAlert, Info, Lightbulb, TriangleAlert } from "lucide-react";

import type { AtsIssue, AtsSeverity } from "@/types/extraction";

const SEVERITY: Record<AtsSeverity, { label: string; icon: typeof Info; chip: string; box: string }> = {
  high: { label: "Nên sửa ngay", icon: CircleAlert, chip: "bg-danger-50 text-danger-700 ring-danger-200",
          box: "border-danger-200" },
  medium: { label: "Nên sửa", icon: TriangleAlert, chip: "bg-warning-50 text-warning-800 ring-warning-200",
            box: "border-warning-200" },
  low: { label: "Lưu ý", icon: Info, chip: "bg-slate-100 text-slate-700 ring-slate-200", box: "border-slate-200" },
};
const ORDER: AtsSeverity[] = ["high", "medium", "low"];

/** 2.7 — Vấn đề bố cục khiến hệ thống lọc CV (ATS) đọc sai, kèm cách sửa. */
export function AtsIssueList({ issues }: { issues: AtsIssue[] }) {
  if (!issues.length) return null;
  const sorted = [...issues].sort((a, b) => ORDER.indexOf(a.severity) - ORDER.indexOf(b.severity));
  return (
    <section aria-labelledby="ats-issues-title" className="rounded-xl border border-slate-200 bg-slate-50/60 p-3 sm:p-4">
      <h3 id="ats-issues-title" className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-900">
        <TriangleAlert className="h-4 w-4 text-warning-700" aria-hidden />
        Bố cục CV có thể khiến ATS đọc sai ({issues.length})
      </h3>
      <ul className="space-y-2">
        {sorted.map((issue) => {
          const s = SEVERITY[issue.severity];
          const Icon = s.icon;
          return (
            <li key={issue.code} className={`rounded-lg border bg-white p-3 ${s.box}`}>
              <div className="flex flex-col items-start gap-2 sm:flex-row">
                <span className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ${s.chip}`}>
                  <Icon className="h-3.5 w-3.5" aria-hidden />
                  {s.label}
                </span>
                <p className="min-w-0 flex-1 text-sm text-slate-800">{issue.message}</p>
              </div>
              <p className="mt-2 flex items-start gap-1.5 text-sm text-slate-600">
                <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
                <span><span className="font-medium text-slate-700">Cách sửa: </span>{issue.tip}</span>
              </p>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
