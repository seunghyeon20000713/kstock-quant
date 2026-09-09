"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { AuthPanel, type AuthUser } from "@/components/auth-panel";
import {
  StrategySettingsModal,
  type RankingStrategy,
} from "@/components/strategy-settings-modal";
import { NotificationSettingsModal } from "@/components/notification-settings-modal";
import { apiFetch, getApiError } from "@/lib/api";
import { formatCalendarDate, formatKstDateTime } from "@/lib/date-time";

type Disclosure = {
  company: string;
  stock_code: string | null;
  report_name: string;
  received_at: string;
};

type Ranking = {
  company: string;
  stock_code: string;
  rank: number;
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

type GradeFilter = "all" | Ranking["score_grade"];
type RiskFilter = "all" | "has_warning" | "no_warning";

const GRADE_FILTERS: Array<{ value: GradeFilter; label: string }> = [
  { value: "all", label: "전체" },
  { value: "우수", label: "우수" },
  { value: "양호", label: "양호" },
  { value: "관찰", label: "관찰" },
  { value: "주의", label: "주의" },
];

function getQueryFilters() {
  if (typeof window === "undefined") {
    return { searchTerm: "", grade: "all" as GradeFilter, risk: "all" as RiskFilter, minimumScore: 0 };
  }

  const params = new URLSearchParams(window.location.search);
  const grade = params.get("grade");
  const risk = params.get("risk");
  const parsedMinimumScore = Number(params.get("min_score"));

  return {
    searchTerm: params.get("q") ?? "",
    grade: GRADE_FILTERS.some((filter) => filter.value === grade)
      ? grade as GradeFilter
      : "all" as GradeFilter,
    risk: risk === "has_warning" || risk === "no_warning"
      ? risk
      : "all" as RiskFilter,
    minimumScore: Number.isFinite(parsedMinimumScore)
      ? Math.min(100, Math.max(0, parsedMinimumScore))
      : 0,
  };
}

type DataStatus = {
  metrics: {
    last_successful_krx_market_date: string | null;
    last_successful_finished_at: string | null;
    last_successful_target_count: number | null;
    last_successful_count: number | null;
    last_successful_failure_count: number | null;
    latest_run_status: "success" | "failed" | null;
    latest_run_target_count: number | null;
    latest_run_success_count: number | null;
    latest_run_failure_count: number | null;
  };
  disclosures: {
    last_success_at: string | null;
    latest_received_at: string | null;
    latest_run_status: "success" | "failed" | null;
  };
  worker: {
    is_healthy: boolean;
    last_heartbeat_at: string | null;
    last_error: string | null;
    stale_after_seconds: number;
  };
};

function gradeClassName(grade: Ranking["score_grade"]) {
  return {
    우수: "border-emerald-400/40 bg-emerald-400/10 text-emerald-300",
    양호: "border-cyan-400/40 bg-cyan-400/10 text-cyan-300",
    관찰: "border-amber-400/40 bg-amber-400/10 text-amber-200",
    주의: "border-rose-400/40 bg-rose-400/10 text-rose-200",
  }[grade];
}

const DEFAULT_STRATEGY: RankingStrategy = {
  quality_weight: 1 / 3,
  value_weight: 1 / 3,
  momentum_weight: 1 / 3,
};

function getPersonalizedScore(ranking: Ranking, strategy: RankingStrategy) {
  const weightedScores: Array<[number | null, number]> = [
    [ranking.quality_score, strategy.quality_weight],
    [ranking.value_score, strategy.value_weight],
    [ranking.momentum_component, strategy.momentum_weight],
  ];
  const availableScores = weightedScores.filter(
    (item): item is [number, number] => item[0] !== null,
  );
  const totalWeight = availableScores.reduce((sum, [, weight]) => sum + weight, 0);

  if (totalWeight === 0) {
    return 0;
  }
  return availableScores.reduce(
    (sum, [score, weight]) => sum + score * weight,
    0,
  ) / totalWeight;
}

export default function Home() {
  const [rankings, setRankings] = useState<Ranking[]>([]);
  const [disclosures, setDisclosures] = useState<Disclosure[]>([]);
  const [dataStatus, setDataStatus] = useState<DataStatus | null>(null);
  const [dataStatusError, setDataStatusError] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [dashboardError, setDashboardError] = useState("");
  const [showAllRankings, setShowAllRankings] = useState(false);
  const [sortMode, setSortMode] = useState<
  "total" | "quality" | "value" | "momentum"
>("total");
  const [favoriteCodes, setFavoriteCodes] = useState<string[]>([]);
  const [showFavoritesOnly, setShowFavoritesOnly] = useState(false);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [strategy, setStrategy] = useState<RankingStrategy>(DEFAULT_STRATEGY);
  const [strategyError, setStrategyError] = useState("");
  const [isAuthLoading, setIsAuthLoading] = useState(true);
  const [favoriteError, setFavoriteError] = useState("");
  const [favoriteLoadingCode, setFavoriteLoadingCode] = useState<string | null>(null);
  const [unreadNotificationCount, setUnreadNotificationCount] = useState(0);
  const [searchTerm, setSearchTerm] = useState(() => getQueryFilters().searchTerm);
  const [gradeFilter, setGradeFilter] = useState<GradeFilter>(
    () => getQueryFilters().grade,
  );
  const [riskFilter, setRiskFilter] = useState<RiskFilter>(
    () => getQueryFilters().risk,
  );
  const [minimumScore, setMinimumScore] = useState(
    () => getQueryFilters().minimumScore,
  );



  const loadDashboard = useCallback(async () => {
    setIsLoading(true);
    setDashboardError("");
    try {
      const [rankingResponse, disclosureResponse] = await Promise.all([
        apiFetch("/api/v1/rankings"),
        apiFetch("/api/v1/disclosures/stored"),
      ]);
      if (!rankingResponse.ok || !disclosureResponse.ok) {
        const failedResponse = !rankingResponse.ok
          ? rankingResponse
          : disclosureResponse;
        throw new Error(await getApiError(failedResponse));
      }
      const rankingData = await rankingResponse.json();
      const disclosureData = await disclosureResponse.json();
      setRankings(rankingData.rankings ?? []);
      setDisclosures(disclosureData.disclosures ?? []);

      try {
        const dataStatusResponse = await apiFetch("/api/v1/system/data-status");
        if (!dataStatusResponse.ok) {
          throw new Error(await getApiError(dataStatusResponse));
        }
        setDataStatus(await dataStatusResponse.json());
        setDataStatusError("");
      } catch {
        setDataStatusError("수집 최신 상태를 불러오지 못했습니다.");
      }
    } catch (error) {
      setDashboardError(
        error instanceof Error ? error.message : "대시보드 데이터를 불러오지 못했습니다.",
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadDashboard();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadDashboard]);

  useEffect(() => {
    if (!user) {
      return;
    }

    async function loadStrategy() {
      try {
        const response = await apiFetch("/api/v1/users/me/strategy/");
        if (!response.ok) {
          throw new Error(await getApiError(response));
        }
        setStrategy(await response.json());
      } catch (error) {
        setStrategyError(
          error instanceof Error ? error.message : "전략 설정을 불러오지 못했습니다.",
        );
      }
    }

    void loadStrategy();
  }, [user]);

  const loadUnreadNotifications = useCallback(async () => {
    if (!user) {
      setUnreadNotificationCount(0);
      return;
    }

    try {
      const response = await apiFetch("/api/v1/users/me/notifications/unread-count");
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }
      const data = await response.json();
      setUnreadNotificationCount(data.unread_count ?? 0);
    } catch {
      setUnreadNotificationCount(0);
    }
  }, [user]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadUnreadNotifications();
    }, 0);
    window.addEventListener("notifications-updated", loadUnreadNotifications);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("notifications-updated", loadUnreadNotifications);
    };
  }, [loadUnreadNotifications]);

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
        setFavoriteError("로그인 상태를 확인하지 못했습니다.");
      } finally {
        setIsAuthLoading(false);
      }
    }

    void loadSession();
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const normalizedSearchTerm = searchTerm.trim();
    if (normalizedSearchTerm) {
      params.set("q", normalizedSearchTerm);
    } else {
      params.delete("q");
    }
    if (gradeFilter === "all") {
      params.delete("grade");
    } else {
      params.set("grade", gradeFilter);
    }
    if (riskFilter === "all") {
      params.delete("risk");
    } else {
      params.set("risk", riskFilter);
    }
    if (minimumScore === 0) {
      params.delete("min_score");
    } else {
      params.set("min_score", String(minimumScore));
    }

    const query = params.toString();
    const path = window.location.pathname;
    window.history.replaceState(null, "", query ? `${path}?${query}` : path);
  }, [gradeFilter, minimumScore, riskFilter, searchTerm]);

  useEffect(() => {
    if (!user) {
      return;
    }

    async function loadFavorites() {
      try {
        const response = await apiFetch("/api/v1/users/me/favorites/");
        if (!response.ok) {
          throw new Error(await getApiError(response));
        }
        const data = await response.json();
        setFavoriteCodes(data.favorites.map((favorite: { stock_code: string }) => favorite.stock_code));
      } catch (error) {
        setFavoriteError(
          error instanceof Error ? error.message : "관심 종목을 불러오지 못했습니다.",
        );
      }
    }

    void loadFavorites();
    window.addEventListener("favorites-updated", loadFavorites);
    return () => window.removeEventListener("favorites-updated", loadFavorites);
  }, [user]);

  async function toggleFavorite(stockCode: string) {
    if (!user) {
      setFavoriteError("관심 종목은 로그인 후 저장할 수 있습니다.");
      return;
    }

    const isFavorite = favoriteCodes.includes(stockCode);
    setFavoriteLoadingCode(stockCode);
    setFavoriteError("");

    try {
      const response = await apiFetch(
        isFavorite
          ? `/api/v1/users/me/favorites/${stockCode}`
          : "/api/v1/users/me/favorites/",
        isFavorite
          ? { method: "DELETE" }
          : {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ stock_code: stockCode }),
            },
      );
      if (!response.ok) {
        throw new Error(await getApiError(response));
      }
      setFavoriteCodes((currentCodes) =>
        isFavorite
          ? currentCodes.filter((code) => code !== stockCode)
          : [...currentCodes, stockCode],
      );
    } catch (error) {
      setFavoriteError(
        error instanceof Error ? error.message : "관심 종목 저장에 실패했습니다.",
      );
    } finally {
      setFavoriteLoadingCode(null);
    }
  }

  const favoriteRankings = rankings.filter((ranking) =>
    favoriteCodes.includes(ranking.stock_code),
  );
  const rankingCandidates = showFavoritesOnly
    ? rankings.filter((ranking) => favoriteCodes.includes(ranking.stock_code))
    : rankings;
  const normalizedSearchTerm = searchTerm.trim().toLocaleLowerCase("ko-KR");
  const filteredRankings = rankingCandidates.filter((ranking) => {
    const matchesSearch = !normalizedSearchTerm ||
      ranking.company.toLocaleLowerCase("ko-KR").includes(normalizedSearchTerm) ||
      ranking.stock_code.includes(normalizedSearchTerm);
    const matchesGrade = gradeFilter === "all" || ranking.score_grade === gradeFilter;
    const hasWarning = ranking.risk_warnings.length > 0;
    const matchesRisk = riskFilter === "all" ||
      (riskFilter === "has_warning" ? hasWarning : !hasWarning);

    return matchesSearch && matchesGrade && matchesRisk && ranking.total_score >= minimumScore;
  });
  const sortedRankings = [...filteredRankings].sort((first, second) => {
  if (sortMode === "total") {
    return getPersonalizedScore(second, strategy) - getPersonalizedScore(first, strategy);
  }

  const scoreByMode = {
    total: "total_score",
    quality: "quality_score",
    value: "value_score",
    momentum: "momentum_component",
  } as const;

  const scoreName = scoreByMode[sortMode];
  const firstScore = first[scoreName] ?? -1;
  const secondScore = second[scoreName] ?? -1;

  return secondScore - firstScore;
  });

  const visibleRankings = showAllRankings
    ? sortedRankings
    : sortedRankings.slice(0, 10);

  function resetFilters() {
    setSearchTerm("");
    setGradeFilter("all");
    setRiskFilter("all");
    setMinimumScore(0);
    setShowFavoritesOnly(false);
    setShowAllRankings(false);
  }

  function updateMinimumScore(value: string) {
    const nextScore = Number(value);
    setMinimumScore(
      Number.isFinite(nextScore) ? Math.min(100, Math.max(0, nextScore)) : 0,
    );
    setShowAllRankings(false);
  }

  function scrollToDashboardSection(id: string, focusSelector?: string) {
    const section = document.getElementById(id);
    section?.scrollIntoView({ behavior: "smooth", block: "start" });
    if (focusSelector) {
      window.setTimeout(() => document.querySelector<HTMLElement>(focusSelector)?.focus(), 350);
    }
  }

  function openStrategySettings() {
    const button = Array.from(document.querySelectorAll<HTMLButtonElement>("button"))
      .find((candidate) => candidate.textContent?.trim() === "전략 설정");
    button?.click();
  }

  function downloadRankingsCsv() {
    if (sortedRankings.length === 0) return;
    const safeCell = (value: string | number | null | undefined) => {
      const text = value === null || value === undefined ? "" : String(value);
      const protectedText = /^[=+\-@]/.test(text) ? `'${text}` : text;
      return `"${protectedText.replace(/"/g, '""')}"`;
    };
    const header = ["순위", "회사명", "종목코드", "총점", "등급", "품질 점수", "가치 점수", "모멘텀 점수", "ROE", "PER", "PBR", "6개월 모멘텀", "상대 강점", "상대 약점", "주의 문구"];
    const rows = sortedRankings.map((ranking, index) => [
      sortMode === "total" ? index + 1 : ranking.rank ?? index + 1,
      ranking.company, ranking.stock_code,
      getPersonalizedScore(ranking, strategy).toFixed(1), ranking.score_grade,
      ranking.quality_score, ranking.value_score, ranking.momentum_component,
      ranking.roe, ranking.per, ranking.pbr, ranking.momentum_score,
      ranking.strongest_factor, ranking.weakest_factor, ranking.risk_warnings.join(" · "),
    ].map(safeCell).join(","));
    const kstDate = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul" }).format(new Date());
    const blob = new Blob(["\uFEFF", [header, ...rows].map((row) => Array.isArray(row) ? row.map(safeCell).join(",") : row).join("\r\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url; link.download = `kstock-quant-rankings-${kstDate}.csv`; link.click(); URL.revokeObjectURL(url);
  }

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-12 text-slate-100">
      <div className="dashboard-shell mx-auto max-w-[1600px]">
        <header className="dashboard-header mb-6 flex items-start justify-between">
          <div>
            <p className="mb-2 text-sm font-bold tracking-[0.2em] text-cyan-400">
              K-STOCK QUANT
            </p>
            <h1 className="text-4xl font-bold">K-Stock Quant</h1>
            <p className="mt-2 text-base text-slate-400">국내주식 팩터 스크리너</p>
            <nav aria-label="퀀트 전략 빠른 탐색" className="mt-4 flex flex-wrap gap-2">
              <button type="button" onClick={openStrategySettings} className="rounded-full border border-cyan-400/40 px-3 py-2 text-sm font-bold text-cyan-300">가치 + 수익성 + 모멘텀</button>
              <button type="button" onClick={() => scrollToDashboardSection("screener-filters", "#screener-search")} className="rounded-full border border-slate-700 px-3 py-2 text-sm font-bold">KOSPI 100 종목</button>
              <button type="button" onClick={() => scrollToDashboardSection("data-status")} className="rounded-full border border-slate-700 px-3 py-2 text-sm font-bold">{dataStatus?.worker.is_healthy ? "데이터 수집 정상" : "Worker 상태 확인"}</button>
            </nav>
          </div>
          <div className="flex flex-col items-end gap-3">
            <nav aria-label="주요 메뉴" className="flex flex-wrap justify-end gap-2">
              <button type="button" onClick={() => scrollToDashboardSection("ranking-results")} className="rounded-lg border border-slate-700 px-3 py-2 text-sm font-bold">랭킹</button>
            <span className="rounded-full border border-cyan-400/40 px-4 py-2 text-sm text-cyan-300">
              OpenDART 자동 수집 중
            </span>
            <Link
              href="/favorites"
              className="rounded-lg border border-amber-300/60 px-3 py-2 text-sm font-bold text-amber-200 transition hover:bg-amber-300/10"
            >
              ★ 내 관심 종목
            </Link>
            <Link
              href="/notifications"
              className="rounded-lg border border-violet-300/60 px-3 py-2 text-sm font-bold text-violet-200 transition hover:bg-violet-300/10"
            >
              알림{user ? ` ${unreadNotificationCount}건` : ""}
            </Link>
            </nav>
            <NotificationSettingsModal user={user} />
            <AuthPanel
              user={user}
              isLoading={isAuthLoading}
              onAuthenticated={(authenticatedUser) => {
                setUser(authenticatedUser);
                setFavoriteError("");
                setStrategyError("");
              }}
              onLoggedOut={() => {
                setUser(null);
                setFavoriteCodes([]);
                setShowFavoritesOnly(false);
                setStrategy(DEFAULT_STRATEGY);
                setUnreadNotificationCount(0);
              }}
            />
          </div>
        </header>

        {favoriteError && (
          <p className="mb-6 rounded-lg border border-amber-400/30 bg-amber-400/10 p-3 text-sm text-amber-200">
            {favoriteError}
          </p>
        )}

        {dashboardError && (
          <div className="mb-6 rounded-lg border border-rose-400/30 bg-rose-400/10 p-4 text-sm text-rose-100">
            <p>대시보드 데이터를 불러오지 못했습니다. {dashboardError}</p>
            {rankings.length > 0 && (
              <p className="mt-1 text-rose-200">마지막으로 불러온 랭킹을 계속 표시합니다.</p>
            )}
            <button
              type="button"
              onClick={() => void loadDashboard()}
              disabled={isLoading}
              className="mt-3 rounded-lg border border-rose-300/60 px-3 py-2 font-bold disabled:opacity-50"
            >
              {isLoading ? "다시 연결 중..." : "다시 시도"}
            </button>
          </div>
        )}

        {dataStatusError && (
          <p className="mb-6 rounded-lg border border-slate-700 bg-slate-900 p-3 text-sm text-slate-300">
            {dataStatusError}
          </p>
        )}

        {strategyError && (
          <p className="mb-6 rounded-lg border border-rose-400/30 bg-rose-400/10 p-3 text-sm text-rose-200">
            {strategyError}
          </p>
        )}

        {(dataStatus?.metrics.latest_run_status === "failed" ||
          dataStatus?.disclosures.latest_run_status === "failed") && (
          <p className="mb-6 rounded-lg border border-amber-400/40 bg-amber-400/10 p-3 text-sm font-bold text-amber-200">
            {dataStatus?.metrics.latest_run_status === "failed"
              ? `최근 수집 확인 필요: 마지막 재무지표 수집이 완료되지 않았습니다 (목표/성공/실패 ${dataStatus.metrics.latest_run_target_count ?? "-"}/${dataStatus.metrics.latest_run_success_count ?? "-"}/${dataStatus.metrics.latest_run_failure_count ?? "-"}). 이전 성공 데이터가 표시됩니다.`
              : "최근 수집 확인 필요: 마지막 공시 수집이 완료되지 않았습니다. 기존 저장 공시가 표시됩니다."}
          </p>
        )}

        <section className="dashboard-summary mb-6 grid gap-4 md:grid-cols-3">
          <article className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
            <p className="text-slate-400">랭킹 산출 종목</p>
            <p className="mt-2 text-4xl font-bold">{rankings.length}</p>
            <p className="mt-2 text-sm text-cyan-400">실제 지표 기반</p>
            <p className="mt-1 text-sm font-bold text-amber-300">
              ★ 관심 종목 {favoriteCodes.length}개
            </p>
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
{favoriteRankings.length > 0 && (
  <section id="strategy-tools" className="dashboard-favorites mb-6 overflow-hidden rounded-2xl border border-amber-400/30 bg-slate-900">
    <div className="border-b border-amber-400/20 p-6">
      <p className="text-xs font-bold tracking-widest text-slate-400">나의 도구</p>
      <h2 className="text-2xl font-bold text-amber-300">
        ★ 내 관심 종목
      </h2>
      <p className="mt-2 text-slate-400">
        저장한 종목의 현재 퀀트 점수입니다.
      </p>
    </div>

    <div className="divide-y divide-slate-800">
      {favoriteRankings.map((ranking) => (
        <Link
          key={ranking.stock_code}
          href={`/stocks/${ranking.stock_code}`}
          className="flex items-center justify-between p-5 transition hover:bg-slate-800/60"
        >
          <div>
            <p className="font-bold">{ranking.company}</p>
            <p className="mt-1 text-sm text-slate-400">
              ROE {ranking.roe ?? "-"} · 6개월 모멘텀{" "}
              {ranking.momentum_score ?? "-"}%
            </p>
          </div>

          <p className="text-lg font-bold text-amber-300">
            {ranking.total_score.toFixed(1)}점
          </p>
        </Link>
      ))}
    </div>
  </section>
)}
        <section id="ranking-results" className="dashboard-ranking mb-6 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900">
          <div className="border-b border-slate-800 p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
  <div><p className="text-xs font-bold tracking-widest text-slate-400">스크리너 결과</p><h2 className="mt-1 text-2xl font-bold">오늘의 퀀트 랭킹</h2></div>

  <StrategySettingsModal
    user={user}
    strategy={strategy}
    onSaved={(savedStrategy) => {
      setStrategy(savedStrategy);
      setStrategyError("");
    }}
  />

  <button
    type="button"
    onClick={() => {
      setShowFavoritesOnly(!showFavoritesOnly);
      setShowAllRankings(false);
    }}
    className={`rounded-full px-4 py-2 text-sm font-bold transition ${
      showFavoritesOnly
        ? "bg-amber-300 text-slate-950"
        : "border border-slate-700 text-slate-300 hover:border-amber-300"
    }`}
  >
    ★ 관심 종목만 보기
  </button>
</div>
            <p className="mt-2 text-slate-400">
              현재 분석 유니버스({rankings.length}개 종목) 안에서 최신 재무지표를 비교한 상대 점수입니다.
            </p>
            <p className="mt-1 text-xs text-slate-500">
              아래 점수와 주의 문구는 데이터 해석 보조 정보이며, 투자 추천 또는 매수·매도 지시가 아닙니다.
            </p>
            <p className="mt-2 text-sm text-violet-200">
              {user
                ? "개인 설정이 총점 정렬과 개인화 순위에 적용되고 있습니다."
                : "기본 전략(품질·가치·모멘텀 각 1/3)으로 표시됩니다. 로그인 후 전략을 저장할 수 있습니다."}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              개인 설정은 현재 {rankings.length}개 분석 유니버스 내 화면 정렬에만 적용되며 투자 추천이 아닙니다.
            </p>
            <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm text-slate-400">
              <p>
                재무지표 기준일: {formatCalendarDate(dataStatus?.metrics.last_successful_krx_market_date)}
              </p>
              <p>
                완료 시각: {formatKstDateTime(dataStatus?.metrics.last_successful_finished_at)}
              </p>
              <p>
                대상/성공/실패: {dataStatus?.metrics.last_successful_target_count ?? "-"}/
                {dataStatus?.metrics.last_successful_count ?? "-"}/
                {dataStatus?.metrics.last_successful_failure_count ?? "-"}
              </p>
              <p>
                공시 마지막 수집: {formatKstDateTime(dataStatus?.disclosures.last_success_at)}
              </p>
              <p>
                최근 저장 공시 접수일: {formatCalendarDate(dataStatus?.disclosures.latest_received_at)}
              </p>
              <p className={dataStatus?.worker.is_healthy ? "text-emerald-300" : "text-amber-200"}>
                Worker 상태: {dataStatus?.worker.is_healthy ? "정상" : "확인 필요"} · 마지막 확인 {formatKstDateTime(dataStatus?.worker.last_heartbeat_at)}
              </p>
            </div>
            <div id="screener-filters" className="dashboard-filter-grid mt-5 grid gap-3 rounded-xl border border-slate-800 bg-slate-950/40 p-4 md:grid-cols-2 xl:grid-cols-4">
              <label className="min-w-0 text-sm font-bold text-slate-300">
                회사명·종목코드 검색
                <input
                  type="search"
                  id="screener-search"
                  value={searchTerm}
                  onChange={(event) => {
                    setSearchTerm(event.target.value);
                    setShowAllRankings(false);
                  }}
                  placeholder="예: 삼성전자 또는 005930"
                  className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-normal text-slate-100 outline-none placeholder:text-slate-500 focus:border-cyan-400"
                />
              </label>

              <label className="text-sm font-bold text-slate-300">
                등급
                <select
                  value={gradeFilter}
                  onChange={(event) => {
                    setGradeFilter(event.target.value as GradeFilter);
                    setShowAllRankings(false);
                  }}
                  className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-normal text-slate-100 outline-none focus:border-cyan-400"
                >
                  {GRADE_FILTERS.map((filter) => (
                    <option key={filter.value} value={filter.value}>
                      {filter.label}
                    </option>
                  ))}
                </select>
              </label>

              <label className="text-sm font-bold text-slate-300">
                위험 신호
                <select
                  value={riskFilter}
                  onChange={(event) => {
                    setRiskFilter(event.target.value as RiskFilter);
                    setShowAllRankings(false);
                  }}
                  className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-normal text-slate-100 outline-none focus:border-cyan-400"
                >
                  <option value="all">전체</option>
                  <option value="has_warning">주의 문구 있음</option>
                  <option value="no_warning">주의 문구 없음</option>
                </select>
              </label>

              <label className="text-sm font-bold text-slate-300">
                최소 총점 (0~100)
                <input
                  type="number"
                  min="0"
                  max="100"
                  step="1"
                  value={minimumScore}
                  onChange={(event) => updateMinimumScore(event.target.value)}
                  className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-normal text-slate-100 outline-none focus:border-cyan-400"
                />
              </label>
            </div>
            <div id="data-status" tabIndex={-1} className="mt-3 flex flex-wrap items-center justify-between gap-3 text-sm">
              <p className="font-bold text-cyan-300">조건에 맞는 종목 {sortedRankings.length}개</p>
              <div className="flex flex-wrap gap-2">
              <button type="button" onClick={downloadRankingsCsv} disabled={sortedRankings.length === 0} title={sortedRankings.length === 0 ? "조건에 맞는 종목이 없어 다운로드할 수 없습니다." : "현재 스크리너 전체 결과 다운로드"} className="rounded-lg bg-cyan-400 px-3 py-2 text-sm font-bold text-slate-950 disabled:opacity-50">CSV 다운로드</button>
              <button
                type="button"
                onClick={resetFilters}
                className="rounded-lg border border-slate-700 px-3 py-2 text-slate-300 transition hover:border-cyan-400 hover:text-cyan-300"
              >
                필터 초기화
              </button>
              </div>
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
  <button
    type="button"
    onClick={() => setSortMode("total")}
    className={`rounded-full px-4 py-2 text-sm font-bold transition ${
      sortMode === "total"
        ? "bg-cyan-400 text-slate-950"
        : "border border-slate-700 text-slate-300 hover:border-cyan-400"
    }`}
  >
    종합 점수
  </button>

  <button
    type="button"
    onClick={() => setSortMode("quality")}
    className={`rounded-full px-4 py-2 text-sm font-bold transition ${
      sortMode === "quality"
        ? "bg-emerald-400 text-slate-950"
        : "border border-slate-700 text-slate-300 hover:border-emerald-400"
    }`}
  >
    품질
  </button>

  <button
    type="button"
    onClick={() => setSortMode("value")}
    className={`rounded-full px-4 py-2 text-sm font-bold transition ${
      sortMode === "value"
        ? "bg-violet-400 text-slate-950"
        : "border border-slate-700 text-slate-300 hover:border-violet-400"
    }`}
  >
    가치
  </button>

  <button
    type="button"
    onClick={() => setSortMode("momentum")}
    className={`rounded-full px-4 py-2 text-sm font-bold transition ${
      sortMode === "momentum"
        ? "bg-cyan-400 text-slate-950"
        : "border border-slate-700 text-slate-300 hover:border-cyan-400"
    }`}
  >
    모멘텀
  </button>
</div>
          </div>

          {isLoading && rankings.length === 0 ? (
            <p className="p-6 text-slate-400">랭킹 데이터를 불러오는 중...</p>
          ) : dashboardError && rankings.length === 0 ? (
            <p className="p-6 text-slate-400">연결이 복구되면 랭킹을 표시합니다.</p>
          ) : rankings.length === 0 ? (
            <p className="p-6 text-slate-400">
              아직 랭킹을 계산할 재무지표가 없습니다.
            </p>
          ) : sortedRankings.length === 0 ? (
            <div className="p-6 text-slate-400">
              <p>조건에 맞는 종목이 없습니다. 검색어나 필터 조건을 완화해 주세요.</p>
              <button
                type="button"
                onClick={resetFilters}
                className="mt-3 rounded-lg border border-cyan-400/40 px-3 py-2 text-sm font-bold text-cyan-300 transition hover:bg-cyan-400/10"
              >
                필터 초기화
              </button>
            </div>
          ) : (
            visibleRankings.map((ranking, index) => {
              const personalizedScore = getPersonalizedScore(ranking, strategy);

              return (
              <div
                key={ranking.company}
                className="flex items-center justify-between border-b border-slate-800 p-6 last:border-b-0"
              >
                <div className="flex items-center gap-6">
                  <span className="text-2xl font-bold text-cyan-400">
                    {sortMode === "total" ? index + 1 : ranking.rank ?? index + 1}
                  </span>
                  <div>
                    <div className="flex items-center gap-2">
  <Link
    href={`/stocks/${ranking.stock_code}`}
    className="text-lg font-bold transition hover:text-cyan-300"
  >
    {ranking.company}
  </Link>

  <button
    type="button"
    onClick={() => void toggleFavorite(ranking.stock_code)}
    disabled={favoriteLoadingCode === ranking.stock_code}
    className="text-xl text-amber-300 transition hover:scale-110 disabled:opacity-50"
    aria-label={`${ranking.company} 관심 종목 설정`}
  >
    {favoriteLoadingCode === ranking.stock_code
      ? "…"
      : favoriteCodes.includes(ranking.stock_code)
        ? "★"
        : "☆"}
  </button>
</div>
                    <p className="mt-1 text-sm text-slate-400">
  ROE {ranking.roe ?? "-"} · PER {ranking.per ?? "-"} · PBR{" "}
  {ranking.pbr ?? "-"} · 6개월 모멘텀{" "}
  {ranking.momentum_score ?? "-"}%
</p>

<div className="mt-3 flex flex-wrap gap-2 text-xs">
  <span className={`rounded-full border px-2 py-1 font-bold ${gradeClassName(ranking.score_grade)}`}>
    {ranking.score_grade}
  </span>
  <span className="rounded-full border border-slate-700 px-2 py-1 text-slate-300">
    상대 강점: {ranking.strongest_factor ?? "-"}
  </span>
  <span className="rounded-full border border-slate-700 px-2 py-1 text-slate-300">
    상대 약점: {ranking.weakest_factor ?? "-"}
  </span>
</div>

{ranking.risk_warnings.length > 0 && (
  <p className="mt-2 text-xs font-bold text-amber-200">
    {ranking.risk_warnings.join(" · ")}
  </p>
)}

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
                  {sortMode === "total"
                    ? `${personalizedScore.toFixed(1)}점`
                    : `${ranking.total_score.toFixed(1)}점`}
                </p>
              </div>
              );
            })
          )}

          {sortedRankings.length > 10 && (
            <div className="border-t border-slate-800 p-4 text-center">
              <button
                type="button"
                onClick={() => setShowAllRankings(!showAllRankings)}
                className="rounded-lg border border-cyan-400/40 px-4 py-2 text-sm font-bold text-cyan-300 transition hover:bg-cyan-400/10"
              >
                {showAllRankings
                  ? "상위 10개만 보기"
                  : `나머지 ${sortedRankings.length - 10}개 종목 더 보기`}
              </button>
            </div>
          )}

        </section>

        <section className="dashboard-disclosures overflow-hidden rounded-2xl border border-slate-800 bg-slate-900">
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
                {disclosure.stock_code ?? "비상장"} · {formatCalendarDate(disclosure.received_at)}
              </p>
            </div>
          ))}
        </section>
      </div>
    </main>
  );
}
