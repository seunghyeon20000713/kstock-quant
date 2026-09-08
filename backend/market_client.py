import os
import time
from datetime import date, timedelta
from pathlib import Path

import requests


KRX_DAILY_TRADE_URL = "https://data-dbg.krx.co.kr/svc/apis/sto/stk_bydd_trd"
KRX_REQUEST_MAX_ATTEMPTS = 3
KRX_RETRY_DELAY_SECONDS = 0.5


class MarketDataUnavailableError(RuntimeError):
    """No usable KRX market rows were available for one candidate date."""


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
    """Fetch one KRX date, retrying only transient errors or empty payloads."""
    last_reason = "KRX 응답 행이 없습니다."

    for attempt in range(1, KRX_REQUEST_MAX_ATTEMPTS + 1):
        try:
            response = requests.get(
                KRX_DAILY_TRADE_URL,
                headers={"AUTH_KEY": get_krx_api_key()},
                params={"basDd": market_date},
                timeout=30,
            )
            response.raise_for_status()
            rows = response.json().get("OutBlock_1", [])
            if rows:
                return rows
            last_reason = "KRX 응답이 비어 있습니다."
        except (requests.RequestException, ValueError) as error:
            last_reason = f"KRX 요청 실패: {error}"

        if attempt < KRX_REQUEST_MAX_ATTEMPTS:
            time.sleep(KRX_RETRY_DELAY_SECONDS * attempt)

    raise MarketDataUnavailableError(f"{market_date}: {last_reason}")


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
    max_lookback_days: int = 31,
    require_all: bool = True,
) -> tuple[str, dict[str, dict]]:
    candidate_date = start_date or date.today()
    first_date = candidate_date
    reasons: list[str] = []

    for _ in range(max_lookback_days):
        market_date = candidate_date.strftime("%Y%m%d")
        try:
            snapshots = get_market_snapshots(stock_codes, market_date)
        except MarketDataUnavailableError as error:
            reasons.append(str(error))
            candidate_date -= timedelta(days=1)
            continue

        if snapshots and (
            not require_all
            or all(stock_code in snapshots for stock_code in stock_codes)
        ):
            return market_date, snapshots

        if snapshots:
            missing_count = len(stock_codes) - len(snapshots)
            reasons.append(f"{market_date}: 대상 종목 시세 {missing_count}개 누락")
        else:
            reasons.append(f"{market_date}: 대상 종목 시세가 없습니다.")

        candidate_date -= timedelta(days=1)

    checked_end_date = (first_date - timedelta(days=max_lookback_days - 1)).strftime(
        "%Y%m%d"
    )
    reason_summary = "; ".join(reasons[-5:]) or "KRX 데이터가 없습니다."
    raise RuntimeError(
        "최근 거래일의 KRX 시세를 찾지 못했습니다. "
        f"조회 범위={first_date.strftime('%Y%m%d')}~{checked_end_date}, "
        f"탐색일수={max_lookback_days}, 사유={reason_summary}"
    )


def get_top_kospi_stocks(
    market_date: str,
    limit: int | None = 20,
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

    ranked_stocks = sorted(
        stocks,
        key=lambda item: item["market_cap"],
        reverse=True,
    )
    return ranked_stocks if limit is None else ranked_stocks[:limit]
