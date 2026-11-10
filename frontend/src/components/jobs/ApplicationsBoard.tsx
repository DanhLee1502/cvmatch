"use client";

import { CalendarDays, ClipboardList, ExternalLink, Pencil, Plus, ScanSearch } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useMemo, useState } from "react";

import { ConfirmButton } from "@/components/account/ConfirmButton";
import { JobSearchLinks } from "@/components/jobs/JobSearchLinks";
import { scoreTone } from "@/components/result/scoreColor";
import { Button, ErrorAlert, cardSurface, focusRing } from "@/components/ui";
import { createApplication, deleteApplication, listApplications, updateApplication } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  APPLICATION_STATUS, type ApplicationStatus, type JobApplication, type JobApplicationInput,
} from "@/types/account";

const ORDER: ApplicationStatus[] = ["saved", "applied", "interview", "offer", "rejected"];
const input = "min-h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-base text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-4 focus:ring-brand-100 sm:text-sm";

function today(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function fmtDay(iso: string | null): string {
  if (!iso) return "";
  const [y, m, d] = iso.split("-");
  return `${d}/${m}/${y}`;
}

/** Theo dõi đơn ứng tuyển: thêm / sửa / đổi trạng thái / xoá; lọc theo trạng thái. */
export function ApplicationsBoard() {
  const { user } = useAuth();
  const [items, setItems] = useState<JobApplication[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<number | null>(null);
  const [filter, setFilter] = useState<ApplicationStatus | "all">("all");

  useEffect(() => {
    if (!user) return;
    let alive = true;
    listApplications().then((r) => { if (alive) setItems(r); })
      .catch((e) => { if (alive) setError(e instanceof Error ? e.message : "Có lỗi xảy ra."); });
    return () => { alive = false; };
  }, [user]);

  const counts = useMemo(() => {
    const c = Object.fromEntries(ORDER.map((s) => [s, 0])) as Record<ApplicationStatus, number>;
    items?.forEach((a) => { c[a.status] += 1; });
    return c;
  }, [items]);
  const shown = (items ?? []).filter((a) => filter === "all" || a.status === filter);

  async function add(body: JobApplicationInput) {
    const created = await createApplication(body);
    setItems((cur) => [created, ...(cur ?? [])]);
    setAdding(false);
  }
  async function save(id: number, body: Partial<JobApplicationInput>) {
    const updated = await updateApplication(id, body);
    setItems((cur) => (cur ?? []).map((a) => (a.id === id ? updated : a)));
    setEditing(null);
  }
  async function remove(id: number) {
    await deleteApplication(id);
    setItems((cur) => (cur ?? []).filter((a) => a.id !== id));
  }

  if (error) return <ErrorAlert message={error} />;
  if (!items) return <div className="h-48 animate-pulse rounded-3xl bg-white/80 shadow-lg shadow-brand-900/5" aria-busy="true" aria-label="Đang tải" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="group" aria-label="Lọc theo trạng thái" className="flex flex-wrap gap-2">
          {(["all", ...ORDER] as const).map((s) => (
            <button key={s} type="button" aria-pressed={filter === s} onClick={() => setFilter(s)}
              className={`min-h-11 rounded-full px-3.5 text-sm font-semibold ring-1 transition ${focusRing} ${
                filter === s ? "bg-brand-900 text-white ring-brand-900" : "bg-white text-slate-700 ring-slate-200 hover:bg-slate-50"}`}>
              {s === "all" ? "Tất cả" : APPLICATION_STATUS[s].label}
              <span className="ml-1.5 tabular-nums opacity-70">{s === "all" ? items.length : counts[s]}</span>
            </button>
          ))}
        </div>
        {!adding && <Button icon={Plus} onClick={() => { setAdding(true); setEditing(null); }}>Thêm đơn ứng tuyển</Button>}
      </div>

      {adding && <ApplicationForm onSubmit={add} onCancel={() => setAdding(false)} />}

      {items.length === 0 && !adding ? (
        <div className={`${cardSurface} space-y-5 p-6 text-center`}>
          <p className="text-slate-700">
            Chưa có đơn nào. Ghi lại các công việc bạn đã/định nộp để không quên hạn phỏng vấn và biết mình đang ở đâu.
          </p>
          <div className="flex flex-wrap justify-center gap-2">
            <Button icon={Plus} onClick={() => setAdding(true)}>Thêm đơn đầu tiên</Button>
            <Link href="/analyze" className={`inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-medium text-slate-700 hover:bg-slate-50 ${focusRing}`}>
              <ScanSearch className="h-4 w-4" aria-hidden /> Phân tích CV với một JD
            </Link>
          </div>
        </div>
      ) : (
        <ul className="space-y-3">
          {shown.map((a) => (
            <li key={a.id}>
              {editing === a.id
                ? <ApplicationForm initial={a} onSubmit={(body) => save(a.id, body)} onCancel={() => setEditing(null)} />
                : <ApplicationCard a={a} onStatus={(status) => save(a.id, { status })} onEdit={() => { setEditing(a.id); setAdding(false); }}
                    onDelete={() => remove(a.id)} />}
            </li>
          ))}
          {shown.length === 0 && <li className="text-sm text-slate-600">Không có đơn nào ở trạng thái này.</li>}
        </ul>
      )}

      {/* key: khi có đơn mới nhất khác đi thì gợi ý từ khoá theo vị trí đó */}
      <JobSearchLinks key={items[0]?.position ?? ""} defaultQuery={items[0]?.position ?? ""} />
    </div>
  );
}

function ApplicationCard({ a, onStatus, onEdit, onDelete }: {
  a: JobApplication; onStatus: (s: ApplicationStatus) => Promise<void>; onEdit: () => void; onDelete: () => Promise<void>;
}) {
  const id = useId();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const st = APPLICATION_STATUS[a.status];

  return (
    <article className={`${cardSurface} p-4 sm:p-5`}>
      <div className="flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="text-base font-bold text-slate-900">{a.position}</h3>
          <p className="text-sm text-slate-600">{a.company || "Chưa ghi công ty"}</p>
          <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600">
            {a.applied_on && (
              <span className="inline-flex items-center gap-1.5"><CalendarDays className="h-4 w-4" aria-hidden />{fmtDay(a.applied_on)}</span>
            )}
            {a.score !== null && (
              a.analysis_id
                ? <Link href={`/history/${a.analysis_id}`} className={`rounded font-semibold hover:underline ${scoreTone(a.score).text} ${focusRing}`}>
                    Phù hợp {Math.round(a.score)}/100
                  </Link>
                : <span className={`font-semibold ${scoreTone(a.score).text}`}>Phù hợp {Math.round(a.score)}/100</span>
            )}
            {a.job_url && (
              <a href={a.job_url} target="_blank" rel="noopener noreferrer nofollow"
                className={`inline-flex items-center gap-1 rounded font-medium text-brand-700 hover:underline ${focusRing}`}>
                Tin tuyển dụng <ExternalLink className="h-3.5 w-3.5" aria-hidden /><span className="sr-only">(mở tab mới)</span>
              </a>
            )}
          </div>
          {a.notes && <p className="mt-2 whitespace-pre-line text-sm text-slate-700">{a.notes}</p>}
        </div>
        <div className="flex items-center gap-1">
          <label htmlFor={`${id}-st`} className="sr-only">Trạng thái</label>
          <select id={`${id}-st`} value={a.status} disabled={busy}
            onChange={async (e) => {
              setBusy(true); setError(null);
              try { await onStatus(e.target.value as ApplicationStatus); }
              catch (err) { setError(err instanceof Error ? err.message : "Có lỗi xảy ra."); }
              finally { setBusy(false); }
            }}
            className={`min-h-11 rounded-full px-3 text-sm font-semibold ring-1 ${st.cls} ${focusRing}`}>
            {ORDER.map((s) => <option key={s} value={s}>{APPLICATION_STATUS[s].label}</option>)}
          </select>
          <button type="button" onClick={onEdit} aria-label={`Sửa đơn ${a.position}`}
            className={`flex h-11 w-11 items-center justify-center rounded-xl text-slate-500 hover:bg-slate-100 hover:text-slate-800 ${focusRing}`}>
            <Pencil className="h-4 w-4" aria-hidden />
          </button>
          <ConfirmButton compact label={`Xoá đơn ${a.position}`} confirmLabel="Xoá" question="Xoá đơn này?" onConfirm={onDelete} />
        </div>
      </div>
      <ErrorAlert message={error} />
    </article>
  );
}

function ApplicationForm({ initial, onSubmit, onCancel }: {
  initial?: JobApplication; onSubmit: (body: JobApplicationInput) => Promise<void>; onCancel: () => void;
}) {
  const id = useId();
  const [position, setPosition] = useState(initial?.position ?? "");
  const [company, setCompany] = useState(initial?.company ?? "");
  const [jobUrl, setJobUrl] = useState(initial?.job_url ?? "");
  const [status, setStatus] = useState<ApplicationStatus>(initial?.status ?? "applied");
  const [appliedOn, setAppliedOn] = useState(initial?.applied_on ?? today());
  const [notes, setNotes] = useState(initial?.notes ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!position.trim()) { setError("Hãy nhập vị trí ứng tuyển."); return; }
    if (jobUrl.trim() && !/^https?:\/\//i.test(jobUrl.trim())) {
      setError("Link tin tuyển dụng phải bắt đầu bằng http:// hoặc https://");
      return;
    }
    setBusy(true); setError(null);
    try {
      await onSubmit({ position: position.trim(), company: company.trim(), job_url: jobUrl.trim() || null, status,
        applied_on: appliedOn || null, notes: notes.trim() });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra.");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className={`${cardSurface} animate-fade-up space-y-4 p-4 sm:p-5`}>
      <h3 className="font-bold text-slate-900">{initial ? "Sửa đơn ứng tuyển" : "Thêm đơn ứng tuyển"}</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="space-y-1">
          <label htmlFor={`${id}-pos`} className="text-sm font-medium text-slate-700">Vị trí <span className="text-danger-700">*</span></label>
          <input id={`${id}-pos`} value={position} maxLength={150} required autoFocus onChange={(e) => setPosition(e.target.value)} className={input} />
        </div>
        <div className="space-y-1">
          <label htmlFor={`${id}-co`} className="text-sm font-medium text-slate-700">Công ty</label>
          <input id={`${id}-co`} value={company} maxLength={150} onChange={(e) => setCompany(e.target.value)} className={input} />
        </div>
        <div className="space-y-1 sm:col-span-2">
          <label htmlFor={`${id}-url`} className="text-sm font-medium text-slate-700">Link tin tuyển dụng</label>
          <input id={`${id}-url`} type="url" inputMode="url" value={jobUrl} maxLength={1000} placeholder="https://"
            onChange={(e) => setJobUrl(e.target.value)} className={input} />
        </div>
        <div className="space-y-1">
          <label htmlFor={`${id}-st`} className="text-sm font-medium text-slate-700">Trạng thái</label>
          <select id={`${id}-st`} value={status} onChange={(e) => setStatus(e.target.value as ApplicationStatus)} className={input}>
            {ORDER.map((s) => <option key={s} value={s}>{APPLICATION_STATUS[s].label}</option>)}
          </select>
        </div>
        <div className="space-y-1">
          <label htmlFor={`${id}-day`} className="text-sm font-medium text-slate-700">Ngày nộp</label>
          <input id={`${id}-day`} type="date" value={appliedOn} onChange={(e) => setAppliedOn(e.target.value)} className={input} />
        </div>
        <div className="space-y-1 sm:col-span-2">
          <label htmlFor={`${id}-notes`} className="text-sm font-medium text-slate-700">Ghi chú</label>
          <textarea id={`${id}-notes`} value={notes} maxLength={2000} rows={3} placeholder="Vd: hẹn phỏng vấn 15/11, người liên hệ…"
            onChange={(e) => setNotes(e.target.value)} className={`${input} py-2`} />
        </div>
      </div>
      <ErrorAlert message={error} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" loading={busy} icon={initial ? Pencil : Plus}>{initial ? "Lưu thay đổi" : "Thêm đơn"}</Button>
        <Button variant="secondary" disabled={busy} onClick={onCancel}>Huỷ</Button>
      </div>
    </form>
  );
}

/** Nút trên trang kết quả phân tích: lưu vị trí + điểm vào danh sách đơn ứng tuyển chỉ với một lần bấm. */
export function SaveToApplications({ position, score, analysisId }: { position: string; score: number; analysisId: number | null }) {
  const { user } = useAuth();
  const [state, setState] = useState<"idle" | "busy" | "done">("idle");
  const [error, setError] = useState<string | null>(null);

  if (!user) {
    return (
      <p className="text-sm text-slate-600">
        <Link href="/login" className={`rounded font-semibold text-brand-700 hover:underline ${focusRing}`}>Đăng nhập</Link>
        {" "}để lưu công việc này vào danh sách Đơn ứng tuyển.
      </p>
    );
  }
  if (state === "done") {
    return (
      <p className="text-sm text-success-700">
        Đã lưu vào{" "}
        <Link href="/applications" className={`rounded font-semibold underline ${focusRing}`}>Đơn ứng tuyển</Link>
        {" "}(trạng thái &quot;Định nộp&quot;).
      </p>
    );
  }
  return (
    <div className="space-y-2">
      <Button variant="secondary" icon={ClipboardList} loading={state === "busy"}
        onClick={async () => {
          setState("busy"); setError(null);
          try {
            await createApplication({ position: position || "Vị trí chưa rõ", status: "saved", score, analysis_id: analysisId, applied_on: null });
            setState("done");
          } catch (e) { setError(e instanceof Error ? e.message : "Có lỗi xảy ra."); setState("idle"); }
        }}>
        Lưu vào Đơn ứng tuyển
      </Button>
      <ErrorAlert message={error} />
    </div>
  );
}
