import type { AnalysisResult, Suggestion } from "@/types/analysis";
import type {
  CoverLetter, InterviewAnswerFeedback, InterviewQuestion, JobComparison, Language, QuestionCategory, Tone, TranslatedCV,
} from "@/types/career";
import type {
  AdminOverview, AdminTraffic, AdminUsage, HistoryDetail, HistoryItem, JobApplication, JobApplicationInput, Profile,
  RegisterPending, SavedCv, SavedCvItem, User,
} from "@/types/account";
import type { RankingReport } from "@/types/ranking";
import type { ExtractionResult } from "@/types/extraction";
import type { CvBlock } from "@/lib/cvDocument";
import type { InterviewQuota, SessionAnswerIn, SessionGradeResponse } from "@/types/interview";
import { API_URL, ensureAwake, isGatewayError, markAlive, markSuspect } from "@/lib/backend";
import { consentHeaders, setConsent } from "@/lib/consent";
import { shrinkImage } from "@/lib/image";

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

/** Gửi request, xử lý máy chủ đang ngủ/lỗi chung; trả về Response đã kiểm tra `ok`. */
async function send(path: string, init: RequestInit = {}, retried = false): Promise<Response> {
  const canRetry = (init.method ?? "GET").toUpperCase() === "GET" && !retried; // chỉ gửi lại request chỉ đọc
  let res: Response;
  try {
    await ensureAwake(init.signal);
    // credentials: gửi kèm cookie phiên đăng nhập (mục 6) — backend cho phép CORS có credentials
    // Header đồng ý xử lý dữ liệu: máy chủ yêu cầu với các chức năng gửi CV/câu hỏi tới AI
    const headers = { ...consentHeaders(), ...(init.headers as Record<string, string> | undefined) };
    res = await fetch(`${API_URL}${path}`, { credentials: "include", ...init, headers });
  } catch {
    markSuspect();
    if (canRetry) return send(path, init, true);
    throw new ApiError("Không kết nối được máy chủ. Hãy thử lại sau ít phút.", 0);
  }
  if (await isGatewayError(res)) {
    markSuspect();
    if (canRetry) return send(path, init, true);
    throw new ApiError("Máy chủ vừa khởi động lại nên chưa xử lý được yêu cầu. Bạn bấm thử lại giúp nhé.", res.status);
  }
  markAlive();
  if (!res.ok) {
    let message = `Lỗi ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail)) message = "Dữ liệu không hợp lệ. Hãy kiểm tra lại.";
    } catch {
      /* body không phải JSON */
    }
    if (res.status === 428) setConsent(false); // chưa đồng ý / điều khoản đổi phiên bản → hiện lại ô đồng ý
    throw new ApiError(message, res.status);
  }
  return res;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await send(path, init);
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ---- Mục 6: Tài khoản & lịch sử ----

export const getMe = () => request<User | null>("/api/auth/me");
/** Đăng ký: máy chủ bật xác minh email → trả về RegisterPending (nhập mã ở bước sau); tắt → tạo tài khoản ngay. */
export const register = (email: string, password: string, name: string, acceptTerms: boolean) =>
  request<User | RegisterPending>("/api/auth/register", json({ email, password, name, accept_terms: acceptTerms }));
/** Kèm mật khẩu đã đặt ở bước 1: người khác gửi đăng ký trùng email không chiếm được tài khoản. */
export const verifyRegistration = (email: string, code: string, password: string) =>
  request<User>("/api/auth/register/verify", json({ email, code, password }));
export const resendRegistrationCode = (email: string) =>
  request<{ ok: boolean }>("/api/auth/register/resend", json({ email }));
export const login = (email: string, password: string) => request<User>("/api/auth/login", json({ email, password }));
export const logout = () => request<void>("/api/auth/logout", { method: "POST" });
export const changePassword = (currentPassword: string, newPassword: string) =>
  request<void>("/api/auth/password", json({ current_password: currentPassword, new_password: newPassword }));
export const forgotPassword = (email: string) => request<{ ok: boolean }>("/api/auth/forgot-password", json({ email }));
export const verifyResetCode = (email: string, code: string) =>
  request<void>("/api/auth/verify-reset-code", json({ email, code }));
export const resetPassword = (email: string, code: string, newPassword: string) =>
  request<void>("/api/auth/reset-password", json({ email, code, new_password: newPassword }));
/** Xoá tài khoản — cần nhập lại mật khẩu. */
export const deleteAccount = (password: string) => request<void>("/api/auth/me/delete", json({ password }));

export const getProfile = () => request<Profile>("/api/auth/profile");
export const updateProfile = (body: { name: string; about: string; goals: string; career_direction: string }) =>
  request<Profile>("/api/auth/profile", { ...json(body), method: "PUT" });
export async function uploadAvatar(file: File): Promise<User> {
  const form = new FormData();
  form.append("file", file);
  return request<User>("/api/auth/avatar", { method: "PUT", body: form });
}
export const deleteAvatar = () => request<User>("/api/auth/avatar", { method: "DELETE" });
/** Địa chỉ ảnh đại diện (null nếu chưa có). Kèm phiên bản để trình duyệt tải ảnh mới ngay sau khi đổi. */
export const avatarUrl = (user: User) =>
  user.avatar_version ? `${API_URL}/api/auth/avatar?v=${Math.round(user.avatar_version * 1000)}` : null;
/** Đổi email: mã xác nhận được gửi về email hiện tại. */
export const requestEmailChange = (newEmail: string, password: string) =>
  request<Profile>("/api/auth/email/request", json({ new_email: newEmail, password }));
export const cancelEmailChange = () => request<void>("/api/auth/email/request", { method: "DELETE" });
export const confirmEmailChange = (code: string) => request<User>("/api/auth/email/confirm", json({ code }));

export const listHistory = (limit = 20, offset = 0) =>
  request<{ items: HistoryItem[]; total: number }>(`/api/history?limit=${limit}&offset=${offset}`);
export const getHistory = (id: number) => request<HistoryDetail>(`/api/history/${id}`);
export const deleteHistory = (id: number) => request<void>(`/api/history/${id}`, { method: "DELETE" });
export const deleteAllHistory = () => request<void>("/api/history", { method: "DELETE" });

export const listSavedCvs = () => request<SavedCvItem[]>("/api/cvs");
export const getSavedCv = (id: number) => request<SavedCv>(`/api/cvs/${id}`);
export const saveCv = (name: string, cvText: string) => request<SavedCv>("/api/cvs", json({ name, cv_text: cvText }));

// Theo dõi đơn ứng tuyển
export const listApplications = () => request<JobApplication[]>("/api/applications");
export const createApplication = (body: JobApplicationInput) => request<JobApplication>("/api/applications", json(body));
export const updateApplication = (id: number, body: Partial<JobApplicationInput>) =>
  request<JobApplication>(`/api/applications/${id}`, { ...json(body), method: "PATCH" });
export const deleteApplication = (id: number) => request<void>(`/api/applications/${id}`, { method: "DELETE" });
export const deleteSavedCv = (id: number) => request<void>(`/api/cvs/${id}`, { method: "DELETE" });

// ---- Mục 8: Phản hồi & quản trị ----

export const sendFeedback = (body: { rating: "helpful" | "not_helpful"; comment?: string; page?: string; analysis_id?: number | null }) =>
  request<{ id: number }>("/api/feedback", json(body));
export const adminMe = () => request<{ is_admin: boolean }>("/api/admin/me");
export const adminOverview = (days: number) => request<AdminOverview>(`/api/admin/overview?days=${days}`);
export const adminUsage = (days: number) => request<AdminUsage>(`/api/admin/usage?days=${days}`);
export const adminTraffic = (days: number) => request<AdminTraffic>(`/api/admin/traffic?days=${days}`);

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

// ---- Mục 1: Nhập dữ liệu ----

/** Tải file lên: lỗi cổng ở đây thường do mạng chậm khiến proxy cắt request, không phải máy chủ khởi động lại. */
async function upload<T>(path: string, form: FormData): Promise<T> {
  try {
    return await request<T>(path, { method: "POST", body: form });
  } catch (e) {
    if (e instanceof ApiError && (e.status === 502 || e.status === 504 || e.status === 0)) {
      throw new ApiError("Tải file lên không thành công (mạng chậm hoặc bị ngắt giữa chừng). Hãy thử lại khi sóng ổn định hơn, "
        + "hoặc dùng mục Dán text.", e.status);
    }
    throw e;
  }
}

export async function extractCvFile(file: File): Promise<ExtractionResult> {
  const form = new FormData();
  form.append("file", await shrinkImage(file));
  return upload("/api/extract/cv/file", form);
}

export const extractCvText = (text: string) => request<ExtractionResult>("/api/extract/cv/text", json({ text }));
export const extractJdText = (text: string) => request<ExtractionResult>("/api/extract/jd/text", json({ text }));
export const extractJdUrl = (url: string) => request<ExtractionResult>("/api/extract/jd/url", json({ url }));

// ---- Mục 2+: Phân tích, chat ----

export const analyze = (cvText: string, jdText: string) =>
  request<AnalysisResult>("/api/analyze", json({ cv_text: cvText, jd_text: jdText }));

// ---- Mục 3: Gợi ý chỉnh sửa ----

export const suggestEdits = (cvText: string, analysis: AnalysisResult) =>
  request<{ suggestions: Suggestion[] }>("/api/suggest", json({ cv_text: cvText, analysis }));

// ---- Mục 5: Công cụ bổ trợ ----

export const writeCoverLetter = (body: {
  cv_text: string; jd_text: string; language: Language; tone: Tone; company_name?: string | null;
}) => request<CoverLetter>("/api/career/cover-letter", json(body));

export const generateInterviewQuestions = (body: { jd_text: string; cv_text?: string | null; count: number }) =>
  request<{ questions: InterviewQuestion[] }>("/api/career/interview-questions", json(body));

export const gradeInterviewAnswer = (body: {
  question: string; answer: string; category?: QuestionCategory | null; jd_text?: string | null; cv_text?: string | null;
}) => request<InterviewAnswerFeedback>("/api/career/interview-feedback", json(body));

export const compareJobs = (cvText: string, jdTexts: string[]) =>
  request<{ jobs: JobComparison[] }>("/api/career/compare-jobs", json({ cv_text: cvText, jd_texts: jdTexts }));

export const translateCv = (cvText: string, targetLanguage: Language) =>
  request<TranslatedCV>("/api/career/translate-cv", json({ cv_text: cvText, target_language: targetLanguage }));

// ---- Mục 3: Xuất CV đã sửa ----

/** Tạo file Word (.docx) từ các khối của CV đã sửa. Máy chủ chỉ dựng file trong bộ nhớ, không lưu lại. */
export async function exportCvDocx(blocks: CvBlock[], title: string): Promise<Blob> {
  const res = await send("/api/export/cv-docx", json({ blocks, title }));
  return res.blob();
}

// ---- Phỏng vấn thử bằng giọng nói ----

export const getInterviewQuota = () => request<InterviewQuota>("/api/interview/quota");
/** Chấm cả phiên trong một lần gọi AI (tiết kiệm hạn mức miễn phí). */
export const gradeInterviewSession = (body: { answers: SessionAnswerIn[]; jd_text: string | null; cv_text: string | null }) =>
  request<SessionGradeResponse>("/api/interview/grade", json(body));
/** Dự phòng khi trình duyệt không tự nhận giọng nói: gửi đoạn ghi âm lên máy chủ (không lưu lại). */
export async function transcribeAudio(audio: Blob, language: "vi" | "en"): Promise<{ text: string; duration_s: number | null }> {
  const form = new FormData();
  const ext = audio.type.includes("mp4") ? "m4a" : audio.type.includes("ogg") ? "ogg" : "webm";
  form.append("file", audio, `answer.${ext}`);
  form.append("language", language);
  return upload("/api/interview/transcribe", form);
}

/** Giọng đọc câu hỏi do máy chủ tạo (edge-tts, dự phòng Gemini TTS) — khi trình duyệt không có giọng đúng ngôn ngữ. */
export async function synthesizeSpeech(text: string, language: "vi" | "en", signal?: AbortSignal): Promise<Blob> {
  const res = await send("/api/interview/tts", { ...json({ text, language }), signal });
  return res.blob();
}

// ---- Mục 7: Nhà tuyển dụng ----

export async function rankFiles(jdText: string, files: File[]): Promise<RankingReport> {
  const form = new FormData();
  form.append("jd_text", jdText);
  for (const f of files) form.append("files", await shrinkImage(f));
  return upload("/api/rank/files", form);
}

export const rankingMarkdown = (report: RankingReport) =>
  request<{ markdown: string }>("/api/rank/report", json(report));

// Mục 4 — chatbot dùng streaming: xem src/lib/chat.ts
