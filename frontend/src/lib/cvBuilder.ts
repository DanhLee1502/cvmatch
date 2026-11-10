/** "Tạo CV theo mẫu": dữ liệu form → chữ CV một cột theo đúng quy ước của lib/cvDocument.ts (dòng đầu họ tên, dòng
 *  liên hệ, tiêu đề mục VIẾT HOA, dòng vị trí ngay trên các gạch đầu dòng). Nhờ vậy dùng lại nguyên phần xem trước,
 *  in PDF, xuất Word/.txt và có thể đưa thẳng sang trang Phân tích. Không gọi AI, không gửi đi đâu. */

export type CvLang = "vi" | "en";

export interface CvEntry {
  title: string;     // Vị trí / Ngành học / Tên dự án
  org: string;       // Công ty / Trường / Vai trò, công nghệ
  period: string;    // 06/2025 – nay
  details: string;   // mỗi dòng một gạch đầu dòng
}

export interface CvData {
  lang: CvLang;
  name: string;
  headline: string;  // vị trí mong muốn
  email: string;
  phone: string;
  city: string;
  links: string;     // LinkedIn, GitHub, portfolio (mỗi dòng / dấu phẩy)
  summary: string;
  experience: CvEntry[];
  projects: CvEntry[];
  education: CvEntry[];
  skills: string;    // mỗi dòng: "Nhóm: kỹ năng, kỹ năng"
  certifications: string;
  activities: string;
  awards: string;
  languages: string;
}

export const SECTION_TITLE: Record<CvLang, Record<string, string>> = {
  vi: {
    summary: "MỤC TIÊU NGHỀ NGHIỆP", experience: "KINH NGHIỆM LÀM VIỆC", projects: "DỰ ÁN", education: "HỌC VẤN",
    skills: "KỸ NĂNG", certifications: "CHỨNG CHỈ", activities: "HOẠT ĐỘNG", awards: "GIẢI THƯỞNG", languages: "NGOẠI NGỮ",
  },
  en: {
    summary: "SUMMARY", experience: "WORK EXPERIENCE", projects: "PROJECTS", education: "EDUCATION",
    skills: "SKILLS", certifications: "CERTIFICATIONS", activities: "ACTIVITIES", awards: "AWARDS", languages: "LANGUAGES",
  },
};

export const emptyEntry = (): CvEntry => ({ title: "", org: "", period: "", details: "" });

export function emptyCv(lang: CvLang = "vi"): CvData {
  return {
    lang, name: "", headline: "", email: "", phone: "", city: "", links: "", summary: "",
    experience: [emptyEntry()], projects: [], education: [emptyEntry()],
    skills: "", certifications: "", activities: "", awards: "", languages: "",
  };
}

/** CV mẫu để người dùng xem cách viết (thay bằng thông tin thật của mình). */
export function sampleCv(): CvData {
  return {
    lang: "vi",
    name: "Nguyễn Minh Anh",
    headline: "Thực tập sinh Data Analyst",
    email: "minhanh.nguyen@email.com", phone: "0901 234 567", city: "Hà Nội",
    links: "linkedin.com/in/minhanh, github.com/minhanh",
    summary: "Sinh viên năm cuối ngành Hệ thống thông tin, thành thạo SQL và Python, có kinh nghiệm làm dashboard báo cáo. "
      + "Mong muốn thực tập Data Analyst để áp dụng phân tích dữ liệu vào bài toán kinh doanh thực tế.",
    experience: [{
      title: "Cộng tác viên phân tích dữ liệu", org: "Công ty TNHH ABC", period: "06/2025 – 09/2025",
      details: "Làm sạch và tổng hợp dữ liệu bán hàng [số] cửa hàng bằng Python (pandas)\n"
        + "Xây dựng dashboard Power BI theo dõi doanh thu theo tuần, giúp quản lý giảm [x] giờ làm báo cáo mỗi tuần",
    }],
    projects: [{
      title: "Phân tích hành vi khách hàng thương mại điện tử", org: "Python, SQL, Power BI", period: "03/2025",
      details: "Phân tích [số] đơn hàng để tìm nhóm khách mua lại nhiều nhất\nTrình bày kết quả cho giảng viên và nhóm 5 người",
    }],
    education: [{
      title: "Cử nhân Hệ thống thông tin", org: "Đại học Kinh tế Quốc dân", period: "2022 – 2026",
      details: "GPA: [điểm]/4.0",
    }],
    skills: "Phân tích dữ liệu: SQL, Python (pandas), Excel\nTrực quan hoá: Power BI, Tableau\nKỹ năng mềm: làm việc nhóm, thuyết trình",
    certifications: "Google Data Analytics Certificate (2025)",
    activities: "", awards: "", languages: "Tiếng Anh: IELTS [điểm]",
  };
}

const lines = (s: string) => s.split(/\r?\n/).map((l) => l.trim().replace(/^[-+*•]\s*/, "")).filter(Boolean);

