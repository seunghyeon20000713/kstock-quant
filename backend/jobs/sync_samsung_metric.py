from datetime import date

from financial_client import get_profitability_indicators
from metric_repository import save_stock_metric
from stock_repository import save_stocks


SAMSUNG_CORP_CODE = "00126380"
SAMSUNG_STOCK_CODE = "005930"
BUSINESS_YEAR = "2024"


def main():
    save_stocks(
        [
            {
                "corp_code": SAMSUNG_CORP_CODE,
                "stock_code": SAMSUNG_STOCK_CODE,
                "company": "삼성전자",
                "market": "KOSPI",
            }
        ]
    )

    indicators = get_profitability_indicators(
        SAMSUNG_CORP_CODE,
        BUSINESS_YEAR,
    )

    roe_item = next(
        (
            item
            for item in indicators
            if item.get("idx_nm") == "ROE"
            and item.get("idx_val")
        ),
        None,
    )

    if roe_item is None:
        raise RuntimeError("OpenDART 응답에서 ROE를 찾지 못했습니다.")

    metric = {
        "stock_code": SAMSUNG_STOCK_CODE,
        "measured_at": date.fromisoformat(roe_item["stlm_dt"]),
        "roe": float(roe_item["idx_val"]),
        "eps": None,
        "per": None,
        "pbr": None,
        "momentum_score": None,
        "total_score": None,
    }

    save_stock_metric(metric)

    print(
        f"삼성전자 {metric['measured_at']} "
        f"ROE {metric['roe']} 저장 완료"
    )


if __name__ == "__main__":
    main()
    