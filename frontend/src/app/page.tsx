"use client";

import { useEffect, useState } from "react";

type Disclosure = {
  company: string;
  stock_code: string;
  report_name: string;
  received_at: string;
};

const rankings = [
  { rank: 1, name: "삼성전자", code: "005930", score: 91.8, returnRate: "+12.4%" },
  { rank: 2, name: "SK하이닉스", code: "000660", score: 89.6, returnRate: "+18.7%" },
  { rank: 3, name: "현대차", code: "005380", score: 86.2, returnRate: "+7.9%" },
  { rank: 4, name: "두산에너빌리티", code: "034020", score: 84.5, returnRate: "+9.1%" },
];

export default function Home() {
  const [disclosures, setDisclosures] = useState<Disclosure[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadDisclosures() {
      try {
        const response = await fetch(
          "http://localhost:8001/api/v1/disclosures/stored",
        );

        if (!response.ok) {
          throw new Error("공시 데이터를 가져오지 못했습니다.");
        }

        const data = await response.json();
        setDisclosures(data.disclosures);
      } catch {
        setError("최근 공시를 불러오지 못했습니다.");
      } finally {
        setLoading(false);
      }
    }

    loadDisclosures();
  }, []);

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-10 text-slate-100">
      <div className="mx-auto max-w-6xl">
        <header className="mb-10 flex items-center justify-between">
          <div>
            <p className="mb-2 text-sm font-semibold tracking-widest text-cyan-400">
              K-STOCK QUANT
            </p>
            <h1 className="text-3xl font-bold">국내주식 퀀트 대시보드</h1>
          </div>
          <div className="rounded-full border border-cyan-400/40 bg-cyan-400/10 px-4 py-2 text-sm text-cyan-300">
            OpenDART 연결됨
          </div>
        </header>

        <section className="mb-8 grid gap-4 md:grid-cols-3">
          <article className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
            <p className="text-sm text-slate-400">분석 대상 종목</p>
            <p className="mt-2 text-3xl font-bold">2,584</p>
            <p className="mt-2 text-sm text-cyan-400">KOSPI · KOSDAQ</p>
          </article>

          <article className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
            <p className="text-sm text-slate-400">오늘의 상위 전략</p>
            <p className="mt-2 text-3xl font-bold">가치 + 모멘텀</p>
            <p className="mt-2 text-sm text-cyan-400">월간 리밸런싱</p>
          </article>

          <article className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
            <p className="text-sm text-slate-400">최근 공시</p>
            <p className="mt-2 text-3xl font-bold">
              {loading ? "-" : disclosures.length}
            </p>
            <p className="mt-2 text-sm text-cyan-400">OpenDART 15분 자동 수집</p>
          </article>
        </section>

        <section className="mb-8 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-800 px-6 py-5">
            <div>
              <h2 className="text-xl font-bold">오늘의 퀀트 랭킹</h2>
              <p className="mt-1 text-sm text-slate-400">
                현재는 화면 확인용 예시 데이터입니다.
              </p>
            </div>
            <span className="text-sm text-slate-400">종합 점수 기준</span>
          </div>

          <div className="divide-y divide-slate-800">
            {rankings.map((stock) => (
              <div
                key={stock.code}
                className="grid grid-cols-[48px_1fr_auto] items-center gap-4 px-6 py-5"
              >
                <span className="text-lg font-bold text-cyan-400">
                  {stock.rank}
                </span>

                <div>
                  <p className="font-semibold">{stock.name}</p>
                  <p className="mt-1 text-sm text-slate-400">{stock.code}</p>
                </div>

                <div className="text-right">
                  <p className="font-semibold">{stock.score}점</p>
                  <p className="mt-1 text-sm text-emerald-400">
                    {stock.returnRate}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900">
          <div className="border-b border-slate-800 px-6 py-5">
            <h2 className="text-xl font-bold">최근 공시</h2>
            <p className="mt-1 text-sm text-slate-400">
              OpenDART에서 가져온 실제 공시입니다.
            </p>
          </div>

          {loading && (
            <p className="px-6 py-8 text-slate-400">공시 데이터를 불러오는 중...</p>
          )}

          {error && (
            <p className="px-6 py-8 text-rose-400">{error}</p>
          )}

          {!loading && !error && (
            <div className="divide-y divide-slate-800">
              {disclosures.slice(0, 5).map((disclosure, index) => (
                <div
                  key={`${disclosure.company}-${disclosure.report_name}-${index}`}
                  className="grid gap-1 px-6 py-4 md:grid-cols-[1fr_auto]"
                >
                  <div>
                    <p className="font-semibold">{disclosure.company}</p>
                    <p className="mt-1 text-sm text-slate-400">
                      {disclosure.report_name}
                    </p>
                  </div>
                  <p className="text-sm text-cyan-400">
                    {disclosure.stock_code || "비상장"} · {disclosure.received_at}
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}