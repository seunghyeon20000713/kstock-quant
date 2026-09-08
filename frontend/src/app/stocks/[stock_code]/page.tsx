"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

import { type AuthUser } from "@/components/auth-panel";
import { apiFetch, getApiError } from "@/lib/api";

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
  score_grade: "우수" | "양호" | "관찰" | "주의";
  strongest_factor: string | null;
  weakest_factor: string | null;
  risk_warnings: string[];
};
type RankingHistoryItem = {
  snapshot_date: string;
  rank: number;
  total_score: number;
  quality_score: number | null;
  value_score: number | null;
  momentum_score: number | null;
};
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
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isAuthLoading, setIsAuthLoading] = useState(true);
  const [isFavorite, setIsFavorite] = useState(false);
  const [isFavoriteLoading, setIsFavoriteLoading] = useState(false);
  const [favoriteMessage, setFavoriteMessage] = useState("");


 useEffect(() => {
  async function loadRanking() {
    try {
      const [rankingResponse, historyResponse] = await Promise.all([
        apiFetch(`/api/v1/rankings/${params.stock_code}`),
        apiFetch(`/api/v1/rankings/${params.stock_code}/history`),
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

  useEffect(() => {
    async function loadSession() {
      try {
        const response = await apiFetch("/api/v1/auth/me");
        if (response.status === 401) {
          return;
        }
        if (!response.ok) {
          throw new Error(await getApiError(response));
        }
        setUser(await response.json());
      } catch {
        setFavoriteMessage("로그인 상태를 확인하지 못했습니다.");
      } finally {
        setIsAuthLoading(false);
      }
    }

    void loadSession();
  }, []);

  useEffect(() => {
    if (!user) {
      return;
    }

    async function loadFavoriteStatus() {
      setIsFavoriteLoading(true);
      try {
        const response = await apiFetch("/api/v1/users/me/favorites/");
        if (!response.ok) {
          throw new Error(await getApiError(response));
        }
        const data = await response.json();
        setIsFavorite(
          data.favorites.some(
            (favorite: { stock_code: string }) =>
              favorite.stock_code === params.stock_code,
          ),
        );
      } catch (error) {
        setFavoriteMessage(
          error instanceof Error
            ? error.message
            : "관심 종목 상태를 불러오지 못했습니다.",
        );
      } finally {
        setIsFavoriteLoading(false);
      }
    }

    void loadFavoriteStatus();
  }, [params.stock_code, user]);

  async function toggleFavorite() {
    if (isAuthLoading) {
      setFavoriteMessage("로그인 상태를 확인 중입니다. 잠시 후 다시 시도해 주세요.");
      return;
    }
    if (!user) {
      setFavoriteMessage("관심 종목은 로그인 후 저장할 수 있습니다.");
      return;
    }

    setIsFavoriteLoading(true);
    setFavoriteMessage("");
    try {
      const response = await apiFetch(
        isFavorite
          ? `/api/v1/users/me/favorites/${params.stock_code}`
          : "/api/v1/users/me/favorites/",
        isFavorite
          ? { method: "DELETE" }
          : {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ stock_code: params.stock_code }),
            },
      );

      if (response.status === 401) {
        setUser(null);
        setIsFavorite(false);
        setFavoriteMessage("로그인이 만료되었습니다. 다시 로그인해 주세요.");
        return;
      }
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      const result = await response.json();
      if (isFavorite) {
        setIsFavorite(false);
        setFavoriteMessage(
          result.deleted ? "관심 종목에서 해제했습니다." : "이미 해제된 종목입니다.",
        );
      } else {
        setIsFavorite(true);
        setFavoriteMessage(
          result.created ? "관심 종목에 추가했습니다." : "이미 관심 종목에 저장되어 있습니다.",
        );
      }
    } catch (error) {
      setFavoriteMessage(
        error instanceof Error ? error.message : "관심 종목 저장에 실패했습니다.",
      );
    } finally {
      setIsFavoriteLoading(false);
    }
  }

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
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => void toggleFavorite()}
              disabled={isFavoriteLoading}
              className={`rounded-lg px-4 py-2 text-sm font-bold transition disabled:opacity-50 ${
                isFavorite
                  ? "border border-amber-300 bg-amber-300 text-slate-950"
                  : "border border-amber-300/60 text-amber-200 hover:bg-amber-300/10"
              }`}
            >
              {isFavoriteLoading
                ? "처리 중..."
                : isFavorite
                  ? "★ 관심 종목 해제"
                  : "☆ 관심 종목 추가"}
            </button>
            {favoriteMessage && (
              <p className="text-sm text-amber-200">{favoriteMessage}</p>
            )}
          </div>
          <p className="mt-2 text-slate-400">
  종목코드 {ranking.stock_code} · 퀀트 총점{" "}
  {ranking.total_score.toFixed(1)}점
</p>

<p className="mt-4 inline-block rounded-full border border-cyan-400/40 bg-cyan-400/10 px-4 py-2 text-lg font-bold text-cyan-300">
  KOSPI 퀀트 랭킹 {ranking.rank}위
</p>
<span className="ml-2 inline-block rounded-full border border-slate-600 px-3 py-2 text-sm font-bold text-slate-200">
  총점 등급: {ranking.score_grade}
</span>
<p className="mt-3 text-sm text-slate-400">
  현재 분석 유니버스(최대 20개 종목) 안의 상대 점수입니다. 투자 추천 또는 매수·매도 지시가 아닌 데이터 해석 보조 정보입니다.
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

        <section className="mt-6 rounded-2xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="text-xl font-bold">점수 해석</h2>
          <div className="mt-4 flex flex-wrap gap-3 text-sm">
            <p className="rounded-full border border-emerald-400/30 bg-emerald-400/5 px-3 py-2 text-emerald-200">
              상대 강점: {ranking.strongest_factor ?? "점수 없음"}
            </p>
            <p className="rounded-full border border-amber-400/30 bg-amber-400/5 px-3 py-2 text-amber-200">
              상대 약점: {ranking.weakest_factor ?? "점수 없음"}
            </p>
          </div>
          {ranking.risk_warnings.length > 0 && (
            <div className="mt-4 rounded-lg border border-amber-400/30 bg-amber-400/10 p-3 text-sm text-amber-100">
              <p className="font-bold">해석 시 주의</p>
              <p className="mt-1">{ranking.risk_warnings.join(" · ")}</p>
            </div>
          )}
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
