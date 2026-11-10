import {
  BadgeCheck, CircleAlert, CircleCheckBig, Compass, Flag, Info, Lightbulb, OctagonAlert, Send, Sparkles, TriangleAlert,
  type LucideIcon,
} from "lucide-react";

import type {
  AnalysisResult, GapSeverity, KeywordDetail, KeywordImportance, RecommendationLevel, RedFlagCategory,
} from "@/types/analysis";

/* Phân tích bổ sung theo quy tắc (backend/app/services/matching/insights.py) — KHÔNG tính vào điểm.
   Kết quả cũ trong lịch sử không có các trường này → các khối dưới đây tự ẩn. */

const LEVEL: Record<RecommendationLevel, { icon: LucideIcon; box: string; title: string }> = {
  apply_now: { icon: Send, box: "border-success-200 bg-success-50", title: "text-success-800" },
  apply_with_letter: { icon: BadgeCheck, box: "border-brand-200 bg-brand-50", title: "text-brand-800" },
  overqualified: { icon: Compass, box: "border-brand-200 bg-brand-50", title: "text-brand-800" },
  stretch: { icon: TriangleAlert, box: "border-warning-200 bg-warning-50", title: "text-warning-900" },
  not_yet: { icon: OctagonAlert, box: "border-danger-200 bg-danger-50", title: "text-danger-700" },
};

const SEVERITY: Record<GapSeverity, { label: string; cls: string }> = {
  critical: { label: "Nghiêm trọng", cls: "bg-danger-50 text-danger-700 ring-danger-200" },
  major: { label: "Đáng kể", cls: "bg-warning-50 text-warning-800 ring-warning-200" },
  minor: { label: "Nhỏ", cls: "bg-slate-100 text-slate-700 ring-slate-200" },
};

const IMPORTANCE: Record<KeywordImportance, { label: string; cls: string }> = {
  critical: { label: "Quan trọng", cls: "bg-brand-700 text-white" },
  important: { label: "Nên có", cls: "bg-brand-100 text-brand-800" },
  normal: { label: "Thường", cls: "bg-slate-100 text-slate-600" },
};

const FLAG: Record<RedFlagCategory, { label: string; icon: LucideIcon; cls: string }> = {
  scam: { label: "Nguy cơ lừa đảo", icon: OctagonAlert, cls: "text-danger-700" },
  salary: { label: "Lương", icon: Info, cls: "text-warning-800" },
  workload: { label: "Khối lượng việc", icon: TriangleAlert, cls: "text-warning-800" },
  culture: { label: "Văn hoá", icon: Flag, cls: "text-warning-800" },
  vague: { label: "JD sơ sài", icon: CircleAlert, cls: "text-warning-800" },
};

