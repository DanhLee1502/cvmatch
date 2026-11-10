import { HeartHandshake, TriangleAlert } from "lucide-react";

import { LEVEL_LABEL, type AnalysisResult } from "@/types/analysis";
import { BreakdownList } from "./BreakdownList";
import { ApplyAdvice, JdRedFlags, KeywordDetails } from "./Insights";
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
    <section className={`rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 p-5 sm:p-7 ${className}`}>
      <h2 className="mb-4 flex items-center gap-2.5 text-lg font-bold text-slate-900">
        <span className="bg-cta h-5 w-1.5 rounded-full" aria-hidden />{title}
      </h2>
      {children}
    </section>
  );
}

const fmtYears = (y: number | null) => (y === null ? "—" : `${y.toLocaleString("vi-VN")} năm`);

export function ResultView({ result }: { result: AnalysisResult }) {
  const fit = result.experience_fit;
  const { found, missing } = result.keywords;
  const softSkills = result.soft_skills ?? [];
  const metCount = result.requirements.filter((r) => r.status === "met").length;
  const missingCount = result.requirements.filter((r) => r.status === "missing").length;

  return (
    <div className="space-y-6 [&>*]:animate-fade-up [&>*:nth-child(2)]:[animation-delay:90ms] [&>*:nth-child(3)]:[animation-delay:180ms] [&>*:nth-child(4)]:[animation-delay:270ms]">
      {/* 2.1 — Điểm tổng */}
      <section className="relative overflow-hidden rounded-3xl border border-brand-100 bg-white shadow-xl shadow-brand-900/10">
        <span className="bg-cta absolute inset-x-0 top-0 h-1.5" aria-hidden />
        <div className="pointer-events-none absolute -right-20 -top-20 h-56 w-56 rounded-full bg-brand-100 blur-3xl" aria-hidden />
        <div className="relative flex flex-col items-center gap-6 p-6 sm:flex-row sm:items-start sm:p-8">
          <span className="rounded-full bg-brand-50 p-2 ring-8 ring-brand-50/60">
            <ScoreRing score={result.overall_score} />
          </span>
          <div className="min-w-0 text-center sm:text-left">
            <p className="text-sm font-semibold uppercase tracking-wide text-brand-700">Đánh giá chung</p>
            <p className={`mt-1 text-2xl font-extrabold sm:text-3xl ${scoreTone(result.overall_score).text}`}>{result.verdict}</p>
            <p className="mt-3 leading-relaxed text-slate-700">{result.summary}</p>
          </div>
        </div>
        <dl className="relative grid grid-cols-3 divide-x divide-brand-100 border-t border-brand-100 bg-brand-50/50 text-center">
          {[
            { label: "Yêu cầu đáp ứng", value: `${metCount}/${result.requirements.length}`, cls: "text-success-700" },
            { label: "Còn thiếu", value: String(missingCount), cls: missingCount ? "text-danger-700" : "text-slate-900" },
            { label: "Từ khoá ATS", value: `${found.length}/${found.length + missing.length}`, cls: "text-brand-700" },
          ].map((s) => (
            <div key={s.label} className="flex flex-col-reverse px-2 py-4 sm:py-5">
              <dt className="mt-0.5 text-xs font-medium text-slate-600 sm:text-sm">{s.label}</dt>
              <dd className={`text-xl font-extrabold sm:text-2xl ${s.cls}`}>{s.value}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* 2.7 — Cảnh báo theo nội dung CV (thiếu liên hệ, thiếu mục chuẩn, câu chèn lệnh…) */}
      {result.ats_warnings.length > 0 && (
        <section role="alert" aria-labelledby="ats-warn-title" className="rounded-2xl border border-warning-200 bg-warning-50 p-4 text-sm text-warning-900 sm:p-6">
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

      <ApplyAdvice result={result} />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Điểm theo tiêu chí" className="lg:col-span-2 lg:self-start">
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

      <KeywordDetails result={result} />
      <JdRedFlags result={result} />
    </div>
  );
}
