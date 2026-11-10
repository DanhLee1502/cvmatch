"use client";

import { Eraser, Lightbulb, Plus, ScanSearch, Trash2, WandSparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useId, useMemo, useState } from "react";

import { CvDocument } from "@/components/cv/CvDocument";
import { CvExportButtons } from "@/components/cv/CvExport";
import { Button, Segmented, cardSurface, focusRing } from "@/components/ui";
import { SaveCvButton } from "@/components/upload/SavedCvs";
import {
  builderTips, buildCvText, clearDraft, emptyCv, emptyEntry, handoffToAnalyze, loadDraft, sampleCv, saveDraft,
  type CvData, type CvEntry, type CvLang,
} from "@/lib/cvBuilder";
import { parseCv, safeFileName } from "@/lib/cvDocument";

const input = "min-h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-base text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-4 focus:ring-brand-100 sm:text-sm";
const area = `${input} py-2 leading-relaxed`;

type ListKey = "experience" | "projects" | "education";

const LIST_META: Record<ListKey, { title: string; add: string; t: string; o: string; p: string; d: string; dHint: string }> = {
  experience: {
    title: "Kinh nghiệm làm việc", add: "Thêm kinh nghiệm", t: "Vị trí", o: "Công ty", p: "Thời gian (vd 06/2025 – nay)",
    d: "Việc đã làm và kết quả", dHint: "Mỗi dòng một ý, bắt đầu bằng động từ: Xây dựng…, Phân tích…, Giảm…% thời gian…",
  },
  projects: {
    title: "Dự án", add: "Thêm dự án", t: "Tên dự án", o: "Vai trò / công nghệ", p: "Thời gian",
    d: "Bạn làm gì, kết quả ra sao", dHint: "Mỗi dòng một ý. Có số liệu càng tốt (số người dùng, độ chính xác…).",
  },
  education: {
    title: "Học vấn", add: "Thêm trường", t: "Bằng / ngành học", o: "Trường", p: "Thời gian (vd 2022 – 2026)",
    d: "GPA, thành tích (không bắt buộc)", dHint: "Mỗi dòng một ý, vd: GPA 3.4/4.0, Học bổng khuyến khích học tập.",
  },
};

/** Tạo CV một cột chuẩn ATS từ form: xem trước trực tiếp, tải PDF/Word/.txt, lưu vào tài khoản hoặc phân tích ngay. */
export function CvBuilder() {
  const router = useRouter();
  const [data, setData] = useState<CvData>(() => emptyCv());
  const [loaded, setLoaded] = useState(false);

  // Nháp lưu trên chính máy này (localStorage) để tải lại trang không mất; không gửi lên máy chủ
  useEffect(() => {
    const draft = loadDraft();
    /* eslint-disable-next-line react-hooks/set-state-in-effect -- đọc nháp sau khi hydrate */
    if (draft) setData(draft);
    setLoaded(true);
  }, []);
  useEffect(() => {
    if (!loaded) return;
    const t = setTimeout(() => saveDraft(data), 400);
    return () => clearTimeout(t);
  }, [data, loaded]);

  const text = useMemo(() => buildCvText(data), [data]);
  const blocks = useMemo(() => parseCv(text), [text]);
  const tips = useMemo(() => builderTips(data), [data]);
  const fileName = safeFileName("CV", data.name || null, data.headline || null);
  const set = <K extends keyof CvData>(key: K, value: CvData[K]) => setData((d) => ({ ...d, [key]: value }));

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[1fr_1.05fr]">
      <div className="space-y-5">
        <div className={`${cardSurface} flex flex-wrap items-center gap-3 p-4`}>
          <Segmented<CvLang> label="Ngôn ngữ CV" value={data.lang} onChange={(v) => set("lang", v)}
            options={[{ value: "vi", label: "Tiếng Việt" }, { value: "en", label: "English" }]} />
          <div className="ml-auto flex flex-wrap gap-2">
            <Button variant="secondary" icon={WandSparkles} onClick={() => setData(sampleCv())}>Xem CV mẫu</Button>
            <Button variant="secondary" icon={Eraser}
              onClick={() => { setData(emptyCv(data.lang)); clearDraft(); }}>Xoá hết</Button>
          </div>
        </div>

        <Section title="Thông tin cá nhân">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Họ và tên" value={data.name} onChange={(v) => set("name", v)} max={80} />
            <Field label="Vị trí mong muốn" value={data.headline} onChange={(v) => set("headline", v)} max={100}
              placeholder="Vd: Thực tập sinh Marketing" />
            <Field label="Email" type="email" value={data.email} onChange={(v) => set("email", v)} max={120} />
            <Field label="Số điện thoại" type="tel" value={data.phone} onChange={(v) => set("phone", v)} max={30} />
            <Field label="Thành phố" value={data.city} onChange={(v) => set("city", v)} max={60} />
            <Field label="LinkedIn / GitHub / Portfolio" value={data.links} onChange={(v) => set("links", v)} max={300}
              placeholder="Cách nhau bằng dấu phẩy" />
          </div>
          <p className="text-xs text-slate-500">Không cần ảnh, ngày sinh, giới tính hay địa chỉ nhà — ATS không dùng và nên hạn chế lộ thông tin cá nhân.</p>
        </Section>

        <Section title="Mục tiêu nghề nghiệp">
          <Area label="2–3 câu: bạn là ai, giỏi gì, muốn làm vị trí nào" value={data.summary} onChange={(v) => set("summary", v)} rows={3} max={800} />
        </Section>

        {(["experience", "projects", "education"] as const).map((key) => (
          <EntryList key={key} meta={LIST_META[key]} items={data[key]} onChange={(items) => set(key, items)} />
        ))}

        <Section title="Kỹ năng">
          <Area label="Mỗi dòng một nhóm, vd: Phân tích dữ liệu: SQL, Python, Excel" value={data.skills}
            onChange={(v) => set("skills", v)} rows={4} max={1500} />
        </Section>

        <Section title="Thông tin thêm (không bắt buộc)">
          <div className="grid gap-3 sm:grid-cols-2">
            <Area label="Chứng chỉ (mỗi dòng một chứng chỉ)" value={data.certifications} onChange={(v) => set("certifications", v)} rows={3} max={1000} />
            <Area label="Ngoại ngữ" value={data.languages} onChange={(v) => set("languages", v)} rows={3} max={500} />
            <Area label="Hoạt động, tình nguyện" value={data.activities} onChange={(v) => set("activities", v)} rows={3} max={1000} />
            <Area label="Giải thưởng" value={data.awards} onChange={(v) => set("awards", v)} rows={3} max={1000} />
          </div>
        </Section>
      </div>

      <div className="space-y-4 lg:sticky lg:top-20">
        {tips.length > 0 && (
          <div className="rounded-2xl bg-warning-50 p-4 text-sm text-warning-900 ring-1 ring-warning-200">
            <p className="mb-1 flex items-center gap-2 font-semibold"><Lightbulb className="h-4 w-4" aria-hidden /> Để CV tốt hơn</p>
            <ul className="list-disc space-y-0.5 pl-5">{tips.map((t) => <li key={t}>{t}</li>)}</ul>
          </div>
        )}
        <section aria-label="Xem trước CV" className={`${cardSurface} max-h-[70vh] overflow-y-auto p-6 sm:p-8`}>
          <CvDocument blocks={blocks} markPlaceholders />
        </section>
        <div className={`${cardSurface} space-y-4 p-4 sm:p-5`}>
          <CvExportButtons text={text} blocks={blocks} fileName={fileName} />
          <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-4">
            <Button icon={ScanSearch} disabled={!data.name.trim()}
              onClick={() => { handoffToAnalyze(text); router.push("/analyze"); }}>
              Dùng CV này để phân tích với JD
            </Button>
            <SaveCvButton cvText={text} defaultName={data.headline ? `CV ${data.headline}` : "CV tạo theo mẫu"} />
          </div>
          <p className="text-xs text-slate-500">Bản nháp được lưu tự động trên trình duyệt này (không gửi lên máy chủ) cho tới khi bạn bấm Xoá hết.</p>
        </div>
      </div>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className={`${cardSurface} space-y-3 p-4 sm:p-5`}>
      <h2 className="font-bold text-slate-900">{title}</h2>
      {children}
    </section>
  );
}

