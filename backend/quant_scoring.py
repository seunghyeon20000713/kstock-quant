def calculate_rankings(metrics: list[dict]) -> list[dict]:
    scored = [
        {
            **item,
            "quality_values": [],
            "value_values": [],
            "momentum_values": [],
        }
        for item in metrics
    ]

    score_rules = [
        ("roe", "quality_values", True),
        ("per", "value_values", False),
        ("pbr", "value_values", False),
        ("momentum_score", "momentum_values", True),
    ]

    for metric_name, score_list_name, higher_is_better in score_rules:
        eligible = [
            item
            for item in scored
            if item.get(metric_name) is not None
        ]

        ordered = sorted(
            eligible,
            key=lambda item: item[metric_name],
            reverse=higher_is_better,
        )

        total = len(ordered)

        for rank, item in enumerate(ordered):
            percentile = 100.0 if total <= 1 else 100.0 * (1 - rank / (total - 1))
            item[score_list_name].append(percentile)

    for item in scored:
        item["quality_score"] = (
            round(sum(item["quality_values"]) / len(item["quality_values"]), 1)
            if item["quality_values"]
            else None
        )
        item["value_score"] = (
            round(sum(item["value_values"]) / len(item["value_values"]), 1)
            if item["value_values"]
            else None
        )
        item["momentum_component"] = (
            round(sum(item["momentum_values"]) / len(item["momentum_values"]), 1)
            if item["momentum_values"]
            else None
        )

        components = [
            score
            for score in [
                item["quality_score"],
                item["value_score"],
                item["momentum_component"],
            ]
            if score is not None
        ]

        item["total_score"] = round(
            sum(components) / len(components),
            1,
        )

        del item["quality_values"]
        del item["value_values"]
        del item["momentum_values"]

    return sorted(scored, key=lambda item: item["total_score"], reverse=True)