import io
import zipfile
import xml.etree.ElementTree as element_tree

import requests

from valuation_client import get_dart_api_key


DART_CORP_CODE_URL = "https://opendart.fss.or.kr/api/corpCode.xml"


def get_corp_codes_by_stock_code() -> dict[str, dict]:
    response = requests.get(
        DART_CORP_CODE_URL,
        params={"crtfc_key": get_dart_api_key()},
        timeout=60,
    )
    response.raise_for_status()

    archive = zipfile.ZipFile(io.BytesIO(response.content))
    xml_filename = archive.namelist()[0]
    xml_content = archive.read(xml_filename)

    root = element_tree.fromstring(xml_content)
    companies = {}

    for item in root.findall("list"):
        stock_code = (item.findtext("stock_code") or "").strip()

        if not stock_code:
            continue

        companies[stock_code] = {
            "corp_code": (item.findtext("corp_code") or "").strip(),
            "company": (item.findtext("corp_name") or "").strip(),
        }

    return companies