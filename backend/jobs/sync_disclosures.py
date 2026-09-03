from dart_client import get_recent_disclosures
from disclosure_repository import save_disclosures


def main():
    data = get_recent_disclosures()

    disclosures = [
        {
            "company": item.get("corp_name"),
            "stock_code": item.get("stock_code"),
            "report_name": item.get("report_nm"),
            "received_at": item.get("rcept_dt"),
        }
        for item in data.get("list", [])
    ]

    saved_count = save_disclosures(disclosures)

    print(f"OpenDART 공시 {len(disclosures)}건 확인")
    print(f"새로 저장한 공시 {saved_count}건")


if __name__ == "__main__":
    main()