from corp_code_client import get_corp_codes_by_stock_code
from market_client import get_top_kospi_stocks


PREFERRED_STOCK_SUFFIX = "우"


def get_top_kospi_universe(
    market_date: str,
    limit: int = 20,
) -> list[dict]:
    corp_codes = get_corp_codes_by_stock_code()
    candidates = get_top_kospi_stocks(
        market_date,
        limit=limit * 2,
    )

    universe = []

    for stock in candidates:
        if stock["company"].endswith(PREFERRED_STOCK_SUFFIX):
            continue

        dart_company = corp_codes.get(stock["stock_code"])

        if dart_company is None:
            continue

        universe.append(
            {
                "corp_code": dart_company["corp_code"],
                "stock_code": stock["stock_code"],
                "company": dart_company["company"],
                "market": stock["market"],
            }
        )

        if len(universe) == limit:
            break

    return universe