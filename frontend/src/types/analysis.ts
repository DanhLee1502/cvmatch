// Khớp với backend/app/schemas/analysis.py

export type Category = "required_skill" | "nice_to_have" | "experience" | "education";
export type Status = "met" | "partial" | "missing";
export type Level = "intern" | "fresher" | "junior" | "mid" | "senior" | "lead" | "manager" | "unknown";
export type LevelFit = "under" | "match" | "over" | "unknown";

export interface RequirementResult {
  requirement: string;
  category: Category;
  status: Status;
  evidence: string[];
  note: string;
}

export interface ScoreItem {
  score: number | null; // null = JD không yêu cầu mục này
  weight: number;
  details: string[];
}

export interface ScoreBreakdown {
  required_skills: ScoreItem;
  experience: ScoreItem;
  nice_to_have: ScoreItem;
  education: ScoreItem;
  keywords_ats: ScoreItem;
  presentation: ScoreItem;
}

export interface ExperienceFit {
  required_years: number | null;
  relevant_years: number | null;
  jd_level: Level;
  cv_level: Level;
  level_fit: LevelFit;
}

export interface Suggestion {
  section: string;
  issue: string;
  before?: string | null;
  after?: string | null;
  priority: "high" | "medium" | "low";
  needs_user_input: boolean;
  question_for_user?: string | null; // hỏi người dùng khi cần số liệu/thông tin thật
}

// Phân tích bổ sung theo quy tắc — không tính vào điểm (backend/app/services/matching/insights.py)
export type KeywordImportance = "critical" | "important" | "normal";
export interface KeywordDetail {
  keyword: string;
  importance: KeywordImportance;
  jd_count: number;
  cv_count: number;
  sections: string[];
  tip: string;
}
export type GapSeverity = "critical" | "major" | "minor";
export interface Gap { requirement: string; severity: GapSeverity; reason: string }
export type RecommendationLevel = "apply_now" | "apply_with_letter" | "stretch" | "not_yet" | "overqualified";
export interface Recommendation { level: RecommendationLevel; title: string; message: string }
export type RedFlagCategory = "salary" | "workload" | "culture" | "scam" | "vague";
export interface JdRedFlag { category: RedFlagCategory; phrase: string; note: string }

export interface AnalysisResult {
  job_title: string;
  overall_score: number;
  verdict: string;
  summary: string;
  breakdown: ScoreBreakdown;
  requirements: RequirementResult[];
  matched_skills: string[];
  missing_skills: { required: string[]; nice_to_have: string[] };
  experience_fit: ExperienceFit;
  keywords: { found: string[]; missing: string[] };
  suggestions: Suggestion[];
  ats_warnings: string[];
  soft_skills?: string[]; // kỹ năng mềm JD nhắc tới — không tính điểm
  history_id?: number | null; // có khi người dùng đã đăng nhập (đã lưu vào lịch sử)
  // Phân tích bổ sung (kết quả cũ trong lịch sử không có)
  strengths?: string[];
  keyword_details?: KeywordDetail[];
  gaps?: Gap[];
  recommendation?: Recommendation | null;
  jd_red_flags?: JdRedFlag[];
}

export const BREAKDOWN_LABEL: Record<keyof ScoreBreakdown, string> = {
  required_skills: "Kỹ năng bắt buộc",
  experience: "Kinh nghiệm",
  nice_to_have: "Kỹ năng ưu tiên",
  education: "Học vấn & chứng chỉ",
  keywords_ats: "Từ khoá (ATS)",
  presentation: "Trình bày",
};

export const CATEGORY_LABEL: Record<Category, string> = {
  required_skill: "Kỹ năng bắt buộc",
  nice_to_have: "Kỹ năng ưu tiên",
  experience: "Kinh nghiệm & công việc",
  education: "Học vấn & chứng chỉ",
};

export const LEVEL_LABEL: Record<Level, string> = {
  intern: "Thực tập",
  fresher: "Fresher",
  junior: "Junior",
  mid: "Middle",
  senior: "Senior",
  lead: "Lead",
  manager: "Quản lý",
  unknown: "Không rõ",
};
