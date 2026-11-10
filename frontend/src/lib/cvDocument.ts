/** Bản CV dạng chữ → các khối có cấu trúc (để xem trước, in PDF, xuất Word), và áp dụng gợi ý sửa vào chữ CV.
 *  Quy ước gõ trong ô soạn thảo: dòng đầu là họ tên; dòng VIẾT HOA, tên mục quen thuộc (Kinh nghiệm, Skills…) hoặc
 *  bắt đầu bằng "#" là tiêu đề mục; dòng bắt đầu bằng "-", "•", "*" là gạch đầu dòng. */

export type CvBlockType = "name" | "contact" | "heading" | "item" | "bullet" | "text" | "gap";
export interface CvBlock { type: CvBlockType; text: string }

// Khớp với _PLACEHOLDER trong backend/app/services/suggestion/suggester.py
export const PLACEHOLDER = /\[[^[\]]+\]/g;

const BULLET = /^\s*[-+*•●▪◦‣–·■➢]\s+(.*)$/;
const EXPLICIT_HEADING = /^\s*#{1,3}\s*(.+?)\s*$/;

/** Bỏ dấu tiếng Việt, chữ thường, bỏ dấu câu ở hai đầu — để so tên mục. */
export function foldText(s: string): string {
  return s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[đĐ]/g, "d")
    .toLowerCase().replace(/^[\s#*:•-]+|[\s:.*]+$/g, "").replace(/\s+/g, " ");
}

// Nhóm tên mục thường gặp (Việt + Anh) — dùng để nhận tiêu đề và đặt gợi ý "thêm mới" vào đúng mục
const SECTION_GROUPS: Record<string, string[]> = {
  summary: ["tom tat", "gioi thieu", "muc tieu", "dinh huong", "summary", "objective", "profile", "about me", "career objective", "professional summary"],
  experience: ["kinh nghiem", "qua trinh lam viec", "experience", "work experience", "employment", "work history", "professional experience"],
  projects: ["du an", "projects", "project"],
  education: ["hoc van", "trinh do hoc van", "dao tao", "education", "academic"],
  skills: ["ky nang", "skills", "technical skills", "core competencies", "cong nghe", "tech stack"],
  certifications: ["chung chi", "bang cap", "certifications", "certificates", "licenses"],
  awards: ["giai thuong", "thanh tich", "danh hieu", "awards", "achievements", "honors"],
  activities: ["hoat dong", "tinh nguyen", "activities", "volunteer", "extracurricular"],
  languages: ["ngoai ngu", "ngon ngu", "languages"],
  interests: ["so thich", "interests", "hobbies"],
  references: ["nguoi tham chieu", "tham chieu", "references"],
  contact: ["thong tin lien he", "thong tin ca nhan", "lien he", "contact", "personal information", "personal details"],
};

function sectionGroup(name: string): string | null {
  const f = foldText(name);
  for (const [group, aliases] of Object.entries(SECTION_GROUPS)) {
    if (aliases.some((a) => f === a || f.startsWith(`${a} `) || f.startsWith(`${a}/`) || f.startsWith(`${a} &`))) return group;
  }
  return null;
}

/** Dòng này có phải tiêu đề mục không (không tính dòng họ tên). */
export function isHeadingLine(line: string): boolean {
  const t = line.trim();
  if (!t || BULLET.test(t)) return false;
  if (EXPLICIT_HEADING.test(t)) return true;
  if (t.length > 45 || /\d/.test(t) || /[.!?;,]$/.test(t)) return false;
  const words = t.split(/\s+/).length;
  if (sectionGroup(t) && words <= 6) return true;
  const letters = t.replace(/[^\p{L}]/gu, "");
  return letters.length >= 4 && words <= 6 && t === t.toLocaleUpperCase("vi") && t !== t.toLocaleLowerCase("vi");
}

const headingText = (line: string) => (EXPLICIT_HEADING.exec(line.trim())?.[1] ?? line.trim()).replace(/:$/, "");

export function parseCv(text: string): CvBlock[] {
  const lines = text.replace(/\r\n?/g, "\n").split("\n").map((l) => l.trimEnd());
  const blocks: CvBlock[] = [];
  let seenName = false;
  let seenHeading = false;
  const nextNonBlank = (i: number) => {
    for (let j = i + 1; j < lines.length; j++) if (lines[j].trim()) return lines[j];
    return null;
  };

  lines.forEach((raw, i) => {
    const line = raw.trim();
    if (!line) {
      const prev = blocks.at(-1);
      if (prev && prev.type !== "gap" && prev.type !== "heading") blocks.push({ type: "gap", text: "" });
      return;
    }
    const bullet = BULLET.exec(line);
    if (!seenName && !seenHeading) {
      seenName = true;
      if (!bullet && !EXPLICIT_HEADING.test(line) && line.length <= 80) {
        blocks.push({ type: "name", text: line });
        return;
      }
    }
    const next = nextNonBlank(i);
    // Dòng VIẾT HOA không phải tên mục quen thuộc mà ngay sau là gạch đầu dòng → tên công ty/dự án, không phải tiêu đề
    const capsItem = !EXPLICIT_HEADING.test(line) && !sectionGroup(line) && next !== null && BULLET.test(next);
    if (isHeadingLine(line) && !capsItem) {
      seenHeading = true;
      if (blocks.at(-1)?.type === "gap") blocks.pop(); // tiêu đề đã có khoảng cách riêng
      blocks.push({ type: "heading", text: headingText(line) });
    } else if (bullet) {
      blocks.push({ type: "bullet", text: bullet[1].trim() });
    } else if (!seenHeading && line.length <= 160) {
      blocks.push({ type: "contact", text: line });
    } else {
      blocks.push({ type: next && BULLET.test(next) ? "item" : "text", text: line });
    }
  });
  while (blocks.at(-1)?.type === "gap") blocks.pop();
  return blocks;
}

/** Họ tên (dòng đầu) — dùng đặt tên file. */
export function cvName(text: string): string {
  return parseCv(text).find((b) => b.type === "name")?.text.split(/\s+[—–|-]\s+/)[0].trim() ?? "";
}

/** Tên file an toàn cho mọi hệ điều hành (giữ dấu tiếng Việt). */
export function safeFileName(...parts: (string | null | undefined)[]): string {
  return parts.map((p) => (p ?? "").replace(/[\\/:*?"<>|\n\r]+/g, " ").replace(/\s+/g, " ").trim())
    .filter(Boolean).join(" - ").slice(0, 120) || "CV";
}

// ---------- Áp dụng gợi ý ----------

/** Tìm đoạn `needle` trong `text`: khớp chính xác, nếu không thì bỏ qua khác biệt hoa/thường và khoảng trắng. */
export function findSpan(text: string, needle: string): [number, number] | null {
  const n = needle.trim();
  if (!n) return null;
  const exact = text.indexOf(n);
  if (exact >= 0) return [exact, exact + n.length];

  // Chuẩn hoá từng ký tự, giữ vị trí gốc để cắt đúng chỗ trong text
  const norm: string[] = [];
  const pos: number[] = [];
  let prevSpace = true;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (/\s/.test(ch)) {
      if (!prevSpace) { norm.push(" "); pos.push(i); }
      prevSpace = true;
    } else {
      norm.push(ch.normalize("NFC").toLowerCase());
      pos.push(i);
      prevSpace = false;
    }
  }
  const hay = norm.join("");
  const target = n.normalize("NFC").toLowerCase().replace(/\s+/g, " ");
  const at = hay.indexOf(target);
  if (at < 0) return null;
  // Mỗi phần tử của norm là đúng một ký tự (toLowerCase của chữ tiếng Việt không đổi độ dài)
  if (hay.length !== norm.length) return null;
  return [pos[at], pos[at + target.length - 1] + 1];
}

export type ApplyResult =
  | { ok: true; text: string; mode: "replaced" | "inserted" | "appended" }
  | { ok: false; reason: "not_found" | "empty" };

const stripBullet = (s: string) => s.replace(/^\s*[-+*•●▪◦‣–·]\s+/, "").trim();

/** Đưa câu gợi ý vào CV: thay câu gốc (`before`) nếu có; gợi ý thêm mới thì chèn cuối mục tương ứng. */
export function applySuggestion(text: string, s: { section: string; before?: string | null }, after: string): ApplyResult {
  const content = after.trim();
  if (!content) return { ok: false, reason: "empty" };

  if (s.before) {
    const span = findSpan(text, s.before);
    if (!span) return { ok: false, reason: "not_found" };
    const original = text.slice(span[0], span[1]);
    const marker = /^\s*[-+*•●▪◦‣–·]\s+/.exec(original)?.[0] ?? "";
    return { ok: true, text: text.slice(0, span[0]) + marker + stripBullet(content) + text.slice(span[1]), mode: "replaced" };
  }

  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  const want = sectionGroup(s.section);
  const wantFold = foldText(s.section);
  const start = lines.findIndex((l, i) => {
    if (i === 0 || !isHeadingLine(l)) return false;
    const h = headingText(l);
    return (want !== null && sectionGroup(h) === want) || foldText(h) === wantFold;
  });

  if (start < 0) {
    const heading = s.section.trim().toLocaleUpperCase("vi") || "BỔ SUNG";
    const body = text.replace(/\s+$/, "");
    return { ok: true, text: `${body}\n\n${heading}\n- ${stripBullet(content)}\n`, mode: "appended" };
  }

  let end = start + 1;
  while (end < lines.length && !isHeadingLine(lines[end])) end++;
  let last = end - 1;
  while (last > start && !lines[last].trim()) last--;
  const sectionLines = lines.slice(start + 1, last + 1);
  const usesBullets = sectionLines.some((l) => BULLET.test(l));
  const newLine = usesBullets || sectionLines.length === 0 ? `- ${stripBullet(content)}` : stripBullet(content);
  lines.splice(last + 1, 0, newLine);
  return { ok: true, text: lines.join("\n"), mode: "inserted" };
}

/** Các chỗ trống [..] (do gợi ý mang vào) vẫn còn trong CV, kèm vị trí để nhảy tới. */
export function pendingPlaceholders(text: string, tokens: string[]): { token: string; index: number }[] {
  if (tokens.length === 0) return [];
  const wanted = new Set(tokens);
  const out: { token: string; index: number }[] = [];
  for (const m of text.matchAll(PLACEHOLDER)) if (wanted.has(m[0])) out.push({ token: m[0], index: m.index! });
  return out;
}
