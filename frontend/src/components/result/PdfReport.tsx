"use client";

import { FileDown } from "lucide-react";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

import { Button } from "@/components/ui";
import { fmtDate } from "@/types/account";
import {
  BREAKDOWN_LABEL, CATEGORY_LABEL, LEVEL_LABEL, type AnalysisResult, type ScoreBreakdown, type Status,
} from "@/types/analysis";

const STATUS: Record<Status, { label: string; cls: string }> = {
  met: { label: "Đáp ứng", cls: "text-success-700" },
  partial: { label: "Một phần", cls: "text-warning-800" },
  missing: { label: "Còn thiếu", cls: "text-danger-700" },
};
const FIT_LABEL = { under: "Thấp hơn yêu cầu", match: "Phù hợp", over: "Cao hơn yêu cầu", unknown: "Chưa xác định" };
const STATUS_ORDER: Status[] = ["missing", "partial", "met"];
const GAP_LABEL = { critical: "Nghiêm trọng", major: "Đáng kể", minor: "Nhỏ" };

/** Tên file gợi ý khi lưu PDF (trình duyệt lấy theo tiêu đề trang). */
function fileTitle(result: AnalysisResult) {
  const job = result.job_title.replace(/[\\/:*?"<>|]+/g, " ").trim();
  return `CVMatch - ${job || "Ket qua phan tich"} - ${Math.round(result.overall_score)} diem`;
}

/** Nút "Tải PDF": dựng bản báo cáo gọn cho khổ A4 rồi mở hộp thoại in của trình duyệt (chọn "Lưu dưới dạng PDF").
 *  Dùng bản in của trình duyệt nên chữ tiếng Việt hiển thị đúng font, không cần thư viện tạo PDF. */
export function DownloadPdfButton({ result, createdAt, className = "" }: {
  result: AnalysisResult; createdAt?: number; className?: string;
}) {
  // Thời điểm bấm "Tải PDF" (giây) — dùng làm ngày báo cáo khi kết quả chưa lưu vào lịch sử; null = không in
  const [printedAt, setPrintedAt] = useState<number | null>(null);
  const printing = printedAt !== null;

  useEffect(() => {
    if (!printing) return;
    const html = document.documentElement;
    const oldTitle = document.title;
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      html.classList.remove("printing-report");
      document.title = oldTitle;
      setPrintedAt(null);
    };
    html.classList.add("printing-report");
    document.title = fileTitle(result);
    window.addEventListener("afterprint", finish, { once: true });
    // Đợi bản báo cáo được vẽ xong rồi mới mở hộp thoại in
    const raf = requestAnimationFrame(() => requestAnimationFrame(() => window.print()));
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("afterprint", finish);
      finish();
    };
  }, [printing, result]);

  return (
    <>
      <Button variant="secondary" icon={FileDown} disabled={printing} onClick={() => setPrintedAt(Date.now() / 1000)} className={className}>
        Tải PDF
      </Button>
      {printedAt !== null && createPortal(<PdfReport result={result} createdAt={createdAt ?? printedAt} />, document.body)}
    </>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mt-6">
      <h2 className="mb-2 border-b border-slate-300 pb-1 text-base font-bold text-brand-900">{title}</h2>
      {children}
    </section>
  );
}

