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
type RankingHistoryItem = {
  snapshot_date: string;
  rank: number;
  total_score: number;
  quality_score: number | null;
  value_score: number | null;
  momentum_score: number | null;
};
const API_BASE_URL = "http://localhost:8001";

function ScoreCard({
  title,
  score,
  color,
}
  
: {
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
function getScoreSummary(ranking: RankingDetail) {
  const strengths: string[] = [];
  const cautions: string[] = [];

  if ((ranking.quality_score ?? 0) >= 70) {
    strengths.push("수익성 점수가 상대적으로 높습니다.");
  } else if ((ranking.quality_score ?? 0) <= 30) {
    cautions.push("수익성 점수가 상대적으로 낮습니다.");
  }

  if ((ranking.value_score ?? 0) >= 70) {
    strengths.push("PER·PBR 기준 가치 점수가 상대적으로 높습니다.");
  } else if ((ranking.value_score ?? 0) <= 30) {
    cautions.push("PER·PBR 기준 가치 점수가 상대적으로 낮습니다.");
  }

  if ((ranking.momentum_component ?? 0) >= 70) {
    strengths.push("최근 6개월 주가 흐름이 상대적으로 강합니다.");
  } else if ((ranking.momentum_component ?? 0) <= 30) {
    cautions.push("최근 6개월 주가 흐름이 상대적으로 약합니다.");
  }

  return {
    strengths,
    cautions,
  };
}
export default function StockDetailPage() {
  const params = useParams<{ stock_code: string }>();
  const [ranking, setRanking] = useState<RankingDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [history, setHistory] = useState<RankingHistoryItem[]>([]);
  const [showAllRankings, setShowAllRankings] = useState(false);


 useEffect(() => {
  async function loadRanking() {
    try {
      const [rankingResponse, historyResponse] = await Promise.all([
        fetch(`${API_BASE_URL}/api/v1/rankings/${params.stock_code}`),
        fetch(
          `${API_BASE_URL}/api/v1/rankings/${params.stock_code}/history`,
        ),
      ]);

      const rankingData = await rankingResponse.json();
      const historyData = await historyResponse.json();

      setRanking(rankingData);
      setHistory(historyData.history ?? []);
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
  const { strengths, cautions } = getScoreSummary(ranking);
const latestHistory = history[history.length - 1];
const previousHistory = history[history.length - 2];

const rankChange =
  latestHistory && previousHistory
    ? previousHistory.rank - latestHistory.rank
    : null;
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
<p className="mt-3 text-sm font-bold">
  {history.length === 0 ? (
    <span className="text-slate-400">
      아직 기록된 순위 이력이 없습니다.
    </span>
  ) : rankChange === null ? (
    <span className="text-slate-400">
      순위 기록 시작 · {latestHistory.snapshot_date}
    </span>
  ) : rankChange > 0 ? (
    <span className="text-emerald-300">
      전 거래일 대비 ▲ {rankChange}위 상승
    </span>
  ) : rankChange < 0 ? (
    <span className="text-rose-300">
      전 거래일 대비 ▼ {Math.abs(rankChange)}위 하락
    </span>
  ) : (
    <span className="text-slate-300">
      전 거래일과 순위가 같습니다.
    </span>
  )}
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
        <section className="mt-10 grid gap-4 md:grid-cols-2">
  <article className="rounded-2xl border border-emerald-400/30 bg-emerald-400/5 p-6">
    <h2 className="text-xl font-bold text-emerald-300">
      강점
    </h2>

    {strengths.length === 0 ? (
      <p className="mt-3 text-slate-400">
        세 영역 모두 비교 대상 안에서 중간 수준입니다.
      </p>
    ) : (
      <ul className="mt-3 space-y-2 text-slate-200">
        {strengths.map((item) => (
          <li key={item}>• {item}</li>
        ))}
      </ul>
    )}
  </article>

  <article className="rounded-2xl border border-amber-400/30 bg-amber-400/5 p-6">
    <h2 className="text-xl font-bold text-amber-300">
      주의할 점
    </h2>

    {cautions.length === 0 ? (
      <p className="mt-3 text-slate-400">
        세 영역 모두 비교 대상 안에서 중간 수준입니다.
      </p>
    ) : (
      <ul className="mt-3 space-y-2 text-slate-200">
        {cautions.map((item) => (
          <li key={item}>• {item}</li>
        ))}
      </ul>
    )}
  </article>
</section>
      </div>
    </main>
  );
}