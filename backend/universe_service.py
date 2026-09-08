from corp_code_client import get_corp_codes_by_stock_code
from market_client import get_top_kospi_stocks


PREFERRED_STOCK_SUFFIXES = ("우", "우B", "우C")


def get_kospi_universe_candidates(market_date: str) -> list[dict]:
    corp_codes = get_corp_codes_by_stock_code()
    candidates = get_top_kospi_stocks(market_date, limit=None)

    universe = []
    seen_stock_codes: set[str] = set()

    for stock in candidates:
        stock_code = stock["stock_code"]
        if stock_code in seen_stock_codes:
            continue
        seen_stock_codes.add(stock_code)

        if stock["company"].endswith(PREFERRED_STOCK_SUFFIXES):
            continue

        dart_company = corp_codes.get(stock_code)

        if dart_company is None:
            continue

        universe.append(
            {
                "corp_code": dart_company["corp_code"],
                "stock_code": stock_code,
                "company": dart_company["company"],
                "market": stock["market"],
            }
        )

    return universe


def get_top_kospi_universe(
    market_date: str,
    limit: int = 20,
) -> list[dict]:
    return get_kospi_universe_candidates(market_date)[:limit]
