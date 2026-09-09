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
import { AccountSecurityModal } from "@/components/account-security-modal";
import Link from "next/link";

export type AuthUser = {
  id: number;
  email: string;
  email_verified: boolean;
};

type AuthPanelProps = {
  user: AuthUser | null;
  isLoading: boolean;
  onAuthenticated: (user: AuthUser) => void;
  onLoggedOut: () => void;
};

export function AuthPanel({
  user,
  isLoading,
  onAuthenticated,
  onLoggedOut,
}: AuthPanelProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [isRegisterOpen, setIsRegisterOpen] = useState(false);
  const [isLoginOpen, setIsLoginOpen] = useState(false);
  const [registerEmail, setRegisterEmail] = useState("");
  const [registerPassword, setRegisterPassword] = useState("");
  const [passwordConfirmation, setPasswordConfirmation] = useState("");
  const [registerMessage, setRegisterMessage] = useState("");
  const [isRegistering, setIsRegistering] = useState(false);
  const registerButtonRef = useRef<HTMLButtonElement>(null);
  const registerEmailRef = useRef<HTMLInputElement>(null);

  const closeRegisterModal = useCallback(() => {
    if (isRegistering) {
      return;
    }
    setIsRegisterOpen(false);
    setRegisterMessage("");
    setPasswordConfirmation("");
    requestAnimationFrame(() => registerButtonRef.current?.focus());
  }, [isRegistering]);

  useEffect(() => {
    if (!isRegisterOpen) {
      return;
    }

    registerEmailRef.current?.focus();
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        closeRegisterModal();
      }
    }

    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [isRegisterOpen, closeRegisterModal]);

  function openRegisterModal() {
    setRegisterMessage("");
    setIsRegisterOpen(true);
  }

  function closeOnBackdrop(event: MouseEvent<HTMLDivElement>) {
    if (event.target === event.currentTarget) {
      closeRegisterModal();
    }
  }

  async function submitLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setMessage("");

    try {
      const response = await apiFetch("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      const data = await response.json();
      onAuthenticated(data.user);
      setPassword("");
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "로그인 요청에 실패했습니다.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  async function submitRegistration(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRegisterMessage("");

    if (registerPassword.length < 8) {
      setRegisterMessage("비밀번호는 8자 이상이어야 합니다.");
      return;
    }
    if (registerPassword !== passwordConfirmation) {
      setRegisterMessage("비밀번호 확인이 일치하지 않습니다.");
      return;
    }

    setIsRegistering(true);
    try {
      const registerResponse = await apiFetch("/api/v1/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: registerEmail, password: registerPassword }),
      });
      if (!registerResponse.ok) {
        throw new Error(await getApiError(registerResponse));
      }

      // Registration does not issue a token, so immediately use the existing
      // login flow to establish the HttpOnly authentication cookie.
      const loginResponse = await apiFetch("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: registerEmail, password: registerPassword }),
      });
      if (!loginResponse.ok) {
        throw new Error(await getApiError(loginResponse));
      }

      const data = await loginResponse.json();
      onAuthenticated(data.user);
      setIsRegisterOpen(false);
      setRegisterEmail("");
      setRegisterPassword("");
      setPasswordConfirmation("");
      requestAnimationFrame(() => registerButtonRef.current?.focus());
    } catch (error) {
      setRegisterMessage(
        error instanceof Error ? error.message : "회원가입 요청에 실패했습니다.",
      );
    } finally {
      setIsRegistering(false);
    }
  }

  async function logout() {
    setIsSubmitting(true);
    setMessage("");

    try {
      const response = await apiFetch("/api/v1/auth/logout", {
        method: "POST",
      });
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }
      onLoggedOut();
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "로그아웃에 실패했습니다.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  async function resendVerification() {
    setMessage("");
    try {
      const response = await apiFetch("/api/v1/auth/verify-email/resend", { method: "POST" });
      if (!response.ok) throw new Error(await getApiError(response));
      setMessage("인증 이메일을 다시 준비했습니다. 개발 환경에서는 outbox를 확인하세요.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "인증 이메일 요청에 실패했습니다.");
    }
  }

  if (isLoading) {
    return <p className="text-sm text-slate-400">로그인 상태 확인 중...</p>;
  }

  if (user) {
    return (
      <div className="flex flex-wrap items-center justify-end gap-3 text-right">
        <div><p className="text-sm text-slate-300">{user.email}</p>{!user.email_verified && <button type="button" onClick={resendVerification} className="text-xs text-amber-200 underline">이메일 인증 필요 · 재발송</button>}</div>
        <AccountSecurityModal onLoggedOut={onLoggedOut} />
        <button
          type="button"
          onClick={logout}
          disabled={isSubmitting}
          className="rounded-lg border border-slate-700 px-3 py-2 text-sm font-bold hover:border-cyan-300 disabled:opacity-50"
        >
          로그아웃
        </button>
        {message && <p className="text-sm text-rose-300">{message}</p>}
      </div>
    );
  }

  return (
    <>
      <div className="flex flex-wrap items-center justify-end gap-2">
        <button type="button" onClick={() => setIsLoginOpen(true)} className="rounded-lg bg-cyan-400 px-4 py-2 text-sm font-bold text-slate-950">로그인</button>
        <button
          ref={registerButtonRef}
          type="button"
          onClick={openRegisterModal}
          className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-bold"
        >회원가입</button>
        <Link href="/forgot-password" className="text-sm text-slate-400 underline">비밀번호 찾기</Link>
        {message && <p className="basis-full text-right text-sm text-rose-300">{message}</p>}
      </div>

      {isLoginOpen && <div role="presentation" onClick={(event) => { if (event.target === event.currentTarget) setIsLoginOpen(false); }} className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4"><section role="dialog" aria-modal="true" aria-labelledby="login-title" className="w-full max-w-sm rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl"><div className="flex items-center justify-between"><h2 id="login-title" className="text-xl font-bold">로그인</h2><button type="button" onClick={() => setIsLoginOpen(false)} aria-label="로그인 모달 닫기">×</button></div><form onSubmit={async (event) => { await submitLogin(event); setIsLoginOpen(false); }} className="mt-5 space-y-3">
        <input
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          placeholder="이메일"
          autoComplete="email"
          required
          className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
        />
        <input
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="비밀번호"
          autoComplete="current-password"
          minLength={8}
          maxLength={128}
          required
          className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-lg bg-cyan-400 px-3 py-2 text-sm font-bold text-slate-950 disabled:opacity-50"
        >
          {isSubmitting ? "처리 중" : "로그인"}
        </button>
        {message && <p className="text-sm text-rose-300">{message}</p>}
      </form></section></div>}

      {isRegisterOpen && (
        <div
          role="presentation"
          onClick={closeOnBackdrop}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4"
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="register-title"
            className="w-full max-w-sm rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl"
          >
            <div className="flex items-center justify-between gap-4">
              <h2 id="register-title" className="text-xl font-bold text-slate-100">
                회원가입
              </h2>
              <button
                type="button"
                onClick={closeRegisterModal}
                disabled={isRegistering}
                aria-label="회원가입 모달 닫기"
                className="text-xl text-slate-400 hover:text-slate-100 disabled:opacity-50"
              >
                ×
              </button>
            </div>

            <form onSubmit={submitRegistration} className="mt-5 space-y-4">
              <input
                ref={registerEmailRef}
                type="email"
                value={registerEmail}
                onChange={(event) => setRegisterEmail(event.target.value)}
                placeholder="이메일"
                autoComplete="email"
                required
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              />
              <input
                type="password"
                value={registerPassword}
                onChange={(event) => setRegisterPassword(event.target.value)}
                placeholder="비밀번호 (8자 이상)"
                autoComplete="new-password"
                maxLength={128}
                required
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              />
              <input
                type="password"
                value={passwordConfirmation}
                onChange={(event) => setPasswordConfirmation(event.target.value)}
                placeholder="비밀번호 확인"
                autoComplete="new-password"
                maxLength={128}
                required
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              />
              {registerMessage && (
                <p className="text-sm text-rose-300" role="alert">
                  {registerMessage}
                </p>
              )}
              <button
                type="submit"
                disabled={isRegistering}
                className="w-full rounded-lg bg-cyan-400 px-4 py-2 font-bold text-slate-950 disabled:opacity-50"
              >
                {isRegistering ? "가입 처리 중..." : "가입하기"}
              </button>
            </form>
          </section>
        </div>
      )}
    </>
  );
}
