"use client";

import { FileText, History, KeyRound, LogOut, NotebookPen, ShieldCheck, UserRound, UserX } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ChangePasswordForm } from "@/components/account/ChangePasswordForm";
import { ConfirmButton } from "@/components/account/ConfirmButton";
import { AboutForm, AccountInfo } from "@/components/account/ProfileSection";
import { ConsentCheckbox } from "@/components/consent/ConsentGate";
import { RequireLogin } from "@/components/account/RequireLogin";
import { PageHero } from "@/components/PageHero";
import { SavedCvManager } from "@/components/upload/SavedCvs";
import { Button, Card, ErrorAlert, focusRing } from "@/components/ui";
import { getProfile } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Profile } from "@/types/account";

/** Mục 6 — thông tin tài khoản (ảnh, tên, đổi email), giới thiệu bản thân, CV đã lưu, đổi mật khẩu, quản lý đồng ý, đăng xuất, xoá tài khoản (kèm toàn bộ lịch sử). */
export default function AccountPage() {
  return (
    <PageHero width="md" eyebrow="Tài khoản" icon={UserRound}
      title={<>Quản lý <span className="text-gradient">tài khoản</span></>}
      desc="Cập nhật ảnh, tên, email và giới thiệu bản thân; quản lý CV đã lưu, đổi mật khẩu, quản lý sự đồng ý xử lý dữ liệu, xem lịch sử hoặc xoá tài khoản.">
      <RequireLogin what="tài khoản"><Account /></RequireLogin>
    </PageHero>
  );
}

function Account() {
  const { user, logout, deleteAccount } = useAuth();
  const router = useRouter();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);
  const userId = user?.id;

  useEffect(() => {
    if (!userId) return;
    let alive = true;
    getProfile()
      .then((p) => { if (alive) setProfile(p); })
      .catch((e) => { if (alive) setProfileError(e instanceof Error ? e.message : "Không tải được hồ sơ."); });
    return () => { alive = false; };
  }, [userId]);

  if (!user) return null;
  return (
    <div className="space-y-6">
      <Card title="Thông tin cá nhân" icon={UserRound}>
        <AccountInfo user={user} profile={profile} onProfile={setProfile} actions={
          <>
            <Link href="/history" className={`bg-cta inline-flex min-h-11 items-center gap-2 rounded-full px-5 text-sm font-semibold text-brand-950 shadow-md transition hover:brightness-105 ${focusRing}`}>
              <History className="h-4 w-4" aria-hidden /> Lịch sử phân tích
            </Link>
            <Button variant="secondary" icon={LogOut} onClick={async () => { await logout(); router.push("/"); }}>Đăng xuất</Button>
          </>
        } />
        <ErrorAlert message={profileError} />
      </Card>

      <Card title="Giới thiệu bản thân" icon={NotebookPen}>
        <p className="mb-4 text-sm leading-relaxed text-slate-600">
          Viết vài dòng về bạn, mục tiêu và hướng đi nghề nghiệp — để tự nhìn lại và dùng khi viết phần tóm tắt CV hay thư
          xin việc. Chỉ bạn xem được.
        </p>
        {profile ? (
          <AboutForm key={user.id} user={user} profile={profile} onSaved={setProfile} />
        ) : !profileError && (
          <div className="h-48 animate-pulse rounded-2xl bg-slate-100" aria-busy="true" aria-label="Đang tải" />
        )}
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
