import type { Metadata } from "next";

import { AuthPage } from "@/components/account/AuthPage";

export const metadata: Metadata = { title: "Đăng nhập — CVMatch" };

export default function LoginPage() {
  return <AuthPage mode="login" />;
}
