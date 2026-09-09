"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { apiFetch, getApiError } from "@/lib/api";

type Ranking = { company: string; stock_code: string; rank: number; total_score: number; score_grade: string; quality_score: number | null; value_score: number | null; momentum_component: number | null; roe: number | null; per: number | null; pbr: number | null; momentum_score: number | null; strongest_factor: string | null; weakest_factor: string | null; risk_warnings: string[] };
const fields: Array<[string, keyof Ranking]> = [["현재 순위", "rank"], ["총점", "total_score"], ["등급", "score_grade"], ["품질 점수", "quality_score"], ["가치 점수", "value_score"], ["모멘텀 점수", "momentum_component"], ["ROE", "roe"], ["PER", "per"], ["PBR", "pbr"], ["6개월 모멘텀", "momentum_score"], ["상대 강점", "strongest_factor"], ["상대 약점", "weakest_factor"]];

export default function ComparePage() {
  const [rankings, setRankings] = useState<Ranking[]>([]); const [error, setError] = useState(""); const [loading, setLoading] = useState(true);
  const codes = typeof window === "undefined" ? [] : (new URLSearchParams(window.location.search).get("codes") ?? "").split(",").filter(Boolean);
  const load = useCallback(async () => { setLoading(true); setError(""); try { const response = await apiFetch("/api/v1/rankings"); if (!response.ok) throw new Error(await getApiError(response)); setRankings((await response.json()).rankings ?? []); } catch (e) { setError(e instanceof Error ? e.message : "비교 데이터를 불러오지 못했습니다."); } finally { setLoading(false); } }, []);
  useEffect(() => { const timer = window.setTimeout(() => void load(), 0); return () => window.clearTimeout(timer); }, [load]);
  const selected = codes.length === 2 ? codes.map((code) => rankings.find((item) => item.stock_code === code)).filter(Boolean) as Ranking[] : [];
  if (loading) return <main className="min-h-screen p-8"><p>비교 데이터를 불러오는 중...</p></main>;
  if (error) return <main className="min-h-screen p-8"><h1 className="text-2xl font-bold">종목 비교</h1><p role="alert" className="mt-4">{error}</p><button onClick={() => void load()} className="mt-4 rounded bg-cyan-400 px-4 py-2 font-bold text-slate-950">다시 시도</button></main>;
  if (selected.length !== 2) return <main className="min-h-screen p-8"><h1 className="text-2xl font-bold">종목 비교</h1><p className="mt-4">비교할 최신 랭킹 종목 2개를 선택해 주세요.</p><Link href="/" className="mt-6 inline-block text-cyan-300 underline">랭킹으로 돌아가기</Link></main>;
  return <main className="min-h-screen px-6 py-10"><div className="mx-auto max-w-5xl"><div className="flex flex-wrap items-center justify-between gap-3"><div><p className="text-sm font-bold text-cyan-300">상대 분석</p><h1 className="text-3xl font-bold">2종목 비교</h1></div><Link href="/" className="text-cyan-300 underline">랭킹에서 다시 선택</Link></div><p className="mt-4 rounded-lg border border-slate-700 p-3 text-sm text-slate-400">현재 분석 유니버스 내 상대 비교이며 투자 추천이 아닙니다.</p><div className="mt-6 grid gap-4 md:grid-cols-2">{selected.map((item) => <article key={item.stock_code} className="rounded-2xl border border-slate-800 bg-slate-900 p-6"><Link href={`/stocks/${item.stock_code}`} className="text-xl font-bold hover:text-cyan-300">{item.company}</Link><p className="mt-1 text-sm text-slate-400">{item.stock_code}</p><dl className="mt-5 divide-y divide-slate-800">{fields.map(([label, key]) => <div key={label} className="flex justify-between gap-4 py-3 text-sm"><dt className="text-slate-400">{label}</dt><dd className="font-bold">{String(item[key] ?? "-")}</dd></div>)}</dl><div className="mt-5"><p className="text-sm font-bold">위험 신호</p><p className="mt-2 text-sm text-amber-200">{item.risk_warnings.length ? item.risk_warnings.join(" · ") : "없음"}</p></div></article>)}</div></div></main>;
}
