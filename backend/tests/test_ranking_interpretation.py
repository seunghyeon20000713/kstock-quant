from ranking_interpretation import add_ranking_interpretation, get_score_grade


def test_score_grade_boundaries():
    assert get_score_grade(70) == "우수"
    assert get_score_grade(50) == "양호"
    assert get_score_grade(30) == "관찰"
    assert get_score_grade(29.9) == "주의"


def test_ranking_interpretation_adds_extremes_and_risk_warnings():
    interpreted = add_ranking_interpretation(
        {
            "total_score": 72.5,
            "quality_score": 75.0,
            "value_score": 20.0,
            "momentum_component": 50.0,
            "per": 120.0,
            "roe": 0.0,
            "momentum_score": -20.0,
        }
    )

    assert interpreted["score_grade"] == "우수"
    assert interpreted["strongest_factor"] == "품질"
    assert interpreted["weakest_factor"] == "가치"
    assert interpreted["risk_warnings"] == [
        "밸류에이션 해석 주의",
        "수익성 주의",
        "최근 주가 흐름 주의",
    ]


def test_ranking_interpretation_has_no_warnings_for_eligible_metrics():
    interpreted = add_ranking_interpretation(
        {
            "total_score": 45.0,
            "quality_score": 40.0,
            "value_score": 60.0,
            "momentum_component": 50.0,
            "per": 12.0,
            "roe": 8.0,
            "momentum_score": -19.9,
        }
    )

    assert interpreted["score_grade"] == "관찰"
    assert interpreted["strongest_factor"] == "가치"
    assert interpreted["weakest_factor"] == "품질"
    assert interpreted["risk_warnings"] == []
