"use client";

/** Mục 6 — trạng thái đăng nhập dùng chung cho cả web (cookie phiên httpOnly do backend quản lý). */

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";

import * as api from "@/lib/api";
import { useHydrated } from "@/lib/hydration";
import type { RegisterPending, User } from "@/types/account";

interface AuthState {
  user: User | null;
  loading: boolean; // đang kiểm tra phiên lúc mở trang
  slow: boolean; // kiểm tra phiên lâu bất thường (máy chủ đang khởi động): thanh menu hiện nút đăng nhập, không chờ tiếp
  login: (email: string, password: string) => Promise<User>;
  /** Trả về RegisterPending khi phải nhập mã gửi tới email (chưa đăng nhập), User khi tạo tài khoản ngay. */
  register: (email: string, password: string, name: string, acceptTerms: boolean) => Promise<User | RegisterPending>;
  verifyRegistration: (email: string, code: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  deleteAccount: (password: string) => Promise<void>;
  /** Cập nhật thông tin người dùng sau khi đổi tên, email, ảnh đại diện. */
  updateUser: (u: User) => void;
}

const AuthContext = createContext<AuthState | null>(null);
const SLOW_MS = 2_500;

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [slow, setSlow] = useState(false);
  // Đã đăng nhập / đăng xuất trong lúc chờ: kết quả kiểm tra phiên (gửi từ trước đó) đã lỗi thời, không được ghi đè
  const changed = useRef(false);

  useEffect(() => {
    let alive = true;
    const slowTimer = setTimeout(() => setSlow(true), SLOW_MS);
    api.getMe()
      .then((u) => { if (alive && !changed.current) setUser(u); })
      .catch(() => { /* backend chưa chạy → coi như khách */ })
      .finally(() => { clearTimeout(slowTimer); if (alive) setLoading(false); });
    return () => { alive = false; clearTimeout(slowTimer); };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const u = await api.login(email, password);
    changed.current = true;
    setUser(u);
    return u;
  }, []);
  const register = useCallback(async (email: string, password: string, name: string, acceptTerms: boolean) => {
    const r = await api.register(email, password, name, acceptTerms);
    if ("verification_required" in r) return r;
    changed.current = true;
    setUser(r);
    return r;
  }, []);
  const verifyRegistration = useCallback(async (email: string, code: string, password: string) => {
    const u = await api.verifyRegistration(email, code, password);
    changed.current = true;
    setUser(u);
    return u;
  }, []);
  const logout = useCallback(async () => {
    await api.logout();
    changed.current = true;
    setUser(null);
  }, []);
  const deleteAccount = useCallback(async (password: string) => {
    await api.deleteAccount(password);
    changed.current = true;
    setUser(null);
  }, []);

  const updateUser = useCallback((u: User) => {
    changed.current = true;
    setUser(u);
  }, []);

  const value = useMemo(() => ({ user, loading, slow, login, register, verifyRegistration, logout, deleteAccount, updateUser }),
    [user, loading, slow, login, register, verifyRegistration, logout, deleteAccount, updateUser]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  const hydrated = useHydrated();
  if (!ctx) throw new Error("useAuth phải nằm trong <AuthProvider>");
  // Component nằm trong Suspense có thể hydrate SAU khi phiên đăng nhập đã tải xong → nếu hiện ngay trạng thái
  // mới sẽ lệch với HTML của server (hydration mismatch). Giữ "đang tải" cho tới khi chính component đã hydrate.
  return hydrated ? ctx : { ...ctx, user: null, loading: true, slow: false };
}
