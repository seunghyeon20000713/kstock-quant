"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { apiFetch, getApiError } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState(""); const [message, setMessage] = useState(""); const [loading, setLoading] = useState(false);
  async function submit(event: FormEvent) { event.preventDefault(); setLoading(true); setMessage(""); try { const response = await apiFetch("/api/v1/auth/password-reset/request", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email }) }); if (!response.ok) throw new Error(await getApiError(response)); setMessage("입력한 이메일로 재설정 안내를 보냈습니다. 개발 환경에서는 outbox를 확인하세요."); } catch (error) { setMessage(error instanceof Error ? error.message : "요청에 실패했습니다."); } finally { setLoading(false); } }
  return <main className="mx-auto max-w-lg p-8"><h1 className="text-2xl font-bold">비밀번호 재설정</h1><form onSubmit={submit} className="mt-5 space-y-3"><input className="w-full rounded border p-3 text-slate-900" type="email" required placeholder="이메일" value={email} onChange={(e) => setEmail(e.target.value)} /><button className="rounded bg-cyan-400 px-4 py-2 font-bold text-slate-950" disabled={loading}>{loading ? "처리 중..." : "재설정 이메일 요청"}</button></form>{message && <p role="alert" className="mt-4">{message}</p>}<Link className="mt-6 inline-block text-cyan-300 underline" href="/">로그인으로 돌아가기</Link></main>;
}
