import os
from datetime import date, timedelta
from pathlib import Path

import requests


KRX_DAILY_TRADE_URL = "https://data-dbg.krx.co.kr/svc/apis/sto/stk_bydd_trd"


def get_krx_api_key() -> str:
    api_key = os.getenv("KRX_API_KEY")

    if api_key:
        return api_key

    env_path = Path(__file__).resolve().parent.parent / ".env"

    for line in env_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("KRX_API_KEY="):
            return line.split("=", 1)[1].strip()

    raise RuntimeError("KRX_API_KEY가 .env에 설정되지 않았습니다.")


def get_market_rows(market_date: str) -> list[dict]:
    response = requests.get(
        KRX_DAILY_TRADE_URL,
        headers={"AUTH_KEY": get_krx_api_key()},
        params={"basDd": market_date},
        timeout=30,
    )
    response.raise_for_status()

    return response.json().get("OutBlock_1", [])


def get_market_snapshots(
    stock_codes: list[str],
    market_date: str,
) -> dict[str, dict]:
    target_codes = set(stock_codes)
    snapshots = {}

    for row in get_market_rows(market_date):
        stock_code = str(row.get("ISU_CD", "")).zfill(6)

        if stock_code not in target_codes:
            continue

        closing_price = str(row.get("TDD_CLSPRC", "")).replace(",", "")
        listed_shares = str(row.get("LIST_SHRS", "")).replace(",", "")

        if closing_price and listed_shares:
            snapshots[stock_code] = {
                "closing_price": float(closing_price),
                "listed_shares": int(listed_shares),
            }

    return snapshots


def get_latest_market_snapshots(
    stock_codes: list[str],
    start_date: date | None = None,
    max_lookback_days: int = 10,
) -> tuple[str, dict[str, dict]]:
    candidate_date = start_date or date.today()

    for _ in range(max_lookback_days):
        market_date = candidate_date.strftime("%Y%m%d")
        snapshots = get_market_snapshots(stock_codes, market_date)

        if all(stock_code in snapshots for stock_code in stock_codes):
            return market_date, snapshots

        candidate_date -= timedelta(days=1)

    raise RuntimeError("최근 거래일의 KRX 시세를 찾지 못했습니다.")


def get_top_kospi_stocks(
    market_date: str,
    limit: int = 20,
) -> list[dict]:
    stocks = []

    for row in get_market_rows(market_date):
        if row.get("MKT_NM") != "KOSPI":
            continue

        market_cap = str(row.get("MKTCAP", "")).replace(",", "")

        if not market_cap:
            continue

        stocks.append(
            {
                "stock_code": str(row.get("ISU_CD", "")).zfill(6),
                "company": (row.get("ISU_NM") or "").strip(),
                "market": "KOSPI",
                "market_cap": int(market_cap),
            }
        )

    return sorted(
        stocks,
        key=lambda item: item["market_cap"],
        reverse=True,
    )[:limit]