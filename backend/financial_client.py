import httpx

from config import DART_API_KEY
from metric_collection_errors import DataUnavailableError


FINANCIAL_INDEX_URL = "https://opendart.fss.or.kr/api/fnlttSinglIndx.json"

NO_DATA_STATUS_CODES = {"013"}
NO_DATA_MESSAGES = (
    "조회된 데이타가 없습니다",
    "조회된 데이터가 없습니다",
    "조회된 데이터가 존재하지 않습니다",
    "조회 결과가 없습니다",
    "no data",
    "no records",
)


def is_no_data_response(status: object, message: object) -> bool:
    if str(status or "").strip() in NO_DATA_STATUS_CODES:
        return True

    normalized_message = str(message or "").strip().lower()
    return any(
        no_data_message in normalized_message
        for no_data_message in NO_DATA_MESSAGES
    )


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
        if is_no_data_response(data.get("status"), data.get("message")):
            raise DataUnavailableError(
                f"OpenDART 재무지표 무데이터 응답: {data.get('message')}"
            )
        raise RuntimeError(
            f"OpenDART 재무지표 조회 실패: {data.get('message')}"
        )

    return data.get("list", [])
