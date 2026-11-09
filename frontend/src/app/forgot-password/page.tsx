import type { Metadata } from "next";

import { ForgotPasswordForm } from "@/components/account/PasswordRecovery";

export const metadata: Metadata = { title: "Quên mật khẩu — CVMatch" };

export default function ForgotPasswordPage() {
  return <ForgotPasswordForm />;
}
