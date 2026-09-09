"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { apiFetch, getApiError } from "@/lib/api";

export default function VerifyEmailPage() {
  const [message, setMessage] = useState(() => typeof window === "undefined" || new URLSearchParams(window.location.search).get("token") ? "이메일 인증을 처리 중입니다." : "인증 링크가 올바르지 않습니다.");
  const [succeeded, setSucceeded] = useState(false);
  const hasSubmitted = useRef(false);
  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get("token");
    // Next development Strict Mode replays effects. This must remain a single
    // request because the verification token is intentionally one-time use.
    if (!token || hasSubmitted.current) return;
    hasSubmitted.current = true;
    apiFetch("/api/v1/auth/verify-email", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }) })
      .then(async (response) => { if (!response.ok) throw new Error(await getApiError(response)); setSucceeded(true); setMessage("이메일 인증이 완료되었습니다."); })
      .catch((error) => setMessage(error instanceof Error ? error.message : "인증에 실패했습니다."));
  }, []);
  return <main className="mx-auto max-w-lg p-8"><h1 className="text-2xl font-bold">이메일 인증</h1><p role={succeeded ? "status" : "alert"} className="mt-4">{message}</p><Link className="mt-6 inline-block text-cyan-300 underline" href="/">대시보드로 돌아가기</Link></main>;
}
