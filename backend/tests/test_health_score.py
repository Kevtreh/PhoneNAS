from app.health_score import score


def test_score_missing_and_explanation() -> None:
    assert score({})["score"] is None
    result = score(
        {
            "cpu": {"usage_percent": 20},
            "storage": {"used_percent": 90},
            "thermal": {"max_celsius": 60},
            "memory": {"used_bytes": 50, "total_bytes": 100},
        }
    )
    assert result == {
        "score": 50,
        "cpu": 80,
        "storage": 10,
        "thermal": 60,
        "memory": 50,
        "available_components": 4,
    }
    assert score({"cpu": {"usage_percent": float("nan")}})["score"] is None
