import httpx

from config import DART_API_KEY


FINANCIAL_INDEX_URL = "https://opendart.fss.or.kr/api/fnlttSinglIndx.json"


def get_profitability_indicators(
    corp_code: str,
    business_year: str,
) -> list[dict]:
    response = httpx.get(
        FINANCIAL_INDEX_URL,
        params={
            "crtfc_key": DART_API_KEY,
            "corp_code": corp_code,
            "bsns_year": business_year,
            "reprt_code": "11011",
            "idx_cl_code": "M210000",
        },
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()

    if data.get("status") != "000":
        raise RuntimeError(
            f"OpenDART 재무지표 조회 실패: {data.get('message')}"
        )

    return data.get("list", [])