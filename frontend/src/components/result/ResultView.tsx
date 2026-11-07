import { HeartHandshake, TriangleAlert } from "lucide-react";

import { LEVEL_LABEL, type AnalysisResult } from "@/types/analysis";
import { BreakdownList } from "./BreakdownList";
import { RequirementList } from "./RequirementList";
import { ScoreRing } from "./ScoreRing";
import { scoreTone } from "./scoreColor";

const FIT_TEXT = {
  under: { label: "Thấp hơn yêu cầu", cls: "text-warning-700" },
  match: { label: "Phù hợp", cls: "text-success-700" },
  over: { label: "Cao hơn yêu cầu", cls: "text-brand-700" },
  unknown: { label: "Chưa xác định", cls: "text-slate-500" },
};

function Card({ title, children, className = "" }: { title: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={`rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 ${className}`}>
      <h2 className="mb-4 text-lg font-semibold text-slate-900">{title}</h2>
      {children}
    </section>
  );
}

const fmtYears = (y: number | null) => (y === null ? "—" : `${y.toLocaleString("vi-VN")} năm`);

export function ResultView({ result }: { result: AnalysisResult }) {
  const fit = result.experience_fit;
  const { found, missing } = result.keywords;
  const softSkills = result.soft_skills ?? [];

  return (
    <div className="space-y-6">
      {/* 2.1 — Điểm tổng */}
      <section className="relative overflow-hidden rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="pointer-events-none absolute -right-16 -top-16 h-48 w-48 rounded-full bg-gradient-to-br from-brand-100 to-accent-500/10 blur-2xl" aria-hidden />
        <div className="relative flex flex-col items-center gap-6 sm:flex-row sm:items-start">
          <ScoreRing score={result.overall_score} />
          <div className="text-center sm:text-left">
            {result.job_title && <p className="text-sm font-medium text-slate-500">{result.job_title}</p>}
            <p className={`mt-1 text-2xl font-bold ${scoreTone(result.overall_score).text}`}>{result.verdict}</p>
            <p className="mt-3 leading-relaxed text-slate-700">{result.summary}</p>
          </div>
        </div>
      </section>

      {/* 2.7 — Cảnh báo theo nội dung CV (thiếu liên hệ, thiếu mục chuẩn, câu chèn lệnh…) */}
      {result.ats_warnings.length > 0 && (
        <section role="alert" aria-labelledby="ats-warn-title" className="rounded-2xl border border-warning-200 bg-warning-50 p-4 text-sm text-warning-900 sm:p-5">
          <h2 id="ats-warn-title" className="mb-2 flex items-center gap-2 font-semibold">
            <TriangleAlert className="h-4 w-4 text-warning-700" aria-hidden />
            Cần lưu ý ({result.ats_warnings.length})
          </h2>
          <ul className="list-disc space-y-1 pl-6 leading-relaxed">
            {result.ats_warnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </section>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Điểm theo tiêu chí" className="lg:col-span-2">
          <BreakdownList breakdown={result.breakdown} />
        </Card>

        <div className="space-y-6">
          {/* 2.6 — Kinh nghiệm & cấp bậc */}
          <Card title="Kinh nghiệm & cấp bậc">
            <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
              <dt className="text-slate-500">JD yêu cầu</dt>
              <dd className="text-right font-medium text-slate-900">
                {fit.required_years !== null ? `${fit.required_years.toLocaleString("vi-VN")}+ năm` : "Không nêu"}
              </dd>
              <dt className="text-slate-500">Bạn có (liên quan)</dt>
              <dd className="text-right font-medium text-slate-900">{fmtYears(fit.relevant_years)}</dd>
              <dt className="text-slate-500">Cấp bậc JD</dt>
              <dd className="text-right font-medium text-slate-900">{LEVEL_LABEL[fit.jd_level]}</dd>
              <dt className="text-slate-500">Cấp bậc của bạn</dt>
              <dd className="text-right font-medium text-slate-900">{LEVEL_LABEL[fit.cv_level]}</dd>
              <dt className="text-slate-500">Đánh giá</dt>
              <dd className={`text-right font-semibold ${FIT_TEXT[fit.level_fit].cls}`}>{FIT_TEXT[fit.level_fit].label}</dd>
            </dl>
          </Card>

          <Card title="Từ khoá ATS">
            {found.length + missing.length === 0 ? (
              <p className="text-sm text-slate-500">Không có dữ liệu từ khoá.</p>
            ) : (
              <>
                <p className="mb-3 text-sm text-slate-600">
                  CV có <b className="text-slate-900">{found.length}</b>/{found.length + missing.length} từ khoá quan trọng của JD.
                </p>
                {missing.length > 0 && (
                  <>
                    <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">Chưa có trong CV</p>
                    <div className="mb-3 flex flex-wrap gap-1.5">
                      {missing.map((k) => (
                        <span key={k} className="rounded-full bg-danger-50 px-2.5 py-0.5 text-sm text-danger-700 ring-1 ring-danger-200">{k}</span>
                      ))}
                    </div>
                  </>
                )}
                {found.length > 0 && (
                  <>
                    <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">Đã có</p>
                    <div className="flex flex-wrap gap-1.5">
                      {found.map((k) => (
                        <span key={k} className="rounded-full bg-success-50 px-2.5 py-0.5 text-sm text-success-700 ring-1 ring-success-200">{k}</span>
                      ))}
                    </div>
                  </>
                )}
              </>
            )}
          </Card>

          {softSkills.length > 0 && (
            <Card title="Kỹ năng mềm JD đề cao">
              <div className="mb-3 flex flex-wrap gap-1.5">
                {softSkills.map((k) => (
                  <span key={k} className="inline-flex items-center gap-1 rounded-full bg-brand-50 px-2.5 py-0.5 text-sm text-brand-700 ring-1 ring-brand-200">
                    <HeartHandshake className="h-3.5 w-3.5" aria-hidden />
                    {k}
                  </span>
                ))}
              </div>
              <p className="text-sm leading-relaxed text-slate-600">
                Không tính vào điểm. Thay vì ghi tính từ (&quot;cẩn thận&quot;), hãy thể hiện qua ví dụ cụ thể trong
                kinh nghiệm hoặc chuẩn bị kể trong buổi phỏng vấn.
              </p>
            </Card>
          )}
        </div>
      </div>

      <Card title="Đối chiếu từng yêu cầu của JD">
        <RequirementList requirements={result.requirements} />
      </Card>
    </div>
  );
}