function Field({ label, value, onChange, max, type = "text", placeholder }: {
  label: string; value: string; onChange: (v: string) => void; max: number; type?: string; placeholder?: string;
}) {
  const id = useId();
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="text-sm font-medium text-slate-700">{label}</label>
      <input id={id} type={type} value={value} maxLength={max} placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)} className={input} />
    </div>
  );
}

function Area({ label, value, onChange, rows, max, hint }: {
  label: string; value: string; onChange: (v: string) => void; rows: number; max: number; hint?: string;
}) {
  const id = useId();
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="text-sm font-medium text-slate-700">{label}</label>
      <textarea id={id} value={value} rows={rows} maxLength={max} aria-describedby={hint ? `${id}-h` : undefined}
        onChange={(e) => onChange(e.target.value)} className={area} />
      {hint && <p id={`${id}-h`} className="text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

function EntryList({ meta, items, onChange }: {
  meta: (typeof LIST_META)[ListKey]; items: CvEntry[]; onChange: (items: CvEntry[]) => void;
}) {
  const update = (i: number, patch: Partial<CvEntry>) => onChange(items.map((e, j) => (j === i ? { ...e, ...patch } : e)));
  return (
    <Section title={meta.title}>
      {items.length === 0 && <p className="text-sm text-slate-500">Chưa có mục nào.</p>}
      <ol className="space-y-4">
        {items.map((e, i) => (
          <li key={i} className="space-y-3 rounded-2xl border border-slate-200 p-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label={meta.t} value={e.title} onChange={(v) => update(i, { title: v })} max={150} />
              <Field label={meta.o} value={e.org} onChange={(v) => update(i, { org: v })} max={150} />
              <Field label={meta.p} value={e.period} onChange={(v) => update(i, { period: v })} max={60} />
            </div>
            <Area label={meta.d} hint={meta.dHint} value={e.details} onChange={(v) => update(i, { details: v })} rows={3} max={2000} />
            <button type="button" onClick={() => onChange(items.filter((_, j) => j !== i))}
              className={`inline-flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm text-slate-600 hover:bg-danger-50 hover:text-danger-700 ${focusRing}`}>
              <Trash2 className="h-4 w-4" aria-hidden /> Xoá mục này
            </button>
          </li>
        ))}
      </ol>
      <Button variant="secondary" icon={Plus} onClick={() => onChange([...items, emptyEntry()])}>{meta.add}</Button>
    </Section>
  );
}
