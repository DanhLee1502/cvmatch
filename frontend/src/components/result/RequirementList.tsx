"use client";

import { CircleCheck, CircleDashed, CircleX, type LucideIcon } from "lucide-react";
import { useState } from "react";

import { CATEGORY_LABEL, type Category, type RequirementResult, type Status } from "@/types/analysis";

const STATUS_STYLE: Record<Status, { icon: LucideIcon; label: string; chip: string }> = {
  met: { icon: CircleCheck, label: "Đáp ứng", chip: "bg-success-50 text-success-700 ring-success-200" },
  partial: { icon: CircleDashed, label: "Một phần", chip: "bg-warning-50 text-warning-800 ring-warning-200" },
  missing: { icon: CircleX, label: "Còn thiếu", chip: "bg-danger-50 text-danger-700 ring-danger-200" },
};
const ORDER: Category[] = ["required_skill", "experience", "nice_to_have", "education"];
type Filter = "all" | Status;

/** 2.3 + 2.4 — Từng yêu cầu của JD: trạng thái, bằng chứng trích từ CV, ghi chú. */
export function RequirementList({ requirements }: { requirements: RequirementResult[] }) {
  const [filter, setFilter] = useState<Filter>("all");
  const count = (s: Status) => requirements.filter((r) => r.status === s).length;
  const shown = requirements.filter((r) => filter === "all" || r.status === filter);

  const filters: { value: Filter; label: string }[] = [
    { value: "all", label: `Tất cả (${requirements.length})` },
    { value: "met", label: `Đáp ứng (${count("met")})` },
    { value: "partial", label: `Một phần (${count("partial")})` },
    { value: "missing", label: `Còn thiếu (${count("missing")})` },
  ];

  return (
    <div>
      <div className="mb-4 flex flex-wrap gap-2">
        {filters.map((f) => (
          <button
            key={f.value}
            type="button"
            aria-pressed={filter === f.value}
            onClick={() => setFilter(f.value)}
            className={`min-h-9 rounded-full px-3.5 text-sm font-medium ring-1 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2 ${
              filter === f.value ? "bg-brand-700 text-white ring-brand-600" : "bg-white text-slate-700 ring-slate-200 hover:bg-brand-50 hover:text-brand-700"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {ORDER.map((cat) => {
        const items = shown.filter((r) => r.category === cat);
        if (!items.length) return null;
        return (
          <section key={cat} className="mb-6 last:mb-0">
            <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">{CATEGORY_LABEL[cat]}</h3>
            <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200">
              {items.map((r, i) => {
                const s = STATUS_STYLE[r.status];
                const Icon = s.icon;
                return (
                  <li key={`${r.requirement}-${i}`} className="p-3 sm:p-4">
                    <div className="flex flex-col items-start gap-2 sm:flex-row sm:gap-3">
                      <span className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 sm:mt-0.5 ${s.chip}`}>
                        <Icon className="h-3.5 w-3.5" aria-hidden /> {s.label}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="font-medium text-slate-900">{r.requirement}</p>
                        {r.note && <p className="mt-0.5 text-sm text-slate-600">{r.note}</p>}
                        {r.evidence.map((q) => (
                          <blockquote key={q} className="mt-2 border-l-2 border-brand-200 pl-3 text-sm italic text-slate-600">
                            “{q}”
                          </blockquote>
                        ))}
                      </div>
                    </div>
                  </li>
                );
              })}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
