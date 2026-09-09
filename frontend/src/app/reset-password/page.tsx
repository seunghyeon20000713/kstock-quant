"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { apiFetch, getApiError } from "@/lib/api";

export default function ResetPasswordPage() {
  const [password, setPassword] = useState(""); const [confirmation, setConfirmation] = useState(""); const [message, setMessage] = useState(""); const [loading, setLoading] = useState(false);
  async function submit(event: FormEvent) { event.preventDefault(); if (password.length < 8) { setMessage("비밀번호는 8자 이상이어야 합니다."); return; } if (password !== confirmation) { setMessage("비밀번호 확인이 일치하지 않습니다."); return; } const token = new URLSearchParams(window.location.search).get("token"); if (!token) { setMessage("재설정 링크가 올바르지 않습니다."); return; } setLoading(true); try { const response = await apiFetch("/api/v1/auth/password-reset/confirm", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token, new_password: password }) }); if (!response.ok) throw new Error(await getApiError(response)); setMessage("비밀번호가 재설정되었습니다. 새 비밀번호로 로그인하세요."); } catch (error) { setMessage(error instanceof Error ? error.message : "재설정에 실패했습니다."); } finally { setLoading(false); } }
  return <main className="mx-auto max-w-lg p-8"><h1 className="text-2xl font-bold">새 비밀번호 설정</h1><form onSubmit={submit} className="mt-5 space-y-3"><input className="w-full rounded border p-3 text-slate-900" type="password" placeholder="새 비밀번호 (8자 이상)" value={password} onChange={(e) => setPassword(e.target.value)} /><input className="w-full rounded border p-3 text-slate-900" type="password" placeholder="새 비밀번호 확인" value={confirmation} onChange={(e) => setConfirmation(e.target.value)} /><button className="rounded bg-cyan-400 px-4 py-2 font-bold text-slate-950" disabled={loading}>{loading ? "처리 중..." : "비밀번호 재설정"}</button></form>{message && <p role="alert" className="mt-4">{message}</p>}<Link className="mt-6 inline-block text-cyan-300 underline" href="/">로그인으로 돌아가기</Link></main>;
}
