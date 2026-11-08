"use client";

/** Mục 6 — trạng thái đăng nhập dùng chung cho cả web (cookie phiên httpOnly do backend quản lý). */

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import * as api from "@/lib/api";
import { useHydrated } from "@/lib/hydration";
import type { User } from "@/types/account";

interface AuthState {
  user: User | null;
  loading: boolean; // đang kiểm tra phiên lúc mở trang
  login: (email: string, password: string) => Promise<User>;
  register: (email: string, password: string, name: string, acceptTerms: boolean) => Promise<User>;
  logout: () => Promise<void>;
  deleteAccount: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    api.getMe()
      .then((u) => { if (alive) setUser(u); })
      .catch(() => { /* backend chưa chạy → coi như khách */ })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const u = await api.login(email, password);
    setUser(u);
    return u;
  }, []);
  const register = useCallback(async (email: string, password: string, name: string, acceptTerms: boolean) => {
    const u = await api.register(email, password, name, acceptTerms);
    setUser(u);
    return u;
  }, []);
  const logout = useCallback(async () => {
    await api.logout();
    setUser(null);
  }, []);
  const deleteAccount = useCallback(async () => {
    await api.deleteAccount();
    setUser(null);
  }, []);

  const value = useMemo(() => ({ user, loading, login, register, logout, deleteAccount }),
    [user, loading, login, register, logout, deleteAccount]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  const hydrated = useHydrated();
  if (!ctx) throw new Error("useAuth phải nằm trong <AuthProvider>");
  // Component nằm trong Suspense có thể hydrate SAU khi phiên đăng nhập đã tải xong → nếu hiện ngay trạng thái
  // mới sẽ lệch với HTML của server (hydration mismatch). Giữ "đang tải" cho tới khi chính component đã hydrate.
  return hydrated ? ctx : { ...ctx, user: null, loading: true };
}
