// Khớp với backend/app/schemas/ranking.py (mục 7 — nhà tuyển dụng)

export const MAX_CANDIDATES = 30;

export interface RankedCandidate {
  rank: number;
  label: string;
  overall_score: number;
  verdict: string;
  required_coverage: string; // vd "4/5"
  missing_required: string[];
  strengths: string[];
  summary: string;
}

export interface FailedCandidate {
  label: string;
  error: string;
}

export interface RankingReport {
  job_title: string;
  total: number;
  ranked: RankedCandidate[];
  failed: FailedCandidate[];
}
