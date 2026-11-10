// Khớp với backend/app/schemas/career.py (mục 5 — công cụ bổ trợ)

export type Language = "vi" | "en";
export type Tone = "professional" | "friendly" | "concise";
export type QuestionCategory = "technical" | "behavioral" | "situational" | "gap";

export interface CoverLetter {
  letter: string;
  word_count: number;
  warnings: string[];
}

export interface InterviewQuestion {
  question: string;
  category: QuestionCategory;
  why_asked: string;
  answer_tips: string;
}

export interface InterviewAnswerFeedback {
  score: number; // 0-10
  verdict: string;
  strengths: string[];
  improvements: string[];
  improved_answer: string;
  warnings: string[];
}

export interface JobComparison {
  index: number; // vị trí ban đầu trong danh sách JD gửi lên
  job_title: string;
  overall_score: number | null;
  verdict: string;
  missing_required: string[];
  error: string | null;
}

export interface TranslatedCV {
  text: string;
  warnings: string[];
}

export const TONE_LABEL: Record<Tone, string> = {
  professional: "Chuyên nghiệp",
  friendly: "Thân thiện",
  concise: "Ngắn gọn",
};

export const QUESTION_CATEGORY_LABEL: Record<QuestionCategory, string> = {
  technical: "Chuyên môn",
  behavioral: "Hành vi",
  situational: "Tình huống",
  gap: "Điểm còn thiếu",
};
