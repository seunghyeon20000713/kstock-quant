import io
import logging
import time
import zipfile
from datetime import date, timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

import httpx

from config import DART_API_KEY


DART_LIST_URL = "https://opendart.fss.or.kr/api/list.json"
DART_CORP_CODE_URL = "https://opendart.fss.or.kr/api/corpCode.xml"
DISCLOSURE_PAGE_SIZE = 100
MAX_REQUEST_ATTEMPTS = 3
RETRY_BASE_SECONDS = 1

logger = logging.getLogger(__name__)


def get_disclosure_page(
    start_date: date,
    end_date: date,
    page_no: int,
) -> dict:
    """Fetch one OpenDART disclosure page with bounded exponential retries."""
    params = {
        "crtfc_key": DART_API_KEY,
        "bgn_de": start_date.strftime("%Y%m%d"),
        "end_de": end_date.strftime("%Y%m%d"),
        "page_no": page_no,
        "page_count": DISCLOSURE_PAGE_SIZE,
    }

    for attempt in range(1, MAX_REQUEST_ATTEMPTS + 1):
        try:
            response = httpx.get(
                DART_LIST_URL,
                params=params,
                timeout=20,
            )
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            if attempt == MAX_REQUEST_ATTEMPTS:
                raise RuntimeError(
                    f"OpenDART 공시 페이지 {page_no} 요청 실패"
                ) from error

            delay = RETRY_BASE_SECONDS * (2 ** (attempt - 1))
            logger.warning(
                "OpenDART 공시 페이지 %s 요청 실패 (%s/%s): %s. %s초 후 재시도",
                page_no,
                attempt,
                MAX_REQUEST_ATTEMPTS,
                error,
                delay,
            )
            time.sleep(delay)

    raise AssertionError("unreachable")


def get_disclosures_since(
    start_date: date,
    end_date: date | None = None,
) -> list[dict]:
    """Return every disclosure page in the requested date range."""
    end_date = end_date or date.today()
    first_page = get_disclosure_page(start_date, end_date, page_no=1)
    status = first_page.get("status")

    if status == "013":
        return []
    if status != "000":
        raise RuntimeError(
            f"OpenDART 공시 조회 실패: {first_page.get('message', status)}"
        )

    try:
        total_pages = int(first_page.get("total_page", 1))
    except (TypeError, ValueError) as error:
        raise RuntimeError("OpenDART 공시 응답의 total_page가 올바르지 않습니다.") from error

    disclosures = list(first_page.get("list", []))
    for page_no in range(2, total_pages + 1):
        page = get_disclosure_page(start_date, end_date, page_no=page_no)
        if page.get("status") != "000":
            raise RuntimeError(
                f"OpenDART 공시 페이지 {page_no} 조회 실패: "
                f"{page.get('message', page.get('status'))}"
            )
        disclosures.extend(page.get("list", []))

    return disclosures


def get_recent_disclosures() -> dict:
    today = date.today()
    start_date = today - timedelta(days=7)

    return {
        "status": "000",
        "list": get_disclosures_since(start_date, today),
    }


def get_listed_stocks() -> list[dict]:
    query = urlencode({"crtfc_key": DART_API_KEY})
    request = Request(
        f"{DART_CORP_CODE_URL}?{query}",
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/zip",
        },
    )

    with urlopen(request, timeout=120) as response:
        zip_content = response.read()

    with zipfile.ZipFile(io.BytesIO(zip_content)) as archive:
        xml_content = archive.read("CORPCODE.xml")

    root = ElementTree.fromstring(xml_content)
    stocks = []

    for item in root.findall("list"):
        stock_code = item.findtext("stock_code", "").strip()

        if not stock_code:
            continue

        stocks.append(
            {
                "corp_code": item.findtext("corp_code", "").strip(),
                "stock_code": stock_code,
                "company": item.findtext("corp_name", "").strip(),
                "market": None,
            }
        )

    return stocks
