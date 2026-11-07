import { BREAKDOWN_LABEL, type ScoreBreakdown } from "@/types/analysis";
import { scoreTone } from "./scoreColor";

/** 2.2 — Điểm từng tiêu chí, kèm trọng số và giải thích ngắn. */
export function BreakdownList({ breakdown }: { breakdown: ScoreBreakdown }) {
  const keys = Object.keys(BREAKDOWN_LABEL) as (keyof ScoreBreakdown)[];
  return (
    <ul className="space-y-4">
      {keys.map((key) => {
        const item = breakdown[key];
        const na = item.score === null;
        return (
          <li key={key}>
            <div className="flex items-baseline justify-between gap-2 text-sm">
              <span className="font-medium text-slate-800">
                {BREAKDOWN_LABEL[key]}
                {!na && <span className="ml-1.5 text-xs font-normal text-slate-500">trọng số {Math.round(item.weight * 100)}%</span>}
              </span>
              <span className={`font-semibold ${na ? "text-slate-500" : scoreTone(item.score!).text}`}>
                {na ? "Không áp dụng" : Math.round(item.score!)}
              </span>
            </div>
            <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-slate-100" aria-hidden>
              {!na && <div className={`h-full rounded-full ${scoreTone(item.score!).bar}`} style={{ width: `${item.score}%` }} />}
            </div>
            {item.details.length > 0 && <p className="mt-1 text-sm text-slate-600">{item.details.join(" · ")}</p>}
          </li>
        );
      })}
    </ul>
  );
}