function Section({ title, icon: Icon, children, note }: {
  title: string; icon: LucideIcon; children: React.ReactNode; note?: string;
}) {
  return (
    <section className="rounded-3xl border border-brand-100 bg-white p-5 shadow-lg shadow-brand-900/5 sm:p-7">
      <h2 className="flex items-center gap-2.5 text-lg font-bold text-slate-900">
        <Icon className="h-5 w-5 text-brand-700" aria-hidden />{title}
      </h2>
      {note && <p className="mt-1 text-sm text-slate-500">{note}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

/** Có nên nộp hồ sơ: lời khuyên + điểm mạnh nên làm nổi bật + chỗ thiếu theo mức độ. */
export function ApplyAdvice({ result }: { result: AnalysisResult }) {
  const rec = result.recommendation;
  const strengths = result.strengths ?? [];
  const gaps = result.gaps ?? [];
  if (!rec && strengths.length === 0 && gaps.length === 0) return null;
  const tone = rec ? LEVEL[rec.level] : null;

  return (
    <Section title="Có nên nộp hồ sơ?" icon={Compass} note="Gợi ý theo quy tắc, không tính vào điểm. Quyết định cuối cùng là của bạn.">
      <div className="space-y-5">
        {rec && tone && (
          <div className={`flex items-start gap-3 rounded-2xl border p-4 ${tone.box}`}>
            <tone.icon className={`mt-0.5 h-5 w-5 shrink-0 ${tone.title}`} aria-hidden />
            <div>
              <p className={`font-bold ${tone.title}`}>{rec.title}</p>
              <p className="mt-1 text-sm leading-relaxed text-slate-700">{rec.message}</p>
            </div>
          </div>
        )}

        <div className="grid gap-5 md:grid-cols-2">
          {strengths.length > 0 && (
            <div>
              <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-success-700">
                <Sparkles className="h-4 w-4" aria-hidden /> Điểm mạnh nên làm nổi bật
              </h3>
              <ul className="space-y-2 text-sm leading-relaxed text-slate-800">
                {strengths.map((s) => (
                  <li key={s} className="flex items-start gap-2">
                    <CircleCheckBig className="mt-0.5 h-4 w-4 shrink-0 text-success-600" aria-hidden />{s}
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-xs text-slate-500">Đưa các ý này lên phần tóm tắt CV, thư xin việc và câu trả lời phỏng vấn.</p>
            </div>
          )}
          {gaps.length > 0 && (
            <div className={strengths.length === 0 ? "md:col-span-2" : ""}>
              <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-600">
                <CircleAlert className="h-4 w-4" aria-hidden /> Chỗ còn thiếu theo mức độ
              </h3>
              <ul className="space-y-2.5 text-sm">
                {gaps.map((g, i) => (
                  <li key={`${g.requirement}-${i}`} className="leading-relaxed">
                    <span className={`mr-2 inline-block rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ${SEVERITY[g.severity].cls}`}>
                      {SEVERITY[g.severity].label}
                    </span>
                    <b className="text-slate-900">{g.requirement}</b>
                    <span className="block text-slate-600">{g.reason}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </Section>
  );
}

/** Dấu hiệu cần hỏi thêm / cân nhắc trong JD (lương, áp lực, văn hoá, thu tiền ứng viên, JD sơ sài). */
export function JdRedFlags({ result }: { result: AnalysisResult }) {
  const flags = result.jd_red_flags ?? [];
  if (flags.length === 0) return null;
  return (
    <Section title="Dấu hiệu cần cân nhắc trong JD" icon={Flag}
      note="Không tính vào điểm và không có nghĩa công ty xấu — đây là những điều nên hỏi rõ trước hoặc trong buổi phỏng vấn.">
      <ul className="space-y-3">
        {flags.map((f, i) => {
          const c = FLAG[f.category];
          return (
            <li key={`${f.category}-${i}`} className={`flex items-start gap-3 rounded-2xl p-3 text-sm ring-1 ${
              f.category === "scam" ? "bg-danger-50 ring-danger-200" : "bg-slate-50 ring-slate-200"
            }`}>
              <c.icon className={`mt-0.5 h-4 w-4 shrink-0 ${c.cls}`} aria-hidden />
              <span className="leading-relaxed text-slate-700">
                <b className={c.cls}>{c.label}</b>
                {f.phrase && <> · JD ghi <q className="font-medium text-slate-900">{f.phrase}</q></>}
                <span className="block">{f.note}</span>
              </span>
            </li>
          );
        })}
      </ul>
    </Section>
  );
}

function KeywordRow({ d }: { d: KeywordDetail }) {
  const found = d.cv_count > 0;
  return (
    <li className="grid gap-1 py-3 sm:grid-cols-[minmax(0,14rem)_1fr] sm:gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className={`font-semibold ${found ? "text-slate-900" : "text-danger-700"}`}>{d.keyword}</span>
        <span className={`rounded-full px-2 py-0.5 text-[0.6875rem] font-semibold ${IMPORTANCE[d.importance].cls}`}>
          {IMPORTANCE[d.importance].label}
        </span>
      </div>
      <div className="text-sm leading-relaxed text-slate-600">
        <span>JD nhắc {d.jd_count} lần · </span>
        {found ? (
          <span>CV có {d.cv_count} lần{d.sections.length > 0 && <> ở <b className="font-medium text-slate-800">{d.sections.join(", ")}</b></>}</span>
        ) : (
          <span className="font-medium text-danger-700">CV chưa có</span>
        )}
        {d.tip && (
          <span className="mt-0.5 flex items-start gap-1.5 text-slate-700">
            <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warning-700" aria-hidden />{d.tip}
          </span>
        )}
      </div>
    </li>
  );
}

/** Từ khoá ATS chi tiết: mức quan trọng, số lần nhắc trong JD/CV, nằm ở mục nào của CV, lời khuyên. */
export function KeywordDetails({ result }: { result: AnalysisResult }) {
  const details = result.keyword_details ?? [];
  if (details.length === 0) return null;
  const needWork = details.filter((d) => d.tip).length;
  return (
    <Section title="Từ khoá ATS chi tiết" icon={Sparkles}
      note={`“Quan trọng”: kỹ năng bắt buộc hoặc JD nhắc từ 3 lần. ${needWork ? `${needWork} từ khoá có gợi ý cải thiện.` : "Các từ khoá đã được thể hiện tốt."}`}>
      <ul className="divide-y divide-brand-100">
        {details.map((d) => <KeywordRow key={d.keyword} d={d} />)}
      </ul>
    </Section>
  );
}
