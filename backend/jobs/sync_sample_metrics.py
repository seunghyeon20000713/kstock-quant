from datetime import date, timedelta

from financial_client import get_profitability_indicators
from market_client import get_latest_market_snapshots
from metric_repository import save_stock_metric
from ranking_service import get_latest_rankings
from ranking_snapshot_repository import save_ranking_snapshots
from stock_repository import save_stocks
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


def sync_stock(
    stock_info: dict,
    current_snapshot: dict,
    past_snapshot: dict,
) -> None:
    measured_at, roe = get_roe(stock_info["corp_code"])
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

    save_stock_metric(
        {
            "stock_code": stock_info["stock_code"],
            "measured_at": measured_at,
            "roe": roe,
            "eps": eps,
            "per": per,
            "pbr": pbr,
            "momentum_score": momentum_score,
            "total_score": None,
        }
    )

    print(
        f"{stock_info['company']} | "
        f"ROE {roe} | "
        f"PER {per} | "
        f"PBR {pbr} | "
        f"6개월 모멘텀 {momentum_score}% 저장 완료"
    )


def main():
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

    save_stocks(universe)

    print(f"현재 종가 기준일: {current_market_date}")
    print(f"모멘텀 비교 기준일: {past_market_date}")
    print(f"분석 대상 종목 수: {len(universe)}")

    for stock_info in universe:
        stock_code = stock_info["stock_code"]

        try:
            sync_stock(
                stock_info,
                current_snapshots[stock_code],
                past_snapshots[stock_code],
            )
        except Exception as error:
            print(
                f"{stock_info['company']} 저장 실패: {error}"
            )

    rankings = get_latest_rankings()
    save_ranking_snapshots(current_date, rankings)

    print(
        f"{current_market_date} 기준 "
        f"랭킹 스냅샷 {len(rankings)}개 저장 완료"
    )


if __name__ == "__main__":
    main()