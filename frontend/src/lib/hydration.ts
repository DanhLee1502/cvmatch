"use client";

import { useSyncExternalStore } from "react";

const noopSubscribe = () => () => {};

/** false khi render trên server và trong lần hydrate; true sau khi component đã gắn vào HTML.
 *  Dùng cho phần giao diện phụ thuộc trạng thái chỉ có ở client (đăng nhập, đường dẫn hiện tại) để tránh lệch HTML. */
export function useHydrated(): boolean {
  return useSyncExternalStore(noopSubscribe, () => true, () => false);
}
