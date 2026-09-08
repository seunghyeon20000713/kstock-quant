"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

import { type AuthUser } from "@/components/auth-panel";
import { apiFetch, getApiError } from "@/lib/api";

type Favorite = {
  stock_code: string;
  company: string;
};

type Ranking = {
  company: string;
  stock_code: string;
  rank: number;
  total_score: number;
  quality_score: number | null;
  value_score: number | null;
  momentum_component: number | null;
  score_grade: "우수" | "양호" | "관찰" | "주의";
  strongest_factor: string | null;
  weakest_factor: string | null;
  risk_warnings: string[];
};

function gradeClassName(grade: Ranking["score_grade"]) {
  return {
    우수: "border-emerald-400/40 bg-emerald-400/10 text-emerald-300",
    양호: "border-cyan-400/40 bg-cyan-400/10 text-cyan-300",
    관찰: "border-amber-400/40 bg-amber-400/10 text-amber-200",
    주의: "border-rose-400/40 bg-rose-400/10 text-rose-200",
  }[grade];
}

export default function FavoritesPage() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [favorites, setFavorites] = useState<Favorite[]>([]);
  const [rankings, setRankings] = useState<Ranking[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [isAnonymous, setIsAnonymous] = useState(false);
  const [message, setMessage] = useState("");
  const [deletingCode, setDeletingCode] = useState<string | null>(null);

  const loadFavorites = useCallback(async () => {
      setIsLoading(true);
      setLoadError("");
      try {
        const meResponse = await apiFetch("/api/v1/auth/me");
        if (meResponse.status === 401) {
          setIsAnonymous(true);
          return;
        }
        if (!meResponse.ok) {
          throw new Error(await getApiError(meResponse));
        }

        setUser(await meResponse.json());
        const [favoriteResponse, rankingResponse] = await Promise.all([
          apiFetch("/api/v1/users/me/favorites/"),
          apiFetch("/api/v1/rankings"),
        ]);
        if (!favoriteResponse.ok || !rankingResponse.ok) {
          const failedResponse = !favoriteResponse.ok
            ? favoriteResponse
            : rankingResponse;
          throw new Error(await getApiError(failedResponse));
        }

        const favoriteData = await favoriteResponse.json();
        const rankingData = await rankingResponse.json();
        setFavorites(favoriteData.favorites ?? []);
        setRankings(rankingData.rankings ?? []);
      } catch (error) {
        setLoadError(
          error instanceof Error
            ? error.message
            : "관심 종목을 불러오지 못했습니다.",
        );
      } finally {
        setIsLoading(false);
      }
    }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadFavorites();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadFavorites]);

  const rankingByCode = useMemo(
    () => new Map(rankings.map((ranking) => [ranking.stock_code, ranking])),
    [rankings],
  );

  async function removeFavorite(stockCode: string) {
    setDeletingCode(stockCode);
    setMessage("");

    try {
      const response = await apiFetch(
        `/api/v1/users/me/favorites/${stockCode}`,
        { method: "DELETE" },
      );
      if (response.status === 401) {
        setUser(null);
        setFavorites([]);
        return;
      }
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }

      setFavorites((currentFavorites) =>
        currentFavorites.filter((favorite) => favorite.stock_code !== stockCode),
      );
      window.dispatchEvent(new Event("favorites-updated"));
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "관심 종목 삭제에 실패했습니다.",
      );
    } finally {
      setDeletingCode(null);
    }
  }

  if (isLoading && favorites.length === 0) {
    return (
      <main className="min-h-screen bg-slate-950 p-10 text-slate-100">
        관심 종목을 불러오는 중...
      </main>
    );
  }

  if (!user && loadError) {
    return (
      <main className="min-h-screen bg-slate-950 p-10 text-slate-100">
        <div className="mx-auto max-w-xl rounded-2xl border border-rose-400/30 bg-slate-900 p-8">
          <h1 className="text-2xl font-bold">관심 종목을 불러오지 못했습니다.</h1>
          <p className="mt-3 text-slate-300">{loadError}</p>
          <button
            type="button"
            onClick={() => void loadFavorites()}
            className="mt-6 rounded-lg bg-cyan-400 px-4 py-2 font-bold text-slate-950"
          >
            다시 시도
          </button>
        </div>
      </main>
    );
  }

  if (isAnonymous) {
    return (
      <main className="min-h-screen bg-slate-950 p-10 text-slate-100">
        <div className="mx-auto max-w-xl rounded-2xl border border-slate-800 bg-slate-900 p-8">
          <h1 className="text-2xl font-bold">내 관심 종목</h1>
          <p className="mt-3 text-slate-300">
            관심 종목은 로그인한 사용자에게만 제공됩니다. 대시보드에서 로그인한 뒤 이용해 주세요.
          </p>
          <Link
            href="/"
            className="mt-6 inline-block rounded-lg bg-cyan-400 px-4 py-2 font-bold text-slate-950"
          >
            대시보드로 돌아가기
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-12 text-slate-100">
      <div className="mx-auto max-w-5xl">
        <Link href="/" className="text-sm font-bold text-cyan-400">
          ← 대시보드로 돌아가기
        </Link>
        <header className="mt-8">
          <p className="text-sm font-bold tracking-[0.2em] text-amber-300">
            K-STOCK QUANT · FAVORITES
          </p>
          <h1 className="mt-3 text-4xl font-bold">내 관심 종목</h1>
          <p className="mt-2 text-slate-400">{user.email}님의 DB 저장 관심 종목입니다.</p>
          <p className="mt-1 text-xs text-slate-500">
            점수와 주의 문구는 현재 분석 유니버스({rankings.length}개 종목)의 데이터 해석 보조 정보이며, 투자 추천이 아닙니다.
          </p>
        </header>

        {message && (
          <p className="mt-6 rounded-lg border border-rose-400/30 bg-rose-400/10 p-3 text-sm text-rose-200">
            {message}
          </p>
        )}

        {loadError && (
          <div className="mt-6 rounded-lg border border-rose-400/30 bg-rose-400/10 p-4 text-sm text-rose-100">
            <p>관심 종목 데이터를 불러오지 못했습니다. {loadError}</p>
            {favorites.length > 0 && (
              <p className="mt-1 text-rose-200">마지막으로 불러온 목록을 계속 표시합니다.</p>
            )}
            <button
              type="button"
              onClick={() => void loadFavorites()}
              disabled={isLoading}
              className="mt-3 rounded-lg border border-rose-300/60 px-3 py-2 font-bold disabled:opacity-50"
            >
              {isLoading ? "다시 연결 중..." : "다시 시도"}
            </button>
          </div>
        )}

        {loadError && favorites.length === 0 ? (
          <section className="mt-10 rounded-2xl border border-slate-800 bg-slate-900 p-8 text-slate-400">
            연결이 복구되면 관심 종목을 표시합니다.
          </section>
        ) : favorites.length === 0 ? (
          <section className="mt-10 rounded-2xl border border-slate-800 bg-slate-900 p-8">
            <h2 className="text-xl font-bold">저장된 관심 종목이 없습니다.</h2>
            <p className="mt-3 text-slate-400">
              대시보드 랭킹에서 별표(☆)를 눌러 관심 종목에 추가해 보세요.
            </p>
            <Link href="/" className="mt-5 inline-block text-cyan-300 hover:text-cyan-200">
              대시보드에서 종목 찾기 →
            </Link>
          </section>
        ) : (
          <section className="mt-10 space-y-4">
            {favorites.map((favorite) => {
              const ranking = rankingByCode.get(favorite.stock_code);

              return (
                <article
                  key={favorite.stock_code}
                  className="rounded-2xl border border-slate-800 bg-slate-900 p-6"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <Link href={`/stocks/${favorite.stock_code}`} className="group">
                      <h2 className="text-xl font-bold transition group-hover:text-cyan-300">
                        {ranking?.company ?? favorite.company}
                      </h2>
                      <p className="mt-1 text-sm text-slate-400">
                        종목코드 {favorite.stock_code}
                      </p>
                    </Link>
                    <button
                      type="button"
                      onClick={() => void removeFavorite(favorite.stock_code)}
                      disabled={deletingCode === favorite.stock_code}
                      className="rounded-lg border border-rose-400/50 px-3 py-2 text-sm font-bold text-rose-200 hover:bg-rose-400/10 disabled:opacity-50"
                    >
                      {deletingCode === favorite.stock_code ? "삭제 중..." : "관심 종목 삭제"}
                    </button>
                  </div>

                  {!ranking ? (
                    <p className="mt-5 rounded-lg border border-slate-700 bg-slate-950/40 p-3 text-sm text-slate-400">
                      이 종목은 현재 분석 유니버스에 없어 최신 랭킹·점수 정보가 없습니다.
                    </p>
                  ) : (
                    <>
                      <div className="mt-5 flex flex-wrap items-center gap-2 text-sm">
                        <span className="rounded-full border border-cyan-400/40 bg-cyan-400/10 px-3 py-1 font-bold text-cyan-300">
                          현재 {ranking.rank}위
                        </span>
                        <span className={`rounded-full border px-3 py-1 font-bold ${gradeClassName(ranking.score_grade)}`}>
                          {ranking.score_grade}
                        </span>
                        <span className="font-bold text-slate-100">
                          총점 {ranking.total_score.toFixed(1)}점
                        </span>
                      </div>
                      <div className="mt-4 grid gap-3 text-sm md:grid-cols-3">
                        <p className="rounded-lg bg-slate-950/50 p-3">품질 {ranking.quality_score ?? "-"}점</p>
                        <p className="rounded-lg bg-slate-950/50 p-3">가치 {ranking.value_score ?? "-"}점</p>
                        <p className="rounded-lg bg-slate-950/50 p-3">모멘텀 {ranking.momentum_component ?? "-"}점</p>
                      </div>
                      <div className="mt-4 flex flex-wrap gap-2 text-sm text-slate-300">
                        <span>상대 강점: {ranking.strongest_factor ?? "-"}</span>
                        <span>·</span>
                        <span>상대 약점: {ranking.weakest_factor ?? "-"}</span>
                      </div>
                      {ranking.risk_warnings.length > 0 && (
                        <p className="mt-3 text-sm font-bold text-amber-200">
                          {ranking.risk_warnings.join(" · ")}
                        </p>
                      )}
                    </>
                  )}
                </article>
              );
            })}
          </section>
        )}
      </div>
    </main>
  );
}
