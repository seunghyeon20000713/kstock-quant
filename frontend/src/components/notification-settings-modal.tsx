"use client";

import { MouseEvent, useCallback, useEffect, useRef, useState } from "react";

import { type AuthUser } from "@/components/auth-panel";
import { apiFetch, getApiError } from "@/lib/api";

export type NotificationSettings = {
  rank_change_threshold: number;
  score_change_threshold: number;
  notify_rank_up: boolean;
  notify_rank_down: boolean;
  notify_score_up: boolean;
  notify_score_down: boolean;
};

const DEFAULT_SETTINGS: NotificationSettings = {
  rank_change_threshold: 5,
  score_change_threshold: 10,
  notify_rank_up: true,
  notify_rank_down: true,
  notify_score_up: true,
  notify_score_down: true,
};

export function NotificationSettingsModal({ user }: { user: AuthUser | null }) {
  const [isOpen, setIsOpen] = useState(false);
  const [settings, setSettings] = useState<NotificationSettings>(DEFAULT_SETTINGS);
  const [message, setMessage] = useState("");
  const [isSuccess, setIsSuccess] = useState(false);
  const [isLoadingSettings, setIsLoadingSettings] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const openButtonRef = useRef<HTMLButtonElement>(null);
  const rankInputRef = useRef<HTMLInputElement>(null);

  const closeModal = useCallback(() => {
    if (isSaving) return;
    setIsOpen(false);
    setMessage("");
    requestAnimationFrame(() => openButtonRef.current?.focus());
  }, [isSaving]);

  useEffect(() => {
    if (!isOpen) return;
    rankInputRef.current?.focus();
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") closeModal();
    }
    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [closeModal, isOpen]);

  async function openModal() {
    setSettings(DEFAULT_SETTINGS);
    setMessage("");
    setIsSuccess(false);
    setIsOpen(true);
    if (!user) return;
    setIsLoadingSettings(true);
    try {
      const response = await apiFetch("/api/v1/users/me/notifications/settings");
      if (!response.ok) throw new Error(await getApiError(response));
      setSettings(await response.json());
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "알림 설정을 불러오지 못했습니다.");
    } finally {
      setIsLoadingSettings(false);
    }
  }

  function updateThreshold(
    key: "rank_change_threshold" | "score_change_threshold",
    value: string,
  ) {
    const [min, max] = key === "rank_change_threshold" ? [1, 20] : [1, 50];
    const parsed = Number(value);
    setSettings((current) => ({
      ...current,
      [key]: Number.isFinite(parsed) ? Math.min(max, Math.max(min, parsed)) : min,
    }));
  }

  async function saveSettings() {
    if (!user) {
      setIsSuccess(false);
      setMessage("알림 설정 저장은 로그인 후 사용할 수 있습니다.");
      return;
    }
    setIsSaving(true);
    setMessage("");
    setIsSuccess(false);
    try {
      const response = await apiFetch("/api/v1/users/me/notifications/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings),
      });
      if (!response.ok) throw new Error(await getApiError(response));
      setSettings(await response.json());
      setIsSuccess(true);
      setMessage("알림 설정을 저장했습니다.");
    } catch (error) {
      setIsSuccess(false);
      setMessage(error instanceof Error ? error.message : "알림 설정을 저장하지 못했습니다.");
    } finally {
      setIsSaving(false);
    }
  }

  function closeOnBackdrop(event: MouseEvent<HTMLDivElement>) {
    if (event.target === event.currentTarget) closeModal();
  }

  const thresholds = [
    ["rank_change_threshold", "순위 변화 기준", 1, 20, "계단"],
    ["score_change_threshold", "총점 변화 기준", 1, 50, "점"],
  ] as const;
  const toggles = [
    ["notify_rank_up", "순위 상승 알림"],
    ["notify_rank_down", "순위 하락 알림"],
    ["notify_score_up", "총점 상승 알림"],
    ["notify_score_down", "총점 하락 알림"],
  ] as const;

  return (
    <>
      <button ref={openButtonRef} type="button" onClick={() => void openModal()} className="rounded-lg border border-violet-400/60 px-3 py-2 text-sm font-bold text-violet-200 transition hover:bg-violet-400/10">
        알림 설정
      </button>
      {isOpen && (
        <div role="presentation" onClick={closeOnBackdrop} className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4">
          <section role="dialog" aria-modal="true" aria-labelledby="notification-settings-title" className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl">
            <div className="flex items-center justify-between gap-4">
              <h2 id="notification-settings-title" className="text-xl font-bold">관심 종목 알림 설정</h2>
              <button type="button" onClick={closeModal} disabled={isSaving} aria-label="알림 설정 모달 닫기" className="text-xl text-slate-400 hover:text-slate-100 disabled:opacity-50">×</button>
            </div>
            <p className="mt-2 text-sm text-slate-400">성공 랭킹 수집 뒤 관심 종목의 이전 순위·총점과 비교합니다.</p>
            {isLoadingSettings ? <p className="mt-6 text-sm text-slate-400">설정을 불러오는 중...</p> : (
              <div className="mt-5 space-y-5">
                {thresholds.map(([key, label, min, max, unit], index) => (
                  <label key={key} className="block">
                    <span className="flex justify-between text-sm font-bold"><span>{label}</span><span>{settings[key]}{unit}</span></span>
                    <div className="mt-2 flex items-center gap-3">
                      <input ref={index === 0 ? rankInputRef : undefined} type="range" min={min} max={max} value={settings[key]} onChange={(event) => updateThreshold(key, event.target.value)} className="w-full accent-violet-400" />
                      <input type="number" min={min} max={max} value={settings[key]} onChange={(event) => updateThreshold(key, event.target.value)} aria-label={label} className="w-20 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-right text-sm" />
                    </div>
                  </label>
                ))}
                <fieldset className="space-y-3 rounded-xl border border-slate-800 bg-slate-950/40 p-4">
                  <legend className="px-1 text-sm font-bold">알림 종류</legend>
                  {toggles.map(([key, label]) => (
                    <label key={key} className="flex cursor-pointer items-center justify-between gap-3 text-sm">
                      <span>{label}</span>
                      <input type="checkbox" checked={settings[key]} onChange={(event) => setSettings((current) => ({ ...current, [key]: event.target.checked }))} className="h-4 w-4 accent-violet-400" />
                    </label>
                  ))}
                </fieldset>
              </div>
            )}
            {!user && <p className="mt-4 text-sm text-amber-200">기본 기준은 순위 5계단·총점 10점이며, 로그인 후 사용자별로 저장할 수 있습니다.</p>}
            {message && <p className={`mt-4 text-sm ${isSuccess ? "text-emerald-300" : "text-rose-300"}`}>{message}</p>}
            <div className="mt-6 flex justify-end gap-3">
              <button type="button" onClick={closeModal} disabled={isSaving} className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-bold disabled:opacity-50">닫기</button>
              <button type="button" onClick={() => void saveSettings()} disabled={!user || isLoadingSettings || isSaving} className="rounded-lg bg-violet-400 px-4 py-2 text-sm font-bold text-slate-950 disabled:opacity-50">{isSaving ? "저장 중..." : "저장"}</button>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
