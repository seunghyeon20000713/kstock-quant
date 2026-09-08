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

def test_quant_scores_and_sorting():
    assert [item["stock_code"] for item in rankings] == [
        "000660",
        "005930",
        "005380",
    ]
    assert rankings[0]["total_score"] == 75.0
    assert rankings[1]["total_score"] == 41.7
    assert rankings[2]["total_score"] == 33.3
