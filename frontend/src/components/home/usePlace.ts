"use client";

import { useEffect, useRef, useState } from "react";

import { useHydrated } from "@/lib/hydration";

export type Place = "in" | "above" | "below";

/** Vị trí phần tử so với màn hình, cập nhật liên tục nên hiệu ứng chạy lại mỗi lần cuộn tới, theo cả hai chiều.
 *  Chỉ ẩn sau khi JS đã chạy, tránh nội dung biến mất nếu JS lỗi. */
export function usePlace<T extends Element>(rootMargin = "-8% 0px -12% 0px") {
  const ref = useRef<T>(null);
  const hydrated = useHydrated();
  const [place, setPlace] = useState<Place>("below");

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([entry]) => {
      setPlace(entry.isIntersecting ? "in" : entry.boundingClientRect.top < 0 ? "above" : "below");
    }, { rootMargin });
    io.observe(el);
    return () => io.disconnect();
  }, [rootMargin]);

  return { ref, place: hydrated ? place : "in" as Place };
}
