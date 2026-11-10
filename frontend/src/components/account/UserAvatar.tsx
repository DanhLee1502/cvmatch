"use client";

import { useState } from "react";

import { avatarUrl } from "@/lib/api";
import type { User } from "@/types/account";

const SIZES = {
  sm: "h-8 w-8 text-sm",
  lg: "h-20 w-20 text-3xl ring-4 ring-brand-50",
};

/** Ảnh đại diện; chưa có ảnh (hoặc ảnh lỗi) thì hiện chữ cái đầu của tên. */
export function UserAvatar({ user, size }: { user: User; size: keyof typeof SIZES }) {
  const url = avatarUrl(user);
  const [failed, setFailed] = useState<string | null>(null);
  const initial = (user.name || user.email).trim().charAt(0).toUpperCase();

  if (url && failed !== url) {
    return (
      // eslint-disable-next-line @next/next/no-img-element -- ảnh riêng của người dùng, cần cookie đăng nhập, không qua next/image
      <img src={url} alt="" onError={() => setFailed(url)}
        className={`${SIZES[size]} shrink-0 rounded-full bg-brand-50 object-cover`} />
    );
  }
  return (
    <span aria-hidden className={`${SIZES[size]} grid shrink-0 place-items-center rounded-full font-extrabold ${
      size === "sm" ? "bg-brand-100 text-brand-700" : "bg-cta text-brand-950"
    }`}>
      {initial}
    </span>
  );
}
