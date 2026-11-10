// Khớp với backend/app/api/routes/auth.py và history.py (mục 6)
import type { AnalysisResult } from "./analysis";

export interface User {
  id: number;
  email: string;
  name: string;
  created_at: number; // unix giây
  avatar_version?: number | null; // có ảnh đại diện → thời điểm đổi ảnh gần nhất
}

// Đăng ký đang chờ nhập mã gửi tới email — khớp với RegisterPending trong backend/app/api/routes/auth.py
export interface RegisterPending {
  verification_required: true;
  email: string;
  code_ttl_min: number;
}

// Hồ sơ tự viết — khớp với ProfileOut trong backend/app/api/routes/auth.py
export interface Profile {
  about: string;
  goals: string;
  career_direction: string;
  pending_email: string | null; // email mới đang chờ nhập mã xác nhận
}

export interface HistoryItem {
  id: number;
  created_at: number;
  job_title: string;
  overall_score: number;
  verdict: string;
  jd_preview: string;
}

export interface HistoryDetail {
  id: number;
  created_at: number;
  cv_text: string;
  jd_text: string;
  result: AnalysisResult;
}

// CV đã lưu trong tài khoản — khớp với backend/app/api/routes/cvs.py
export interface SavedCvItem {
  id: number;
  name: string;
  char_count: number;
  created_at: number;
  updated_at: number;
}

export interface SavedCv extends SavedCvItem {
  cv_text: string;
}

// Mục 8 — khớp với backend/app/api/routes/admin.py
export interface AdminOverview {
  users_total: number;
  users_new: number;
  analyses_saved: number;
  feedback: { helpful: number; not_helpful: number };
  recent_feedback: { id: number; created_at: number; rating: "helpful" | "not_helpful"; comment: string; page: string;
    analysis_id: number | null; email: string | null }[];
}

export interface AdminUsage {
  days: number;
  distinct_users: number;
  llm_calls: { day: string; provider: string; model: string; calls: number; input_tokens: number; output_tokens: number }[];
  requests: { feature: string; requests: number; units: number; users: number }[];
}

export interface AdminTraffic {
  days: number;
  totals: { views: number; visitors: number };
  daily: { day: string; views: number; visitors: number }[];
  hourly: { hour: number; views: number; visitors: number }[];
  pages: { path: string; views: number; visitors: number }[];
  sources: { name: string; visitors: number }[];
  devices: { name: string; visitors: number }[];
  countries: { code: string; visitors: number }[];
  funnel: { analyze_viewers: number; analyze_runners: number; analyze_runs: number; rate: number | null };
}

/** Số gọn kiểu Việt Nam, viết đủ đơn vị cho dễ đọc: 1.284 · 12,9 nghìn · 4,2 triệu */
export const compact = (n: number) =>
  new Intl.NumberFormat("vi-VN", {
    notation: n >= 10_000 ? "compact" : "standard", compactDisplay: "long", maximumFractionDigits: 1,
  }).format(n);

export const fmtDate = (unix: number) =>
  new Date(unix * 1000).toLocaleString("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });

// Theo dõi đơn ứng tuyển — khớp với backend/app/api/routes/applications.py
export type ApplicationStatus = "saved" | "applied" | "interview" | "offer" | "rejected";

export const APPLICATION_STATUS: Record<ApplicationStatus, { label: string; cls: string }> = {
  saved: { label: "Định nộp", cls: "bg-slate-100 text-slate-700 ring-slate-200" },
  applied: { label: "Đã nộp", cls: "bg-brand-50 text-brand-800 ring-brand-200" },
  interview: { label: "Phỏng vấn", cls: "bg-warning-50 text-warning-800 ring-warning-200" },
  offer: { label: "Nhận offer", cls: "bg-success-50 text-success-700 ring-success-200" },
  rejected: { label: "Không đạt", cls: "bg-danger-50 text-danger-700 ring-danger-200" },
};

export interface JobApplication {
  id: number;
  company: string;
  position: string;
  job_url: string | null;
  status: ApplicationStatus;
  applied_on: string | null; // YYYY-MM-DD
  notes: string;
  analysis_id: number | null;
  score: number | null;
  created_at: number;
  updated_at: number;
}

export type JobApplicationInput = Partial<Omit<JobApplication, "id" | "created_at" | "updated_at">> & { position: string };
