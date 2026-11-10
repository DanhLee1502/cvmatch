"use client";

import { Camera, Check, Mail, MailCheck, PencilLine, Save, Trash2, X } from "lucide-react";
import { useId, useRef, useState } from "react";

import { UserAvatar } from "@/components/account/UserAvatar";
import { Button, ErrorAlert, focusRing } from "@/components/ui";
import {
  cancelEmailChange, confirmEmailChange, deleteAvatar, requestEmailChange, updateProfile, uploadAvatar,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { squareAvatar } from "@/lib/image";
import type { Profile, User } from "@/types/account";

const errorText = (e: unknown) => (e instanceof Error ? e.message : "Có lỗi xảy ra.");
const input =
  "min-h-11 w-full min-w-0 rounded-xl border border-slate-300 bg-white px-3 text-base text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm";
const textLink = `inline-flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm font-semibold text-brand-700 hover:bg-brand-50 ${focusRing}`;
const ghost = `min-h-11 rounded-xl px-3 text-sm font-medium text-slate-600 hover:bg-slate-100 ${focusRing}`;

export const PROFILE_MAX_TEXT = 2000;

// ---------- Ảnh đại diện ----------

function AvatarEditor({ user }: { user: User }) {
  const { updateUser } = useAuth();
  const fileRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function pick(file: File | undefined) {
    if (!file) return;
    setError(null);
    if (!/^image\/(jpeg|png|webp)$/.test(file.type)) {
      setError("Chỉ nhận ảnh JPG, PNG hoặc WEBP.");
      return;
    }
    setBusy(true);
    try {
      updateUser(await uploadAvatar(await squareAvatar(file)));
    } catch (e) {
      setError(e instanceof Error && e.message !== "decode" ? e.message : "Không đọc được ảnh này. Hãy thử ảnh khác.");
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function remove() {
    setError(null);
    setBusy(true);
    try {
      updateUser(await deleteAvatar());
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col items-start gap-2">
      <div className="flex flex-wrap items-center gap-4">
        <span className={`relative ${busy ? "opacity-60" : ""}`}>
          <UserAvatar user={user} size="lg" />
        </span>
        <div className="flex flex-wrap gap-2">
          <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" tabIndex={-1}
            aria-hidden onChange={(e) => pick(e.target.files?.[0])} />
          <Button variant="secondary" icon={Camera} loading={busy} onClick={() => fileRef.current?.click()}>
            {user.avatar_version ? "Đổi ảnh" : "Thêm ảnh đại diện"}
          </Button>
          {user.avatar_version && (
            <button type="button" onClick={remove} disabled={busy} className={`${ghost} inline-flex items-center gap-1.5 hover:bg-danger-50 hover:text-danger-700`}>
              <Trash2 className="h-4 w-4" aria-hidden /> Xoá ảnh
            </button>
          )}
        </div>
      </div>
      <p className="text-xs text-slate-500">JPG, PNG hoặc WEBP. Ảnh được cắt vuông và chỉ hiện cho bạn khi đăng nhập.</p>
      <ErrorAlert message={error} />
    </div>
  );
}

// ---------- Tên ----------

function NameRow({ user, profile, onSaved }: { user: User; profile: Profile | null; onSaved: (p: Profile) => void }) {
  const id = useId();
  const { updateUser } = useAuth();
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    if (!profile) return;
    setError(null);
    setBusy(true);
    try {
      const clean = name.trim().replace(/\s+/g, " ");
      const p = await updateProfile({ name: clean, about: profile.about, goals: profile.goals, career_direction: profile.career_direction });
      updateUser({ ...user, name: clean });
      onSaved(p);
      setEditing(false);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  if (!editing) {
    return (
      <Row label="Tên">
        <span className="min-w-0 flex-1 break-words font-medium text-slate-900">{user.name || "—"}</span>
        <button type="button" className={textLink} disabled={!profile}
          onClick={() => { setName(user.name); setEditing(true); setError(null); }}>
          <PencilLine className="h-4 w-4" aria-hidden /> Sửa
        </button>
      </Row>
    );
  }
  return (
    <Row label="Tên" htmlFor={`${id}-name`}>
      <div className="w-full space-y-2">
        <div className="flex flex-wrap gap-2">
          <input id={`${id}-name`} value={name} maxLength={100} autoFocus onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") save(); if (e.key === "Escape") setEditing(false); }}
            autoComplete="name" className={`${input} flex-1 basis-48`} />
          <Button icon={Check} loading={busy} onClick={save}>Lưu</Button>
          <button type="button" className={ghost} onClick={() => setEditing(false)}>Huỷ</button>
        </div>
        <ErrorAlert message={error} />
      </div>
    </Row>
  );
}

// ---------- Email ----------

function EmailRow({ user, profile, onProfile }: { user: User; profile: Profile | null; onProfile: (p: Profile) => void }) {
  const id = useId();
  const { updateUser } = useAuth();
  const [form, setForm] = useState(false);
  const [newEmail, setNewEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const pending = profile?.pending_email ?? null;

  async function run(fn: () => Promise<void>) {
    setError(null);
    setBusy(true);
    try {
      await fn();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  const send = () => run(async () => {
    onProfile(await requestEmailChange(newEmail.trim(), password));
    setPassword("");
    setCode("");
    setForm(false);
  });
  const confirm = () => run(async () => {
    const u = await confirmEmailChange(code.trim());
    updateUser(u);
    if (profile) onProfile({ ...profile, pending_email: null });
    setDone(u.email);
    setCode("");
  });
  const cancel = () => run(async () => {
    await cancelEmailChange();
    if (profile) onProfile({ ...profile, pending_email: null });
  });

  // Bước 2: đã gửi mã tới email mới → nhập mã
  if (pending && !form) {
    return (
      <Row label="Email" htmlFor={`${id}-code`}>
        <div className="w-full space-y-3">
          <p className="break-all font-medium text-slate-900">{user.email}</p>
          <div className="rounded-2xl border border-brand-100 bg-brand-50/50 p-3 text-sm leading-relaxed text-slate-700">
            <p className="flex items-start gap-2">
              <MailCheck className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
              <span>
                Đã gửi mã 6 số tới email mới <b className="break-all text-slate-900">{pending}</b>. Nhập mã để xác nhận
                email này là của bạn. Mã có hiệu lực 10 phút; không thấy thì xem thư mục Spam. Email hiện tại cũng nhận một
                thư báo về yêu cầu này.
              </span>
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <label htmlFor={`${id}-code`} className="sr-only">Mã xác nhận</label>
            <input id={`${id}-code`} value={code} inputMode="numeric" autoComplete="one-time-code" maxLength={6}
              placeholder="Mã 6 số" onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
              onKeyDown={(e) => { if (e.key === "Enter" && code.length === 6) confirm(); }}
              className={`${input} w-40 flex-none text-center font-mono tracking-[0.3em]`} />
            <Button icon={Check} loading={busy} disabled={code.length !== 6} onClick={confirm}>Xác nhận đổi email</Button>
          </div>
          <div className="flex flex-wrap gap-1">
            <button type="button" className={ghost} disabled={busy}
              onClick={() => { setNewEmail(pending); setForm(true); setError(null); }}>Gửi lại mã</button>
            <button type="button" className={ghost} disabled={busy} onClick={cancel}>Huỷ đổi email</button>
          </div>
          <ErrorAlert message={error} />
        </div>
      </Row>
    );
  }

  // Bước 1: nhập email mới + mật khẩu
  if (form) {
    return (
      <Row label="Email" htmlFor={`${id}-new`}>
        <div className="w-full space-y-3">
          <p className="break-all text-sm text-slate-600">Hiện tại: <b className="text-slate-900">{user.email}</b></p>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label htmlFor={`${id}-new`} className="text-sm font-medium text-slate-700">Email mới</label>
              <input id={`${id}-new`} type="email" value={newEmail} autoComplete="email" autoFocus
                onChange={(e) => setNewEmail(e.target.value)} className={input} />
            </div>
            <div className="space-y-1">
              <label htmlFor={`${id}-pw`} className="text-sm font-medium text-slate-700">Mật khẩu hiện tại</label>
              <input id={`${id}-pw`} type="password" value={password} autoComplete="current-password"
                onChange={(e) => setPassword(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter" && newEmail.trim() && password) send(); }} className={input} />
            </div>
          </div>
          <p className="text-xs leading-relaxed text-slate-500">
            Mã xác nhận sẽ được gửi tới <b>email mới</b> để chắc chắn email đó là của bạn; email hiện tại nhận thư báo.
            Đổi xong, các lần đăng nhập sau dùng email mới và các thiết bị khác sẽ bị đăng xuất.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button icon={Mail} loading={busy} disabled={!newEmail.trim() || !password} onClick={send}>Gửi mã xác nhận</Button>
            <button type="button" className={ghost} onClick={() => { setForm(false); setPassword(""); setError(null); }}>Huỷ</button>
          </div>
          <ErrorAlert message={error} />
        </div>
      </Row>
    );
  }

  return (
    <Row label="Email">
      <div className="min-w-0 flex-1">
        <span className="block break-all font-medium text-slate-900">{user.email}</span>
        {done === user.email && (
          <span role="status" className="mt-1 flex items-start gap-1.5 text-sm text-success-700">
            <Check className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
            Đã đổi email. Từ lần sau hãy đăng nhập bằng email này.
          </span>
        )}
      </div>
      <button type="button" className={textLink} disabled={!profile}
        onClick={() => { setNewEmail(""); setForm(true); setError(null); setDone(null); }}>
        <PencilLine className="h-4 w-4" aria-hidden /> Đổi email
      </button>
    </Row>
  );
}

function Row({ label, htmlFor, children }: { label: string; htmlFor?: string; children: React.ReactNode }) {
  return (
    <div className="grid gap-1 border-t border-brand-100 py-3 sm:grid-cols-[6rem_1fr] sm:gap-4">
      {htmlFor ? (
        <label htmlFor={htmlFor} className="pt-2.5 text-sm text-slate-500">{label}</label>
      ) : (
        <span className="pt-2.5 text-sm text-slate-500">{label}</span>
      )}
      <div className="flex min-w-0 flex-wrap items-center gap-2 text-sm">{children}</div>
    </div>
  );
}

/** Thẻ thông tin tài khoản: ảnh đại diện, tên, email (đổi email bằng mã gửi tới email mới). */
export function AccountInfo({ user, profile, onProfile, actions }: {
  user: User; profile: Profile | null; onProfile: (p: Profile) => void; actions: React.ReactNode;
}) {
  return (
    <div>
      <AvatarEditor user={user} />
      <div className="mt-5">
        <NameRow user={user} profile={profile} onSaved={onProfile} />
        <EmailRow user={user} profile={profile} onProfile={onProfile} />
      </div>
      <div className="mt-4 flex flex-wrap gap-2 border-t border-brand-100 pt-5">{actions}</div>
    </div>
  );
}

// ---------- Giới thiệu bản thân ----------

const ABOUT_FIELDS = [
  { key: "about", label: "Giới thiệu bản thân", view: "Về bản thân", placeholder: "Vd: Sinh viên năm cuối CNTT, thích phân tích dữ liệu và xây dựng chatbot…" },
  { key: "goals", label: "Mục tiêu", view: "Mục tiêu", placeholder: "Vd: Tìm vị trí thực tập AI/Data trong 3 tháng tới, hoàn thành chứng chỉ…" },
  { key: "career_direction", label: "Định hướng nghề nghiệp", view: "Định hướng nghề nghiệp", placeholder: "Vd: Trong 2–3 năm trở thành Data Analyst, sau đó chuyển sang Machine Learning Engineer…" },
] as const;

type AboutKey = (typeof ABOUT_FIELDS)[number]["key"];

const fromProfile = (p: Profile): Record<AboutKey, string> =>
  ({ about: p.about, goals: p.goals, career_direction: p.career_direction });

/** Giới thiệu bản thân (gồm mục tiêu, định hướng nghề nghiệp): mặc định chỉ hiện nội dung, bấm "Chỉnh sửa" mới mở ô nhập.
 *  Lưu xong quay về chế độ xem. */
export function AboutSection({ user, profile, onSaved }: { user: User; profile: Profile; onSaved: (p: Profile) => void }) {
  const id = useId();
  const [editing, setEditing] = useState(false);
  const [values, setValues] = useState<Record<AboutKey, string>>(() => fromProfile(profile));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const editRef = useRef<HTMLButtonElement>(null);
  const firstRef = useRef<HTMLTextAreaElement>(null);
  const filled = ABOUT_FIELDS.filter((f) => profile[f.key].trim());
  const tooLong = ABOUT_FIELDS.some((f) => values[f.key].length > PROFILE_MAX_TEXT);

  function open() {
    setValues(fromProfile(profile));
    setError(null);
    setSaved(false);
    setEditing(true);
    requestAnimationFrame(() => firstRef.current?.focus());
  }

  function close() {
    setEditing(false);
    setError(null);
    requestAnimationFrame(() => editRef.current?.focus());
  }

  async function save() {
    setError(null);
    setBusy(true);
    try {
      onSaved(await updateProfile({ name: user.name, ...values }));
      setSaved(true);
      close();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  if (!editing) {
    return (
      <div className="space-y-4">
        {filled.length > 0 ? (
          <div className="space-y-4 rounded-2xl bg-brand-50/40 p-4 ring-1 ring-brand-100 sm:p-5">
            {filled.map((f) => (
              <section key={f.key}>
                <h3 className="text-xs font-semibold uppercase tracking-wide text-brand-700">{f.view}</h3>
                <p className="mt-1 whitespace-pre-line break-words leading-relaxed text-slate-800">{profile[f.key]}</p>
              </section>
            ))}
          </div>
        ) : (
          <p className="rounded-2xl border border-dashed border-slate-300 px-4 py-6 text-center text-sm leading-relaxed text-slate-600">
            Bạn chưa viết giới thiệu. Viết vài dòng về bạn, mục tiêu và định hướng nghề nghiệp — để tự nhìn lại và dùng khi
            viết phần tóm tắt CV hay thư xin việc. Chỉ bạn xem được.
          </p>
        )}
        <div className="flex flex-wrap items-center gap-3">
          <Button ref={editRef} variant={filled.length ? "secondary" : "primary"} icon={PencilLine} onClick={open}>
            {filled.length ? "Chỉnh sửa" : "Viết giới thiệu"}
          </Button>
          {saved && (
            <span role="status" className="inline-flex items-center gap-1.5 text-sm text-success-700">
              <Check className="h-4 w-4" aria-hidden /> Đã lưu
            </span>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <p className="text-sm leading-relaxed text-slate-600">Để trống mục nào thì mục đó không hiện. Chỉ bạn xem được.</p>
      {ABOUT_FIELDS.map((f, i) => (
        <div key={f.key} className="space-y-1.5">
          <div className="flex items-baseline justify-between gap-2">
            <label htmlFor={`${id}-${f.key}`} className="text-sm font-semibold text-slate-800">{f.label}</label>
            <span className={`text-xs ${values[f.key].length > PROFILE_MAX_TEXT ? "text-danger-700" : "text-slate-500"}`}>
              {values[f.key].length.toLocaleString("vi-VN")}/{PROFILE_MAX_TEXT.toLocaleString("vi-VN")}
            </span>
          </div>
          <textarea id={`${id}-${f.key}`} ref={i === 0 ? firstRef : undefined} rows={4} value={values[f.key]}
            placeholder={f.placeholder} onChange={(e) => setValues((v) => ({ ...v, [f.key]: e.target.value }))}
            onKeyDown={(e) => { if (e.key === "Escape" && !busy) close(); }}
            className="w-full resize-y rounded-2xl border border-slate-300 bg-white p-3 text-base leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm" />
        </div>
      ))}
      <div className="flex flex-wrap items-center gap-2">
        <Button icon={Save} loading={busy} disabled={tooLong} onClick={save}>Lưu</Button>
        <button type="button" className={`${ghost} inline-flex items-center gap-1.5`} disabled={busy} onClick={close}>
          <X className="h-4 w-4" aria-hidden /> Huỷ
        </button>
      </div>
      <ErrorAlert message={error} />
    </div>
  );
}
