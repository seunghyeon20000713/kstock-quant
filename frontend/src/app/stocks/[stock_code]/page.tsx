"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

type RankingDetail = {
  company: string;
  rank: number;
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

function ScoreCard({
  title,
  score,
  color,
}: {
  title: string;
  score: number | null;
  color: string;
}) {
  return (
    <article className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
      <p className="text-slate-400">{title}</p>
      <p className={`mt-2 text-4xl font-bold ${color}`}>
        {score ?? "-"}점
      </p>
    </article>
  );
}

export default function StockDetailPage() {
  const params = useParams<{ stock_code: string }>();
  const [ranking, setRanking] = useState<RankingDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [showAllRankings, setShowAllRankings] = useState(false);


  useEffect(() => {
    async function loadRanking() {
      try {
        const response = await fetch(
          `${API_BASE_URL}/api/v1/rankings/${params.stock_code}`,
        );

        setRanking(await response.json());
      } finally {
        setIsLoading(false);
      }
    }

    loadRanking();
  }, [params.stock_code]);

  if (isLoading) {
    return (
      <main className="min-h-screen bg-slate-950 p-10 text-slate-100">
        데이터를 불러오는 중...
      </main>
    );
  }

  if (!ranking || !ranking.company) {
    return (
      <main className="min-h-screen bg-slate-950 p-10 text-slate-100">
        <p>종목 데이터를 찾지 못했습니다.</p>
        <Link
          href="/"
          className="mt-4 inline-block text-cyan-400"
        >
          대시보드로 돌아가기
        </Link>
      </main>
    );
  }
  
  return (
    <main className="min-h-screen bg-slate-950 px-6 py-12 text-slate-100">
      <div className="mx-auto max-w-4xl">
        <Link
          href="/"
          className="text-sm font-bold text-cyan-400"
        >
          ← 대시보드로 돌아가기
        </Link>

        <header className="mt-8">
          <p className="text-sm font-bold tracking-[0.2em] text-cyan-400">
            K-STOCK QUANT · STOCK DETAIL
          </p>
          <h1 className="mt-3 text-4xl font-bold">
            {ranking.company}
          </h1>
          <p className="mt-2 text-slate-400">
  종목코드 {ranking.stock_code} · 퀀트 총점{" "}
  {ranking.total_score.toFixed(1)}점
</p>

<p className="mt-4 inline-block rounded-full border border-cyan-400/40 bg-cyan-400/10 px-4 py-2 text-lg font-bold text-cyan-300">
  KOSPI 퀀트 랭킹 {ranking.rank}위
</p>
        </header>

        <section className="mt-10 grid gap-4 md:grid-cols-3">
          <ScoreCard
            title="품질 점수"
            score={ranking.quality_score}
            color="text-emerald-300"
          />
          <ScoreCard
            title="가치 점수"
            score={ranking.value_score}
            color="text-violet-300"
          />
          <ScoreCard
            title="모멘텀 점수"
            score={ranking.momentum_component}
            color="text-cyan-300"
          />
        </section>

        <section className="mt-10 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900">
          <div className="border-b border-slate-800 p-6">
            <h2 className="text-2xl font-bold">실제 지표</h2>
            <p className="mt-2 text-slate-400">
              최근 저장된 재무·시장 데이터를 기준으로 계산합니다.
            </p>
          </div>

          <div className="grid gap-px bg-slate-800 md:grid-cols-2">
            <div className="bg-slate-900 p-6">
              <p className="text-slate-400">ROE</p>
              <p className="mt-2 text-3xl font-bold">
                {ranking.roe ?? "-"}%
              </p>
            </div>
            <div className="bg-slate-900 p-6">
              <p className="text-slate-400">PER</p>
              <p className="mt-2 text-3xl font-bold">
                {ranking.per ?? "-"}배
              </p>
            </div>
            <div className="bg-slate-900 p-6">
              <p className="text-slate-400">PBR</p>
              <p className="mt-2 text-3xl font-bold">
                {ranking.pbr ?? "-"}배
              </p>
            </div>
            <div className="bg-slate-900 p-6">
              <p className="text-slate-400">6개월 모멘텀</p>
              <p className="mt-2 text-3xl font-bold">
                {ranking.momentum_score ?? "-"}%
              </p>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}