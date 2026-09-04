from quant_scoring import calculate_rankings


sample_metrics = [
    {
        "company": "삼성전자",
        "stock_code": "005930",
        "roe": 12.0,
        "per": 15.0,
        "pbr": 1.4,
        "momentum_score": 70.0,
    },
    {
        "company": "SK하이닉스",
        "stock_code": "000660",
        "roe": 18.0,
        "per": 10.0,
        "pbr": 1.8,
        "momentum_score": 90.0,
    },
    {
        "company": "현대차",
        "stock_code": "005380",
        "roe": 9.0,
        "per": 6.0,
        "pbr": 0.8,
        "momentum_score": 60.0,
    },
]

rankings = calculate_rankings(sample_metrics)

for rank, item in enumerate(rankings, start=1):
    print(
        f"{rank}위 | {item['company']} | "
        f"종합 점수 {item['total_score']}"
    )