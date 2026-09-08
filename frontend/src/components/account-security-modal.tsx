"use client";

import {
  FormEvent,
  MouseEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import { apiFetch, getApiError } from "@/lib/api";

type AccountSecurityModalProps = {
  onLoggedOut: () => void;
};

export function AccountSecurityModal({ onLoggedOut }: AccountSecurityModalProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [passwordConfirmation, setPasswordConfirmation] = useState("");
  const [message, setMessage] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [isLoggingOutAll, setIsLoggingOutAll] = useState(false);
  const settingsButtonRef = useRef<HTMLButtonElement>(null);
  const currentPasswordRef = useRef<HTMLInputElement>(null);

  const closeModal = useCallback(() => {
    if (isSaving || isLoggingOutAll) {
      return;
    }
    setIsOpen(false);
    setMessage("");
    requestAnimationFrame(() => settingsButtonRef.current?.focus());
  }, [isLoggingOutAll, isSaving]);

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    currentPasswordRef.current?.focus();
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        closeModal();
      }
    }

    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [closeModal, isOpen]);

  function closeOnBackdrop(event: MouseEvent<HTMLDivElement>) {
    if (event.target === event.currentTarget) {
      closeModal();
    }
  }

  async function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");

    if (newPassword.length < 8) {
      setMessage("새 비밀번호는 8자 이상이어야 합니다.");
      return;
    }
    if (newPassword !== passwordConfirmation) {
      setMessage("새 비밀번호 확인이 일치하지 않습니다.");
      return;
    }

    setIsSaving(true);
    try {
      const response = await apiFetch("/api/v1/auth/change-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      setCurrentPassword("");
      setNewPassword("");
      setPasswordConfirmation("");
      setMessage("비밀번호가 변경되었습니다. 현재 기기 로그인은 유지됩니다.");
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "비밀번호 변경에 실패했습니다.",
      );
    } finally {
      setIsSaving(false);
    }
  }

  async function logoutAllDevices() {
    setMessage("");
    setIsLoggingOutAll(true);
    try {
      const response = await apiFetch("/api/v1/auth/logout-all", {
        method: "POST",
      });
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }
      setIsOpen(false);
      onLoggedOut();
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "모든 기기 로그아웃에 실패했습니다.",
      );
    } finally {
      setIsLoggingOutAll(false);
    }
  }

  return (
    <>
      <button
        ref={settingsButtonRef}
        type="button"
        onClick={() => {
          setMessage("");
          setIsOpen(true);
        }}
        className="rounded-lg border border-slate-700 px-3 py-2 text-sm font-bold hover:border-cyan-300"
      >
        계정 설정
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
            aria-labelledby="account-security-title"
            className="w-full max-w-sm rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl"
          >
            <div className="flex items-center justify-between gap-4">
              <h2 id="account-security-title" className="text-xl font-bold">
                계정 보안
              </h2>
              <button
                type="button"
                onClick={closeModal}
                disabled={isSaving || isLoggingOutAll}
                aria-label="계정 설정 모달 닫기"
                className="text-xl text-slate-400 hover:text-slate-100 disabled:opacity-50"
              >
                ×
              </button>
            </div>

            <form onSubmit={changePassword} className="mt-5 space-y-3">
              <h3 className="font-bold">비밀번호 변경</h3>
              <input
                ref={currentPasswordRef}
                type="password"
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
                placeholder="현재 비밀번호"
                autoComplete="current-password"
                required
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              />
              <input
                type="password"
                value={newPassword}
                onChange={(event) => setNewPassword(event.target.value)}
                placeholder="새 비밀번호 (8자 이상)"
                autoComplete="new-password"
                maxLength={128}
                required
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              />
              <input
                type="password"
                value={passwordConfirmation}
                onChange={(event) => setPasswordConfirmation(event.target.value)}
                placeholder="새 비밀번호 확인"
                autoComplete="new-password"
                maxLength={128}
                required
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                disabled={isSaving || isLoggingOutAll}
                className="w-full rounded-lg bg-cyan-400 px-4 py-2 font-bold text-slate-950 disabled:opacity-50"
              >
                {isSaving ? "변경 처리 중..." : "비밀번호 변경"}
              </button>
            </form>

            <div className="mt-6 border-t border-slate-700 pt-5">
              <h3 className="font-bold">모든 기기 로그아웃</h3>
              <p className="mt-1 text-sm text-slate-400">
                현재 기기를 포함한 모든 로그인 세션이 즉시 종료됩니다.
              </p>
              <button
                type="button"
                onClick={logoutAllDevices}
                disabled={isSaving || isLoggingOutAll}
                className="mt-3 w-full rounded-lg border border-rose-400/60 px-4 py-2 font-bold text-rose-200 hover:bg-rose-400/10 disabled:opacity-50"
              >
                {isLoggingOutAll ? "로그아웃 처리 중..." : "모든 기기에서 로그아웃"}
              </button>
            </div>

            {message && (
              <p className="mt-4 text-sm text-amber-200" role="alert">
                {message}
              </p>
            )}
          </section>
        </div>
      )}
    </>
  );
}
