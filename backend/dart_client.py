from datetime import date, timedelta

import httpx

from config import DART_API_KEY


DART_DISCLOSURE_URL = "https://opendart.fss.or.kr/api/list.json"


def get_recent_disclosures(days: int = 7) -> dict:
    end_date = date.today()
    start_date = end_date - timedelta(days=days)

    params = {
        "crtfc_key": DART_API_KEY,
        "bgn_de": start_date.strftime("%Y%m%d"),
        "end_de": end_date.strftime("%Y%m%d"),
        "page_count": 20,
    }

    response = httpx.get(DART_DISCLOSURE_URL, params=params, timeout=20.0)
    response.raise_for_status()

    return response.json()