/** Bản báo cáo chỉ hiện khi in (CSS #print-report trong globals.css). */
function PdfReport({ result, createdAt }: { result: AnalysisResult; createdAt: number }) {
  const keys = Object.keys(BREAKDOWN_LABEL) as (keyof ScoreBreakdown)[];
  const reqs = [...result.requirements].sort((a, b) => STATUS_ORDER.indexOf(a.status) - STATUS_ORDER.indexOf(b.status));
  const count = (s: Status) => result.requirements.filter((r) => r.status === s).length;
  const fit = result.experience_fit;
  const { found, missing } = result.keywords;

  return (
    <div id="print-report" className="bg-white font-sans text-[12px] leading-relaxed text-slate-900">
      <header className="flex items-end justify-between gap-4 border-b-2 border-brand-700 pb-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-brand-700">CVMatch · Báo cáo độ phù hợp CV</p>
          <h1 className="mt-1 text-xl font-extrabold text-brand-950">{result.job_title || "Kết quả phân tích"}</h1>
        </div>
        <p className="shrink-0 text-right text-[11px] text-slate-600">Phân tích lúc<br />{fmtDate(createdAt)}</p>
      </header>

      <section className="avoid-break mt-4 flex items-center gap-5 rounded-xl border border-brand-200 bg-brand-50 p-4">
        <div className="shrink-0 text-center">
          <p className="text-4xl font-extrabold leading-none text-brand-800">{Math.round(result.overall_score)}</p>
          <p className="mt-1 text-[11px] text-slate-600">/ 100 điểm</p>
        </div>
        <div className="min-w-0">
          <p className="text-base font-bold">{result.verdict}</p>
          <p className="mt-1 text-slate-700">{result.summary}</p>
          <p className="mt-2 text-[11px] text-slate-600">
            Đáp ứng {count("met")}/{result.requirements.length} yêu cầu · Một phần {count("partial")} · Còn thiếu {count("missing")}
            {" "}· Từ khoá ATS {found.length}/{found.length + missing.length}
          </p>
        </div>
      </section>

      {result.ats_warnings.length > 0 && (
        <Section title="Cần lưu ý">
          <ul className="list-disc space-y-0.5 pl-5">{result.ats_warnings.map((w) => <li key={w}>{w}</li>)}</ul>
        </Section>
      )}

      {(result.recommendation || (result.strengths ?? []).length > 0 || (result.gaps ?? []).length > 0) && (
        <Section title="Có nên nộp hồ sơ? (gợi ý, không tính điểm)">
          {result.recommendation && (
            <p><b>{result.recommendation.title}.</b> {result.recommendation.message}</p>
          )}
          {(result.strengths ?? []).length > 0 && (
            <>
              <p className="mt-2 font-semibold text-success-700">Điểm mạnh nên làm nổi bật</p>
              <ul className="list-disc pl-5">{result.strengths!.map((s) => <li key={s}>{s}</li>)}</ul>
            </>
          )}
          {(result.gaps ?? []).length > 0 && (
            <>
              <p className="mt-2 font-semibold">Chỗ còn thiếu</p>
              <ul className="list-disc pl-5">
                {result.gaps!.map((g, i) => (
                  <li key={i} className="avoid-break">
                    <b>{GAP_LABEL[g.severity]}</b> — {g.requirement}: {g.reason}
                  </li>
                ))}
              </ul>
            </>
          )}
        </Section>
      )}

      <Section title="Điểm theo tiêu chí">
        <table className="w-full border-collapse">
          <thead>
            <tr className="text-left text-[11px] uppercase tracking-wide text-slate-500">
              <th className="py-1 pr-2 font-semibold">Tiêu chí</th>
              <th className="w-20 py-1 pr-2 text-right font-semibold">Trọng số</th>
              <th className="w-16 py-1 text-right font-semibold">Điểm</th>
            </tr>
          </thead>
          <tbody>
            {keys.map((k) => {
              const it = result.breakdown[k];
              return (
                <tr key={k} className="avoid-break border-t border-slate-200 align-top">
                  <td className="py-1.5 pr-2">
                    <span className="font-medium">{BREAKDOWN_LABEL[k]}</span>
                    {it.details.length > 0 && <span className="block text-[11px] text-slate-600">{it.details.join(" · ")}</span>}
                  </td>
                  <td className="py-1.5 pr-2 text-right text-slate-600">{it.score === null ? "—" : `${Math.round(it.weight * 100)}%`}</td>
                  <td className="py-1.5 text-right font-bold">{it.score === null ? "Không áp dụng" : Math.round(it.score)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </Section>

      <Section title="Kinh nghiệm & cấp bậc">
        <p>
          JD yêu cầu: <b>{fit.required_years !== null ? `${fit.required_years.toLocaleString("vi-VN")}+ năm` : "không nêu"}</b>
          {" "}· Kinh nghiệm liên quan: <b>{fit.relevant_years === null ? "—" : `${fit.relevant_years.toLocaleString("vi-VN")} năm`}</b>
          {" "}· Cấp bậc JD: <b>{LEVEL_LABEL[fit.jd_level]}</b> · Cấp bậc của bạn: <b>{LEVEL_LABEL[fit.cv_level]}</b>
          {" "}· Đánh giá: <b>{FIT_LABEL[fit.level_fit]}</b>
        </p>
      </Section>

      <Section title="Từ khoá ATS">
        {missing.length > 0 && <p><b className="text-danger-700">Chưa có trong CV:</b> {missing.join(", ")}</p>}
        {found.length > 0 && <p className="mt-1"><b className="text-success-700">Đã có:</b> {found.join(", ")}</p>}
        {found.length + missing.length === 0 && <p className="text-slate-600">Không có dữ liệu từ khoá.</p>}
        {(result.soft_skills ?? []).length > 0 && (
          <p className="mt-1"><b>Kỹ năng mềm JD đề cao (không tính điểm):</b> {result.soft_skills!.join(", ")}</p>
        )}
      </Section>

      <Section title="Đối chiếu từng yêu cầu của JD">
        <table className="w-full border-collapse">
          <thead>
            <tr className="text-left text-[11px] uppercase tracking-wide text-slate-500">
              <th className="py-1 pr-2 font-semibold">Yêu cầu</th>
              <th className="w-20 py-1 font-semibold">Kết quả</th>
            </tr>
          </thead>
          <tbody>
            {reqs.map((r, i) => (
              <tr key={i} className="avoid-break border-t border-slate-200 align-top">
                <td className="py-1.5 pr-2">
                  <span className="font-medium">{r.requirement}</span>
                  <span className="ml-1 text-[11px] text-slate-500">({CATEGORY_LABEL[r.category]})</span>
                  {r.evidence.length > 0 && (
                    <span className="block text-[11px] italic text-slate-600">CV: {r.evidence.map((e) => `“${e}”`).join(" · ")}</span>
                  )}
                  {r.note && <span className="block text-[11px] text-slate-700">{r.note}</span>}
                </td>
                <td className={`py-1.5 font-semibold ${STATUS[r.status].cls}`}>{STATUS[r.status].label}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Section>

      {(result.jd_red_flags ?? []).length > 0 && (
        <Section title="Dấu hiệu cần cân nhắc trong JD (không tính điểm)">
          <ul className="list-disc space-y-0.5 pl-5">
            {result.jd_red_flags!.map((f, i) => (
              <li key={i} className="avoid-break">{f.phrase && <>“{f.phrase}”: </>}{f.note}</li>
            ))}
          </ul>
        </Section>
      )}

      {result.suggestions.length > 0 && (
        <Section title="Gợi ý chỉnh sửa CV">
          <ul className="space-y-1.5">
            {result.suggestions.map((s, i) => (
              <li key={i} className="avoid-break">
                <b>{s.section}:</b> {s.issue}
                {s.after && <span className="block text-[11px] text-slate-700">Gợi ý: {s.after}</span>}
              </li>
            ))}
          </ul>
        </Section>
      )}

      <footer className="mt-8 border-t border-slate-300 pt-2 text-[10px] text-slate-500">
        Tạo bởi CVMatch (cvmatchvn.vercel.app). Kết quả do AI hỗ trợ đánh giá, chỉ mang tính tham khảo — hãy tự kiểm tra lại trước khi sửa CV.
      </footer>
    </div>
  );
}
