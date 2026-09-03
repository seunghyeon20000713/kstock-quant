import io
import zipfile
from datetime import date, timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

import httpx

from config import DART_API_KEY


DART_LIST_URL = "https://opendart.fss.or.kr/api/list.json"
DART_CORP_CODE_URL = "https://opendart.fss.or.kr/api/corpCode.xml"


def get_recent_disclosures() -> dict:
    today = date.today()
    start_date = today - timedelta(days=7)

    response = httpx.get(
        DART_LIST_URL,
        params={
            "crtfc_key": DART_API_KEY,
            "bgn_de": start_date.strftime("%Y%m%d"),
            "end_de": today.strftime("%Y%m%d"),
            "page_count": 20,
        },
        timeout=20,
    )
    response.raise_for_status()

    return response.json()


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