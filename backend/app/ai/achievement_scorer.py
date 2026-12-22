from app.ai.experience_analyzer import achievement_tier_value


def score_achievement(achievement_text: str) -> float:
    """Compute a normalized 0..100 achievement score for reporting and ranking."""
    base = achievement_tier_value(achievement_text) * 100.0
    return round(min(100.0, base), 2)
