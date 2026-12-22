from datetime import date
from typing import Dict, List, Tuple

from app.ai.semantic_matcher import semantic_overlap_score

VERIFIED_STATUSES = {"Faculty Verified"}

ACHIEVEMENT_POINTS: Dict[str, float] = {
    "winner": 1.0,
    "first": 1.0,
    "1st": 1.0,
    "gold": 1.0,
    "champion": 1.0,
    "runner": 0.85,
    "second": 0.85,
    "2nd": 0.85,
    "silver": 0.85,
    "third": 0.72,
    "3rd": 0.72,
    "bronze": 0.72,
    "finalist": 0.65,
    "top 10": 0.62,
    "best": 0.80,
    "special": 0.55,
    "participant": 0.35,
}


def achievement_tier_value(achievement_text: str) -> float:
    low = (achievement_text or "").lower()
    for token, val in ACHIEVEMENT_POINTS.items():
        if token in low:
            return val
    return 0.40


def analyze_experience_and_achievements(
    event_subcategory: str,
    event_category_type: str,
    event_required_skills: List[str],
    activities: List[Dict],
    reference_date: date | None = None,
) -> Tuple[float, float, float, float, Dict]:
    """
    Returns (experience_score, achievement_score, recency_score, reliability_score, details).
    All scores are in 0..100.
    Strongly rewards event-specific relevance (e.g., CTF experience for a CTF event)
    rather than raw total achievement counts.
    """
    ref = reference_date or date.today()
    if not activities:
        return 0.0, 0.0, 0.0, 50.0, {
            "relevant_verified_count": 0,
            "total_verified_count": 0,
            "relevant_subcategories": [],
        }

    verified = [a for a in activities if a.get("official_status") in VERIFIED_STATUSES]
    rejected_count = sum(1 for a in activities if a.get("official_status") == "Rejected")

    target_terms = [event_subcategory] + list(event_required_skills or [])
    relevant_weighted = 0.0
    relevant_verified_count = 0
    achievement_weighted = 0.0
    recency_weighted_sum = 0.0
    recency_total_weight = 0.0
    matched_subcats = set()

    for act in verified:
        act_sub = (act.get("subcategory") or "").strip()
        act_terms = [act_sub, act.get("title") or ""] + list(act.get("skills_demonstrated") or [])
        is_exact_subcat = act_sub.lower() == event_subcategory.lower()
        rel = 1.0 if is_exact_subcat else semantic_overlap_score(act_terms, target_terms)
        # Small credit if same broad category type (TECHNICAL vs NON_TECHNICAL), very low otherwise
        if act.get("category_type") == event_category_type:
            rel = max(rel, 0.12)
        else:
            rel = min(rel, 0.08)

        if rel >= 0.45:
            relevant_verified_count += 1
            matched_subcats.add(act_sub)

        relevant_weighted += rel
        tier = achievement_tier_value(act.get("achievement") or "")
        achievement_weighted += rel * tier

        act_date = act.get("event_date")
        if isinstance(act_date, str):
            try:
                act_date = date.fromisoformat(act_date)
            except ValueError:
                act_date = ref
        days_ago = max(0, (ref - act_date).days) if act_date else 365
        # Smooth decay over ~2 years
        rec = max(0.15, 1.0 - (days_ago / 730.0))
        recency_weighted_sum += rec * max(0.15, rel)
        recency_total_weight += max(0.15, rel)

    # Diminishing returns curve so depth matters without unbounded explosion
    exp_score = min(100.0, (relevant_weighted / 4.0) * 85.0 + min(15.0, relevant_verified_count * 3.0))
    ach_score = min(100.0, (achievement_weighted / 3.2) * 100.0)
    rec_score = (recency_weighted_sum / recency_total_weight) * 100.0 if recency_total_weight > 0 else 0.0

    decided = len(verified) + rejected_count
    reliability = (len(verified) / decided) * 100.0 if decided > 0 else 65.0

    details = {
        "relevant_verified_count": relevant_verified_count,
        "total_verified_count": len(verified),
        "relevant_subcategories": sorted(matched_subcats),
    }
    return round(exp_score, 2), round(ach_score, 2), round(rec_score, 2), round(reliability, 2), details
