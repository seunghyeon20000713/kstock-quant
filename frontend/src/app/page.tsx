"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

type Disclosure = {
  company: string;
  stock_code: string | null;
  report_name: string;
  received_at: string;
};

type Ranking = {
  company: string;
  stock_code: string;
  roe: number | null;
  per: number | null;
  pbr: number | null;
  momentum_score: number | null;
  quality_score: number | null;
  value_score: number | null;
  momentum_component: number | null;
  total_score: number;
};

const API_BASE_URL = "http://localhost:8001";

export default function Home() {
  const [rankings, setRankings] = useState<Ranking[]>([]);
  const [disclosures, setDisclosures] = useState<Disclosure[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showAllRankings, setShowAllRankings] = useState(false);


  useEffect(() => {
    async function loadDashboard() {
      try {
        const [rankingResponse, disclosureResponse] = await Promise.all([
          fetch(`${API_BASE_URL}/api/v1/rankings`),
          fetch(`${API_BASE_URL}/api/v1/disclosures/stored`),
        ]);

        const rankingData = await rankingResponse.json();
        const disclosureData = await disclosureResponse.json();

        setRankings(rankingData.rankings ?? []);
        setDisclosures(disclosureData.disclosures ?? []);
      } finally {
        setIsLoading(false);
      }
    }

    loadDashboard();
  }, []);
const visibleRankings = showAllRankings
  ? rankings
  : rankings.slice(0, 10);

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-12 text-slate-100">
      <div className="mx-auto max-w-6xl">
        <header className="mb-10 flex items-start justify-between">
          <div>
            <p className="mb-2 text-sm font-bold tracking-[0.2em] text-cyan-400">
              K-STOCK QUANT
            </p>
            <h1 className="text-4xl font-bold">국내주식 퀀트 대시보드</h1>
          </div>
          <span className="rounded-full border border-cyan-400/40 px-4 py-2 text-sm text-cyan-300">
            OpenDART 자동 수집 중
          </span>
        </header>

        <section className="mb-10 grid gap-4 md:grid-cols-3">
          <article className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
            <p className="text-slate-400">랭킹 산출 종목</p>
            <p className="mt-2 text-4xl font-bold">{rankings.length}</p>
            <p className="mt-2 text-sm text-cyan-400">실제 지표 기반</p>
          </article>

          <article className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
            <p className="text-slate-400">현재 전략</p>
            <p className="mt-2 text-3xl font-bold">가치 + 수익성 + 모멘텀</p>
            <p className="mt-2 text-sm text-cyan-400">ROE · PER · PBR · 6개월 모멘텀 </p>
          </article>

          <article className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
            <p className="text-slate-400">최근 공시</p>
            <p className="mt-2 text-4xl font-bold">{disclosures.length}</p>
            <p className="mt-2 text-sm text-cyan-400">OpenDART 15분 자동 수집</p>
          </article>
        </section>

        <section className="mb-10 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900">
          <div className="border-b border-slate-800 p-6">
            <h2 className="text-2xl font-bold">오늘의 퀀트 랭킹</h2>
            <p className="mt-2 text-slate-400">
              DB에 저장된 최신 재무지표를 비교해 계산합니다.
            </p>
          </div>

          {isLoading ? (
            <p className="p-6 text-slate-400">랭킹 데이터를 불러오는 중...</p>
          ) : rankings.length === 0 ? (
            <p className="p-6 text-slate-400">
              아직 랭킹을 계산할 재무지표가 없습니다.
            </p>
          ) : (
            visibleRankings.map((ranking, index) => (
              <div
                key={ranking.company}
                className="flex items-center justify-between border-b border-slate-800 p-6 last:border-b-0"
              >
                <div className="flex items-center gap-6">
                  <span className="text-2xl font-bold text-cyan-400">
                    {index + 1}
                  </span>
                  <div>
                    <Link
  href={`/stocks/${ranking.stock_code}`}
  className="text-lg font-bold transition hover:text-cyan-300"
>
  {ranking.company}
</Link>
                    <p className="mt-1 text-sm text-slate-400">
  ROE {ranking.roe ?? "-"} · PER {ranking.per ?? "-"} · PBR{" "}
  {ranking.pbr ?? "-"} · 6개월 모멘텀{" "}
  {ranking.momentum_score ?? "-"}%
</p>

<div className="mt-3 grid max-w-md gap-2 text-xs">
  <div className="flex items-center gap-3">
    <span className="w-12 text-slate-400">품질</span>
    <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
      <div
        className="h-full rounded-full bg-emerald-400"
        style={{ width: `${ranking.quality_score ?? 0}%` }}
      />
    </div>
    <span className="w-10 text-right text-emerald-300">
      {ranking.quality_score ?? "-"}
    </span>
  </div>

  <div className="flex items-center gap-3">
    <span className="w-12 text-slate-400">가치</span>
    <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
      <div
        className="h-full rounded-full bg-violet-400"
        style={{ width: `${ranking.value_score ?? 0}%` }}
      />
    </div>
    <span className="w-10 text-right text-violet-300">
      {ranking.value_score ?? "-"}
    </span>
  </div>

  <div className="flex items-center gap-3">
    <span className="w-12 text-slate-400">모멘텀</span>
    <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
      <div
        className="h-full rounded-full bg-cyan-400"
        style={{ width: `${ranking.momentum_component ?? 0}%` }}
      />
    </div>
    <span className="w-10 text-right text-cyan-300">
      {ranking.momentum_component ?? "-"}
    </span>
  </div>
</div>
                  </div>
                </div>
                <p className="text-xl font-bold text-cyan-300">
                  {ranking.total_score.toFixed(1)}점
                </p>
              </div>
            ))
          )}

          {rankings.length > 10 && (
            <div className="border-t border-slate-800 p-4 text-center">
              <button
                type="button"
                onClick={() => setShowAllRankings(!showAllRankings)}
                className="rounded-lg border border-cyan-400/40 px-4 py-2 text-sm font-bold text-cyan-300 transition hover:bg-cyan-400/10"
              >
                {showAllRankings
                  ? "상위 10개만 보기"
                  : `나머지 ${rankings.length - 10}개 종목 더 보기`}
              </button>
            </div>
          )}

        </section>

        <section className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900">
          <div className="border-b border-slate-800 p-6">
            <h2 className="text-2xl font-bold">최근 공시</h2>
            <p className="mt-2 text-slate-400">
              OpenDART에서 자동 수집해 DB에 저장한 공시입니다.
            </p>
          </div>

          {disclosures.slice(0, 5).map((disclosure, index) => (
            <div
              key={`${disclosure.company}-${disclosure.report_name}-${index}`}
              className="flex items-center justify-between border-b border-slate-800 p-6 last:border-b-0"
            >
              <div>
                <p className="font-bold">{disclosure.company}</p>
                <p className="mt-1 text-sm text-slate-400">
                  {disclosure.report_name}
                </p>
              </div>
              <p className="text-sm text-cyan-400">
                {disclosure.stock_code ?? "비상장"} · {disclosure.received_at}
              </p>
            </div>
          ))}
        </section>
      </div>
    </main>
  );
}