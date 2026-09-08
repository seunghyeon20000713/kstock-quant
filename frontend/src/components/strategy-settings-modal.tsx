"use client";

import {
  MouseEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import { type AuthUser } from "@/components/auth-panel";
import { apiFetch, getApiError } from "@/lib/api";

export type RankingStrategy = {
  quality_weight: number;
  value_weight: number;
  momentum_weight: number;
};

type StrategySettingsModalProps = {
  user: AuthUser | null;
  strategy: RankingStrategy;
  onSaved: (strategy: RankingStrategy) => void;
};

type PercentageDraft = {
  quality: number;
  value: number;
  momentum: number;
};

function toDraft(strategy: RankingStrategy): PercentageDraft {
  const quality = Number((strategy.quality_weight * 100).toFixed(1));
  const value = Number((strategy.value_weight * 100).toFixed(1));
  return {
    quality,
    value,
    momentum: Number((100 - quality - value).toFixed(1)),
  };
}

export function StrategySettingsModal({
  user,
  strategy,
  onSaved,
}: StrategySettingsModalProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [draft, setDraft] = useState<PercentageDraft>(() => toDraft(strategy));
  const [message, setMessage] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const openButtonRef = useRef<HTMLButtonElement>(null);
  const qualityInputRef = useRef<HTMLInputElement>(null);
  const total = Number((draft.quality + draft.value + draft.momentum).toFixed(1));
  const isValidTotal = Math.abs(total - 100) < 0.01;

  const closeModal = useCallback(() => {
    if (isSaving) {
      return;
    }
    setIsOpen(false);
    setMessage("");
    requestAnimationFrame(() => openButtonRef.current?.focus());
  }, [isSaving]);

  useEffect(() => {
    if (!isOpen) {
      return;
    }
    qualityInputRef.current?.focus();
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        closeModal();
      }
    }
    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [isOpen, closeModal]);

  function openModal() {
    setDraft(toDraft(strategy));
    setMessage("");
    setIsOpen(true);
  }

  function updateDraft(key: keyof PercentageDraft, value: string) {
    const parsed = Number(value);
    setDraft((current) => ({
      ...current,
      [key]: Number.isFinite(parsed) ? Math.min(Math.max(parsed, 0), 100) : 0,
    }));
  }

  async function saveStrategy() {
    if (!user) {
      setMessage("전략 저장은 로그인 후 사용할 수 있습니다.");
      return;
    }
    if (!isValidTotal) {
      setMessage("품질·가치·모멘텀 비중의 합계가 100%가 되도록 조정해 주세요.");
      return;
    }

    setIsSaving(true);
    setMessage("");
    try {
      const response = await apiFetch("/api/v1/users/me/strategy/", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          quality_weight: draft.quality / 100,
          value_weight: draft.value / 100,
          momentum_weight: draft.momentum / 100,
        }),
      });
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }
      onSaved(await response.json());
      setIsOpen(false);
      requestAnimationFrame(() => openButtonRef.current?.focus());
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "전략 설정을 저장하지 못했습니다.",
      );
    } finally {
      setIsSaving(false);
    }
  }

  function closeOnBackdrop(event: MouseEvent<HTMLDivElement>) {
    if (event.target === event.currentTarget) {
      closeModal();
    }
  }

  return (
    <>
      <button
        ref={openButtonRef}
        type="button"
        onClick={openModal}
        className="rounded-lg border border-violet-400/60 px-3 py-2 text-sm font-bold text-violet-200 transition hover:bg-violet-400/10"
      >
        전략 설정
      </button>

      {isOpen && (
        <div
          role="presentation"
          onClick={closeOnBackdrop}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4"
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="strategy-settings-title"
            className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl"
          >
            <div className="flex items-center justify-between gap-4">
              <h2 id="strategy-settings-title" className="text-xl font-bold">
                랭킹 전략 설정
              </h2>
              <button
                type="button"
                onClick={closeModal}
                disabled={isSaving}
                aria-label="전략 설정 모달 닫기"
                className="text-xl text-slate-400 hover:text-slate-100 disabled:opacity-50"
              >
                ×
              </button>
            </div>
            <p className="mt-2 text-sm text-slate-400">
              품질·가치·모멘텀 점수의 가중 평균으로 현재 화면 정렬만 개인화합니다.
            </p>

            <div className="mt-5 space-y-4">
              {([
                ["quality", "품질"],
                ["value", "가치"],
                ["momentum", "모멘텀"],
              ] as const).map(([key, label], index) => (
                <label key={key} className="block">
                  <span className="flex justify-between text-sm font-bold">
                    <span>{label}</span>
                    <span>{draft[key].toFixed(1)}%</span>
                  </span>
                  <div className="mt-2 flex items-center gap-3">
                    <input
                      ref={index === 0 ? qualityInputRef : undefined}
                      type="range"
                      min="0"
                      max="100"
                      step="0.1"
                      value={draft[key]}
                      onChange={(event) => updateDraft(key, event.target.value)}
                      className="w-full accent-violet-400"
                    />
                    <input
                      type="number"
                      min="0"
                      max="100"
                      step="0.1"
                      value={draft[key]}
                      onChange={(event) => updateDraft(key, event.target.value)}
                      aria-label={`${label} 비중`}
                      className="w-20 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-right text-sm"
                    />
                  </div>
                </label>
              ))}
            </div>

            <p className={`mt-5 text-sm font-bold ${isValidTotal ? "text-emerald-300" : "text-rose-300"}`}>
              합계 {total.toFixed(1)}% {isValidTotal ? "(저장 가능)" : "(100%가 되어야 합니다)"}
            </p>
            {!user && (
              <p className="mt-3 text-sm text-amber-200">
                로그인하지 않은 상태에서는 기본 전략(각 1/3)만 볼 수 있으며 저장할 수 없습니다.
              </p>
            )}
            {message && <p className="mt-3 text-sm text-rose-300">{message}</p>}

            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={closeModal}
                disabled={isSaving}
                className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-bold disabled:opacity-50"
              >
                취소
              </button>
              <button
                type="button"
                onClick={() => void saveStrategy()}
                disabled={!user || !isValidTotal || isSaving}
                className="rounded-lg bg-violet-400 px-4 py-2 text-sm font-bold text-slate-950 disabled:opacity-50"
              >
                {isSaving ? "저장 중..." : "저장"}
              </button>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
