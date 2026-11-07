import type { Metadata } from "next";

import { AuthPage } from "@/components/account/AuthPage";

export const metadata: Metadata = { title: "Đăng ký — CVMatch" };

export default function RegisterPage() {
  return <AuthPage mode="register" />;
}
