import type { HistoryDetail } from "@/types/account";
import { BREAKDOWN_LABEL, type RequirementResult, type ScoreBreakdown, type Status } from "@/types/analysis";

/** So sánh hai lần phân tích đã lưu (thường là cùng CV trước và sau khi sửa). Chạy hoàn toàn ở trình duyệt. */

const RANK: Record<Status, number> = { missing: 0, partial: 1, met: 2 };

export interface RequirementChange {
  requirement: string;
  before: Status;
  after: Status;
}

export interface AnalysisComparison {
  before: HistoryDetail; // lần cũ hơn
  after: HistoryDetail;  // lần mới hơn
  scoreDelta: number;
  sameCv: boolean;
  sameJd: boolean;
  breakdown: { key: keyof ScoreBreakdown; label: string; before: number | null; after: number | null; delta: number | null }[];
  improved: RequirementChange[];
  worsened: RequirementChange[];
  stillMissing: RequirementChange[];
  unchangedCount: number;
  onlyBefore: RequirementResult[];
  onlyAfter: RequirementResult[];
  keywordsGained: string[];
  keywordsLost: string[];
}

/** Chuẩn hoá để khớp cùng một yêu cầu giữa hai lần (AI có thể đổi hoa/thường, dấu câu, khoảng trắng). */
export const normalizeKey = (s: string) =>
  s.normalize("NFC").toLowerCase().replace(/[\s.,;:()"'“”‘’\-–—/]+/g, " ").trim();

const normText = (s: string) => s.replace(/\s+/g, " ").trim();

export function compareAnalyses(x: HistoryDetail, y: HistoryDetail): AnalysisComparison {
  const [before, after] = x.created_at <= y.created_at ? [x, y] : [y, x];
  const a = before.result;
  const b = after.result;

  const breakdown = (Object.keys(BREAKDOWN_LABEL) as (keyof ScoreBreakdown)[]).map((key) => {
    const p = a.breakdown[key].score;
    const q = b.breakdown[key].score;
    return { key, label: BREAKDOWN_LABEL[key], before: p, after: q, delta: p === null || q === null ? null : q - p };
  });

  const afterByKey = new Map(b.requirements.map((r) => [normalizeKey(r.requirement), r]));
  const matched = new Set<string>();
  const improved: RequirementChange[] = [];
  const worsened: RequirementChange[] = [];
  const stillMissing: RequirementChange[] = [];
  const onlyBefore: RequirementResult[] = [];
  let unchangedCount = 0;

  for (const r of a.requirements) {
    const key = normalizeKey(r.requirement);
    const other = afterByKey.get(key);
    if (!other || matched.has(key)) {
      onlyBefore.push(r);
      continue;
    }
    matched.add(key);
    const change = { requirement: other.requirement, before: r.status, after: other.status };
    if (RANK[other.status] > RANK[r.status]) improved.push(change);
    else if (RANK[other.status] < RANK[r.status]) worsened.push(change);
    else if (r.status !== "met") stillMissing.push(change);
    else unchangedCount++;
  }
  const onlyAfter = b.requirements.filter((r) => !matched.has(normalizeKey(r.requirement)));

  const foundBefore = new Set(a.keywords.found.map(normalizeKey));
  const foundAfter = new Set(b.keywords.found.map(normalizeKey));

  return {
    before,
    after,
    scoreDelta: b.overall_score - a.overall_score,
    sameCv: normText(before.cv_text) === normText(after.cv_text),
    sameJd: normText(before.jd_text) === normText(after.jd_text),
    breakdown,
    improved,
    worsened,
    stillMissing,
    unchangedCount,
    onlyBefore,
    onlyAfter,
    keywordsGained: b.keywords.found.filter((k) => !foundBefore.has(normalizeKey(k))),
    keywordsLost: a.keywords.found.filter((k) => !foundAfter.has(normalizeKey(k))),
  };
}
