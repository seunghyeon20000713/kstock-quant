"use client";

import { FormEvent, useState } from "react";

import { apiFetch, getApiError } from "@/lib/api";

export type AuthUser = {
  id: number;
  email: string;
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
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setMessage("");

    try {
      const response = await apiFetch(`/api/v1/auth/${mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });

      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      if (mode === "register") {
        setMode("login");
        setPassword("");
        setMessage("가입되었습니다. 로그인해 주세요.");
        return;
      }

      const data = await response.json();
      onAuthenticated(data.user);
      setPassword("");
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "인증 요청에 실패했습니다.",
      );
    } finally {
      setIsSubmitting(false);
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

  if (isLoading) {
    return <p className="text-sm text-slate-400">로그인 상태 확인 중...</p>;
  }

  if (user) {
    return (
      <div className="flex items-center gap-3 text-right">
        <p className="text-sm text-slate-300">{user.email}</p>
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
    <form onSubmit={submit} className="flex flex-wrap items-center justify-end gap-2">
      <input
        type="email"
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        placeholder="이메일"
        autoComplete="email"
        required
        className="w-36 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
      />
      <input
        type="password"
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        placeholder="비밀번호"
        autoComplete={mode === "login" ? "current-password" : "new-password"}
        minLength={8}
        maxLength={128}
        required
        className="w-32 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
      />
      <button
        type="submit"
        disabled={isSubmitting}
        className="rounded-lg bg-cyan-400 px-3 py-2 text-sm font-bold text-slate-950 disabled:opacity-50"
      >
        {isSubmitting ? "처리 중" : mode === "login" ? "로그인" : "가입"}
      </button>
      <button
        type="button"
        onClick={() => {
          setMode(mode === "login" ? "register" : "login");
          setMessage("");
        }}
        className="text-sm text-cyan-300 hover:text-cyan-200"
      >
        {mode === "login" ? "회원가입" : "로그인으로"}
      </button>
      {message && <p className="basis-full text-right text-sm text-rose-300">{message}</p>}
    </form>
  );
}
