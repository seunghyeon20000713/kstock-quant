FACTOR_LABELS = {
    "quality_score": "품질",
    "value_score": "가치",
    "momentum_component": "모멘텀",
}


def get_score_grade(total_score: float) -> str:
    if total_score >= 70:
        return "우수"
    if total_score >= 50:
        return "양호"
    if total_score >= 30:
        return "관찰"
    return "주의"


def get_factor_extremes(ranking: dict) -> tuple[str | None, str | None]:
    factors = [
        (field, ranking.get(field))
        for field in FACTOR_LABELS
        if ranking.get(field) is not None
    ]
    if not factors:
        return None, None

    strongest = max(factors, key=lambda factor: factor[1])[0]
    weakest = min(factors, key=lambda factor: factor[1])[0]
    return FACTOR_LABELS[strongest], FACTOR_LABELS[weakest]


def get_risk_warnings(ranking: dict) -> list[str]:
    warnings: list[str] = []
    per = ranking.get("per")
    roe = ranking.get("roe")
    momentum_score = ranking.get("momentum_score")

    if per is None or per >= 100:
        warnings.append("밸류에이션 해석 주의")
    if roe is not None and roe <= 0:
        warnings.append("수익성 주의")
    if momentum_score is not None and momentum_score <= -20:
        warnings.append("최근 주가 흐름 주의")

    return warnings


def add_ranking_interpretation(ranking: dict) -> dict:
    strongest_factor, weakest_factor = get_factor_extremes(ranking)

    return {
        **ranking,
        "score_grade": get_score_grade(ranking["total_score"]),
        "strongest_factor": strongest_factor,
        "weakest_factor": weakest_factor,
        "risk_warnings": get_risk_warnings(ranking),
    }
