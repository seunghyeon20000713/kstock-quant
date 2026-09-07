from datetime import date, datetime, timedelta

from financial_client import get_profitability_indicators
from market_client import get_latest_market_snapshots
from metric_repository import save_stock_metric
from stock_repository import save_stocks
from valuation_client import get_annual_valuation_inputs


BUSINESS_YEAR = "2025"
MOMENTUM_LOOKBACK_DAYS = 180

TARGET_STOCKS = [
    {
        "corp_code": "00126380",
        "stock_code": "005930",
        "company": "삼성전자",
        "market": "KOSPI",
    },
    {
        "corp_code": "00164779",
        "stock_code": "000660",
        "company": "SK하이닉스",
        "market": "KOSPI",
    },
    {
        "corp_code": "00164742",
        "stock_code": "005380",
        "company": "현대차",
        "market": "KOSPI",
    },
]


def calculate_valuation(
    corp_code: str,
    snapshot: dict,
) -> dict:
    inputs = get_annual_valuation_inputs(
        corp_code,
        BUSINESS_YEAR,
    )

    eps = inputs["eps"]
    bps = inputs["total_equity"] / snapshot["listed_shares"]

    return {
        "eps": eps,
        "per": round(snapshot["closing_price"] / eps, 3)
        if eps > 0
        else None,
        "pbr": round(snapshot["closing_price"] / bps, 3)
        if bps > 0
        else None,
    }


def calculate_momentum(
    current_snapshot: dict,
    past_snapshot: dict,
) -> float:
    return round(
        (
            current_snapshot["closing_price"]
            / past_snapshot["closing_price"]
            - 1
        )
        * 100,
        3,
    )


def sync_stock(
    stock: dict,
    current_snapshot: dict,
    past_snapshot: dict,
) -> None:
    save_stocks([stock])

    indicators = get_profitability_indicators(
        stock["corp_code"],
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
        print(f"{stock['company']}: ROE를 찾지 못했습니다.")
        return

    valuation = calculate_valuation(
        stock["corp_code"],
        current_snapshot,
    )

    momentum_score = calculate_momentum(
        current_snapshot,
        past_snapshot,
    )

    metric = {
        "stock_code": stock["stock_code"],
        "measured_at": date.fromisoformat(roe_item["stlm_dt"]),
        "roe": float(roe_item["idx_val"]),
        "eps": valuation["eps"],
        "per": valuation["per"],
        "pbr": valuation["pbr"],
        "momentum_score": momentum_score,
        "total_score": None,
    }

    save_stock_metric(metric)

    print(
        f"{stock['company']} | "
        f"ROE {metric['roe']} | "
        f"PER {metric['per']} | "
        f"PBR {metric['pbr']} | "
        f"6개월 모멘텀 {metric['momentum_score']}% 저장 완료"
    )


def main():
    stock_codes = [
        stock["stock_code"]
        for stock in TARGET_STOCKS
    ]

    current_market_date, current_snapshots = (
        get_latest_market_snapshots(stock_codes)
    )

    momentum_start_date = (
        datetime.strptime(current_market_date, "%Y%m%d").date()
        - timedelta(days=MOMENTUM_LOOKBACK_DAYS)
    )

    past_market_date, past_snapshots = (
        get_latest_market_snapshots(
            stock_codes,
            start_date=momentum_start_date,
        )
    )

    print(f"현재 종가 기준일: {current_market_date}")
    print(f"모멘텀 비교 기준일: {past_market_date}")

    for stock in TARGET_STOCKS:
        stock_code = stock["stock_code"]

        sync_stock(
            stock,
            current_snapshots[stock_code],
            past_snapshots[stock_code],
        )


if __name__ == "__main__":
    main()