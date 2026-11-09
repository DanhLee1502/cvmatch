import type { Metadata } from "next";

import { ResetPasswordForm } from "@/components/account/PasswordRecovery";

export const metadata: Metadata = { title: "Đặt mật khẩu mới — CVMatch", robots: { index: false } };

export default function ResetPasswordPage() {
  return <ResetPasswordForm />;
}