function entryText(e: CvEntry): string[] {
  const head = [e.title.trim(), e.org.trim()].filter(Boolean).join(" — ");
  const period = e.period.trim();
  if (!head && !period && !e.details.trim()) return [];
  const out = [[head, period].filter(Boolean).join(" | ")];
  for (const d of lines(e.details)) out.push(`- ${d}`);
  return out;
}

/** Ghép thành chữ CV một cột (định dạng ATS đọc tốt: không bảng, không cột, tiêu đề mục rõ ràng). */
export function buildCvText(d: CvData): string {
  const t = SECTION_TITLE[d.lang];
  const out: string[] = [];
  out.push(d.name.trim() || (d.lang === "en" ? "YOUR NAME" : "HỌ VÀ TÊN"));
  if (d.headline.trim()) out.push(d.headline.trim());
  const contact = [d.email, d.phone, d.city, ...d.links.split(/[\n,]+/)].map((x) => x.trim()).filter(Boolean);
  if (contact.length) out.push(contact.join(" | "));

  const section = (key: string, body: string[]) => {
    if (body.length === 0) return;
    out.push("", t[key], ...body);
  };
  section("summary", d.summary.trim() ? [d.summary.trim().replace(/\s*\n\s*/g, " ")] : []);
  for (const [key, list] of [["experience", d.experience], ["projects", d.projects], ["education", d.education]] as const) {
    const body: string[] = [];
    for (const e of list) {
      const part = entryText(e);
      if (part.length) body.push(...(body.length ? [""] : []), ...part);
    }
    section(key, body);
  }
  section("skills", lines(d.skills).map((l) => `- ${l}`));
  section("certifications", lines(d.certifications).map((l) => `- ${l}`));
  section("activities", lines(d.activities).map((l) => `- ${l}`));
  section("awards", lines(d.awards).map((l) => `- ${l}`));
  section("languages", lines(d.languages).map((l) => `- ${l}`));
  return out.join("\n").trim() + "\n";
}

/** Gợi ý nhanh để CV dễ qua ATS và dễ đọc (kiểm tra bằng code, không gọi AI). */
export function builderTips(d: CvData): string[] {
  const tips: string[] = [];
  if (!d.name.trim()) tips.push("Điền họ tên ở dòng đầu.");
  if (!d.email.trim() || !/@/.test(d.email)) tips.push("Thêm email liên hệ — ATS và nhà tuyển dụng cần thông tin này.");
  if (!d.phone.trim()) tips.push("Thêm số điện thoại.");
  if (!d.summary.trim()) tips.push("Viết 2–3 câu mục tiêu: bạn là ai, giỏi gì, muốn làm vị trí nào.");
  const bullets = [...d.experience, ...d.projects].flatMap((e) => lines(e.details));
  if (bullets.length === 0) tips.push("Thêm ít nhất một kinh nghiệm hoặc dự án, mỗi ý một dòng bắt đầu bằng động từ (Xây dựng, Phân tích…).");
  else if (!bullets.some((b) => /\d|\[/.test(b))) tips.push("Thêm số liệu cụ thể (số người dùng, % tăng, thời gian tiết kiệm) — CV có số liệu thuyết phục hơn.");
  if (!d.skills.trim()) tips.push("Liệt kê kỹ năng, dùng đúng từ khoá như trong JD (vd: SQL, Power BI).");
  const pending = buildCvText(d).match(/\[[^[\]]+\]/g);
  if (pending) tips.push(`Còn ${pending.length} chỗ trong ngoặc vuông cần thay bằng số liệu thật.`);
  return tips;
}

// ---------- Lưu nháp trên máy + chuyển sang trang Phân tích ----------

const DRAFT_KEY = "cvmatch:cv-builder";
const ANALYZE_KEY = "cvmatch:analyze-cv";

export function loadDraft(): CvData | null {
  try {
    const raw = localStorage.getItem(DRAFT_KEY);
    return raw ? { ...emptyCv(), ...(JSON.parse(raw) as Partial<CvData>) } : null;
  } catch {
    return null;
  }
}

export function saveDraft(d: CvData) {
  try { localStorage.setItem(DRAFT_KEY, JSON.stringify(d)); } catch { /* trình duyệt chặn lưu trữ */ }
}

export function clearDraft() {
  try { localStorage.removeItem(DRAFT_KEY); } catch { /* bỏ qua */ }
}

/** Đưa CV vừa tạo sang /analyze (sessionStorage, chỉ trong tab này, đọc xong xoá). */
export function handoffToAnalyze(text: string) {
  try { sessionStorage.setItem(ANALYZE_KEY, text); } catch { /* bỏ qua */ }
}

export function takeAnalyzeCv(): string | null {
  try {
    const v = sessionStorage.getItem(ANALYZE_KEY);
    sessionStorage.removeItem(ANALYZE_KEY);
    return v;
  } catch {
    return null;
  }
}
