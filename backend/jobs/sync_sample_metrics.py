from datetime import date, datetime, timedelta

from financial_client import get_profitability_indicators
from market_client import get_latest_market_snapshots
from metric_sync_run_repository import (
    publish_successful_metric_sync,
    record_failed_metric_sync_run,
)
from quant_scoring import calculate_rankings
from universe_service import get_top_kospi_universe
from valuation_client import get_annual_valuation_inputs


BUSINESS_YEAR = "2025"
UNIVERSE_SIZE = 20
MOMENTUM_LOOKBACK_DAYS = 180

DATE_CHECK_STOCK_CODES = [
    "005930",
    "000660",
    "005380",
]


def get_roe(corp_code: str) -> tuple[date, float]:
    indicators = get_profitability_indicators(
        corp_code,
        BUSINESS_YEAR,
    )

    roe_item = next(
        (
            item
            for item in indicators
            if item.get("idx_nm") == "ROE"
            and item.get("idx_val")
        ),
        None,
    )

    if roe_item is None:
        raise RuntimeError("OpenDART 응답에서 ROE를 찾지 못했습니다.")

    return (
        date.fromisoformat(roe_item["stlm_dt"]),
        float(roe_item["idx_val"]),
    )


def calculate_momentum(
    current_price: float,
    past_price: float,
) -> float:
    return round((current_price / past_price - 1) * 100, 3)


def collect_stock_metric(
    stock_info: dict,
    current_snapshot: dict,
    past_snapshot: dict,
) -> dict:
    _, roe = get_roe(stock_info["corp_code"])
    valuation = get_annual_valuation_inputs(
        stock_info["corp_code"],
        BUSINESS_YEAR,
    )

    current_price = current_snapshot["closing_price"]
    past_price = past_snapshot["closing_price"]
    listed_shares = current_snapshot["listed_shares"]

    eps = valuation["eps"]
    total_equity = valuation["total_equity"]
    bps = total_equity / listed_shares

    per = round(current_price / eps, 3) if eps > 0 else None
    pbr = round(current_price / bps, 3) if bps > 0 else None
    momentum_score = calculate_momentum(
        current_price,
        past_price,
    )

    return {
        "stock_code": stock_info["stock_code"],
        "roe": roe,
        "eps": eps,
        "per": per,
        "pbr": pbr,
        "momentum_score": momentum_score,
        "total_score": None,
    }


def main():
    started_at = datetime.now()
    current_date = None
    universe: list[dict] = []
    metrics: list[dict] = []

    current_market_date, _ = get_latest_market_snapshots(
        DATE_CHECK_STOCK_CODES,
    )
    current_date = date.fromisoformat(
        f"{current_market_date[:4]}-"
        f"{current_market_date[4:6]}-"
        f"{current_market_date[6:]}"
    )

    universe = get_top_kospi_universe(
        current_market_date,
        UNIVERSE_SIZE,
    )
    if len(universe) != UNIVERSE_SIZE:
        error_summary = (
            f"KOSPI 유니버스가 {UNIVERSE_SIZE}개 미만입니다: "
            f"{len(universe)}개"
        )
        print(error_summary)
        record_failed_metric_sync_run(
            started_at=started_at,
            finished_at=datetime.now(),
            krx_market_date=current_date,
            target_count=len(universe),
            success_count=0,
            error_summary=error_summary,
        )
        raise RuntimeError(error_summary)
    stock_codes = [
        stock["stock_code"]
        for stock in universe
    ]

    _, current_snapshots = get_latest_market_snapshots(
        stock_codes,
        start_date=current_date,
    )
    past_market_date, past_snapshots = get_latest_market_snapshots(
        stock_codes,
        start_date=current_date - timedelta(days=MOMENTUM_LOOKBACK_DAYS),
    )

    print(f"현재 종가 기준일: {current_market_date}")
    print(f"모멘텀 비교 기준일: {past_market_date}")
    print(f"분석 대상 종목 수: {len(universe)}")

    failures: list[str] = []

    for stock_info in universe:
        stock_code = stock_info["stock_code"]

        try:
            metric = collect_stock_metric(
                stock_info,
                current_snapshots[stock_code],
                past_snapshots[stock_code],
            )
            metric["measured_at"] = current_date
            metrics.append(metric)
        except Exception as error:
            failures.append(f"{stock_code}({stock_info['company']}): {error}")

    if failures:
        error_summary = "; ".join(failures)
        print(f"지표 수집 실패 {len(failures)}건: {error_summary}")
        record_failed_metric_sync_run(
            started_at=started_at,
            finished_at=datetime.now(),
            krx_market_date=current_date,
            target_count=len(universe),
            success_count=len(metrics),
            error_summary=error_summary,
        )
        raise RuntimeError(
            f"전체 {len(universe)}개 중 {len(failures)}개 수집 실패"
        )

    rankings = calculate_rankings(
        [
            {
                "company": stock["company"],
                "stock_code": metric["stock_code"],
                "roe": metric["roe"],
                "per": metric["per"],
                "pbr": metric["pbr"],
                "momentum_score": metric["momentum_score"],
            }
            for stock, metric in zip(universe, metrics, strict=True)
        ]
    )

    try:
        run_id = publish_successful_metric_sync(
            started_at=started_at,
            finished_at=datetime.now(),
            krx_market_date=current_date,
            universe=universe,
            metrics=metrics,
            rankings=rankings,
        )
    except Exception as error:
        error_summary = f"발행 트랜잭션 실패: {error}"
        print(error_summary)
        record_failed_metric_sync_run(
            started_at=started_at,
            finished_at=datetime.now(),
            krx_market_date=current_date,
            target_count=len(universe),
            success_count=len(metrics),
            error_summary=error_summary,
        )
        raise

    print(
        f"{current_market_date} 기준 "
        f"랭킹 스냅샷 {len(rankings)}개 저장 완료 (run_id={run_id})"
    )


if __name__ == "__main__":
    main()
