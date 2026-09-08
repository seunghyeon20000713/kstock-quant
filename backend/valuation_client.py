import os
from pathlib import Path

import requests

from metric_collection_errors import DataUnavailableError


DART_FINANCIAL_STATEMENT_URL = (
    "https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json"
)

DART_KEY_NAMES = (
    "DART_API_KEY",
    "OPENDART_API_KEY",
    "OPEN_DART_API_KEY",
)


def get_dart_api_key() -> str:
    for key_name in DART_KEY_NAMES:
        api_key = os.getenv(key_name)

        if api_key:
            return api_key

    env_path = Path(__file__).resolve().parent.parent / ".env"

    for line in env_path.read_text(encoding="utf-8").splitlines():
        for key_name in DART_KEY_NAMES:
            if line.startswith(f"{key_name}="):
                return line.split("=", 1)[1].strip()

    raise RuntimeError(".env 파일에서 OpenDART API 키를 찾지 못했습니다.")


def parse_amount(value: str | None) -> float | None:
    if not value:
        return None

    cleaned = value.replace(",", "").strip()

    if cleaned in {"-", ""}:
        return None

    return float(cleaned)


def find_amount(
    rows: list[dict],
    account_ids: set[str],
    account_names: set[str],
) -> float | None:
    for row in rows:
        if row.get("account_id") in account_ids:
            return parse_amount(row.get("thstrm_amount"))

    for row in rows:
        if row.get("account_nm") in account_names:
            return parse_amount(row.get("thstrm_amount"))

    return None


def get_annual_valuation_inputs(
    corp_code: str,
    business_year: str,
) -> dict:
    for financial_statement_type in ("CFS", "OFS"):
        response = requests.get(
            DART_FINANCIAL_STATEMENT_URL,
            params={
                "crtfc_key": get_dart_api_key(),
                "corp_code": corp_code,
                "bsns_year": business_year,
                "reprt_code": "11011",
                "fs_div": financial_statement_type,
            },
            timeout=30,
        )
        response.raise_for_status()

        payload = response.json()

        if payload.get("status") != "000":
            continue

        rows = payload.get("list", [])

        eps = find_amount(
            rows,
            {
                "ifrs-full_BasicEarningsLossPerShare",
                "ifrs-full_BasicAndDilutedEarningsLossPerShare",
            },
            {
                "기본주당이익",
                "주당순이익",
            },
        )

        total_equity = find_amount(
            rows,
            {"ifrs-full_Equity"},
            {"자본총계"},
        )

        if eps is not None and total_equity is not None:
            return {
                "eps": eps,
                "total_equity": total_equity,
                "financial_statement_type": financial_statement_type,
            }

    raise DataUnavailableError(
        f"{corp_code}: OpenDART에서 EPS 또는 자본총계를 찾지 못했습니다."
    )
