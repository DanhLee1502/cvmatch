"use client";

import { FileText, History, KeyRound, LogOut, ShieldCheck, UserRound, UserX } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { ChangePasswordForm } from "@/components/account/ChangePasswordForm";
import { ConfirmButton } from "@/components/account/ConfirmButton";
import { ConsentCheckbox } from "@/components/consent/ConsentGate";
import { RequireLogin } from "@/components/account/RequireLogin";
import { PageHero } from "@/components/PageHero";
import { SavedCvManager } from "@/components/upload/SavedCvs";
import { Button, Card, focusRing } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { fmtDate } from "@/types/account";

/** Mục 6 — thông tin tài khoản, đổi mật khẩu, quản lý đồng ý, đăng xuất, xoá tài khoản (kèm toàn bộ lịch sử). */
export default function AccountPage() {
  return (
    <PageHero width="md" eyebrow="Tài khoản" icon={UserRound}
      title={<>Quản lý <span className="text-gradient">tài khoản</span></>}
      desc="Quản lý CV đã lưu, đổi mật khẩu, quản lý sự đồng ý xử lý dữ liệu, xem lịch sử hoặc xoá tài khoản.">
      <RequireLogin what="tài khoản"><Account /></RequireLogin>
    </PageHero>
  );
}

function Account() {
  const { user, logout, deleteAccount } = useAuth();
  const router = useRouter();
  if (!user) return null;
  return (
    <div className="space-y-6">
      <Card>
        <div className="mb-5 flex items-center gap-4">
          <span className="bg-cta grid h-14 w-14 shrink-0 place-items-center rounded-full text-xl font-extrabold uppercase text-brand-950 ring-4 ring-brand-50" aria-hidden>
            {(user.name || user.email).trim().charAt(0)}
          </span>
          <span className="min-w-0">
            <span className="block truncate text-lg font-bold text-slate-900">{user.name || user.email.split("@")[0]}</span>
            <span className="block truncate text-sm text-slate-600">{user.email}</span>
          </span>
        </div>
        <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-3 border-t border-brand-100 pt-4 text-sm">
          <dt className="text-slate-500">Tên</dt><dd className="font-medium text-slate-900">{user.name || "—"}</dd>
          <dt className="text-slate-500">Email</dt><dd className="break-all font-medium text-slate-900">{user.email}</dd>
          <dt className="text-slate-500">Tham gia</dt><dd className="font-medium text-slate-900">{fmtDate(user.created_at)}</dd>
        </dl>
        <div className="mt-5 flex flex-wrap gap-2">
          <Link href="/history" className={`bg-cta inline-flex min-h-11 items-center gap-2 rounded-full px-5 text-sm font-semibold text-brand-950 shadow-md transition hover:brightness-105 ${focusRing}`}>
            <History className="h-4 w-4" aria-hidden /> Lịch sử phân tích
          </Link>
          <Button variant="secondary" icon={LogOut} onClick={async () => { await logout(); router.push("/"); }}>Đăng xuất</Button>
        </div>
      </Card>

      <Card title="CV đã lưu" icon={FileText}>
        <SavedCvManager />
      </Card>

      <Card title="Đổi mật khẩu" icon={KeyRound}>
        <ChangePasswordForm />
      </Card>

      <Card title="Đồng ý xử lý dữ liệu" icon={ShieldCheck}>
        <p className="mb-3 text-sm leading-relaxed text-slate-600">
          Bỏ tick để <b className="text-slate-800">rút lại sự đồng ý</b> trên trình duyệt này: CVMatch sẽ không gửi CV hay câu hỏi
          của bạn tới AI cho tới khi bạn đồng ý lại. Việc rút lại không ảnh hưởng tới các lần xử lý trước đó. Muốn xoá dữ liệu đã lưu,
          hãy xoá lịch sử hoặc xoá tài khoản bên dưới.
        </p>
        <ConsentCheckbox />
      </Card>

      <Card title="Xoá tài khoản" icon={UserX} className="border-danger-200">
        <p className="mb-4 text-sm leading-relaxed text-slate-600">
          Xoá vĩnh viễn tài khoản cùng <b className="text-slate-800">toàn bộ lịch sử phân tích và CV đã lưu</b> (gồm nội dung CV và JD).
          Không thể hoàn tác.
        </p>
        <ConfirmButton label="Xoá tài khoản" confirmLabel="Xoá vĩnh viễn" question="Chắc chắn xoá tài khoản?" icon={UserX}
          onConfirm={async () => { await deleteAccount(); router.push("/"); }} />
      </Card>
    </div>
  );
}
