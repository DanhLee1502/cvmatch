import type { Metadata } from "next";
import { Be_Vietnam_Pro } from "next/font/google";
import { Suspense } from "react";

import { BackendWakeNotice } from "@/components/BackendWakeNotice";
import { ChatWidget } from "@/components/chat/ChatWidget";
import { PageViewTracker } from "@/components/PageViewTracker";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader, SiteHeaderWithPath } from "@/components/SiteHeader";
import { AuthProvider } from "@/lib/auth";
import { ChatProvider } from "@/lib/chat-context";
import "./globals.css";

const font = Be_Vietnam_Pro({
  variable: "--font-be-vietnam",
  subsets: ["latin", "vietnamese"],
  weight: ["400", "500", "600", "700", "800"],
});

export const metadata: Metadata = {
  // Địa chỉ gốc cho link tuyệt đối trong thẻ meta (ảnh xem trước khi chia sẻ, canonical của bài viết)
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://cvmatchvn.vercel.app"),
  title: "CVMatch — Đánh giá CV theo JD",
  description: "Chấm điểm mức độ phù hợp giữa CV và mô tả công việc, gợi ý chỉnh sửa CV.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="vi" className={`${font.variable} h-full antialiased`}>
      <body className="bg-page-glow flex min-h-full flex-col">
        <AuthProvider>
          <ChatProvider>
            {/* usePathname cần Suspense ở route động khi bật Cache Components; bản dự phòng không tô mục đang mở */}
            <Suspense fallback={<SiteHeader pathname={null} fallback />}>
              <SiteHeaderWithPath />
            </Suspense>
            {children}
            <SiteFooter />
            <ChatWidget />
            <BackendWakeNotice />
            <Suspense fallback={null}><PageViewTracker /></Suspense>
          </ChatProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
