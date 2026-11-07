"use client";

import { Trash2, type LucideIcon } from "lucide-react";
import { useState } from "react";

import { Button, focusRing } from "@/components/ui";

/** Thao tác không hoàn tác được: bấm lần 1 hiện xác nhận ngay tại chỗ (Xác nhận / Huỷ). */
export function ConfirmButton({ label, confirmLabel, question, onConfirm, icon = Trash2, compact = false }: {
  label: string; confirmLabel: string; question: string; onConfirm: () => Promise<void> | void;
  icon?: LucideIcon; compact?: boolean;
}) {
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const Icon = icon;

  if (!asking) {
    return compact ? (
      <button type="button" aria-label={label} onClick={() => setAsking(true)}
        className={`flex h-11 w-11 items-center justify-center rounded-xl text-slate-500 hover:bg-danger-50 hover:text-danger-700 ${focusRing}`}>
        <Icon className="h-4 w-4" aria-hidden />
      </button>
    ) : (
      <Button variant="secondary" icon={Icon} onClick={() => setAsking(true)}
        className="hover:border-danger-200 hover:bg-danger-50 hover:text-danger-700">{label}</Button>
    );
  }
  return (
    <div role="alertdialog" aria-label={question} className="flex flex-wrap items-center gap-2 rounded-xl bg-danger-50 p-2 ring-1 ring-danger-200">
      <span className="px-1 text-sm font-medium text-danger-700">{question}</span>
      <button type="button" autoFocus disabled={busy}
        onClick={async () => { setBusy(true); try { await onConfirm(); } finally { setBusy(false); setAsking(false); } }}
        className={`min-h-10 rounded-lg bg-danger-600 px-3 text-sm font-semibold text-white hover:bg-danger-700 disabled:opacity-60 ${focusRing}`}>
        {busy ? "Đang xoá…" : confirmLabel}
      </button>
      <button type="button" onClick={() => setAsking(false)}
        className={`min-h-10 rounded-lg px-3 text-sm font-medium text-slate-700 hover:bg-white ${focusRing}`}>Huỷ</button>
    </div>
  );
}
