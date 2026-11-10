// Khớp với backend/app/schemas/interview.py — phỏng vấn thử bằng giọng nói
import type { QuestionCategory } from "./career";

export type AnswerMode = "voice" | "text";

export interface SessionAnswerIn {
  question: string;
  category: QuestionCategory | null;
  answer: string;
  mode: AnswerMode;
  duration_s: number | null;
}

export interface SpeakingMetrics {
  words: number;
  duration_s: number | null;
  words_per_min: number | null;
  pace: "slow" | "ok" | "fast" | "unknown";
  length: "empty" | "short" | "ok" | "long";
  fillers: Record<string, number>;
  filler_count: number;
  notes: string[];
}

export interface SessionAnswerResult {
  question: string;
  category: QuestionCategory | null;
  answer: string;
  mode: AnswerMode;
  score: number; // 0–10
  verdict: string;
  tip: string;
  metrics: SpeakingMetrics;
}

export interface SessionGradeResponse {
  overall_score: number; // 0–100
  summary: string;
  strengths: string[];
  improvements: string[];
  delivery: string[];
  answers: SessionAnswerResult[];
  remaining_sessions: number | null;
}

export interface InterviewQuota {
  sessions_left: number;
  sessions_per_day: number;
  transcribe_left: number;
  server_transcribe: boolean;
  server_tts?: boolean; // máy chủ đọc được câu hỏi thành tiếng (cho trình duyệt không có giọng đúng ngôn ngữ)
}
