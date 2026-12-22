from typing import Dict, List


def generate_match_explanation(
    student_name: str,
    event_title: str,
    event_subcategory: str,
    matched_skills: List[str],
    missing_skills: List[str],
    unverified_skills: List[str],
    experience_details: Dict,
    is_eligible: bool,
    eligibility_issues: List[str],
    is_available: bool,
) -> str:
    parts: List[str] = []
    rel_count = experience_details.get("relevant_verified_count", 0)
    total_ver = experience_details.get("total_verified_count", 0)
    subcats = experience_details.get("relevant_subcategories", [])

    if rel_count > 0:
        sub_label = ", ".join(subcats[:3]) if subcats else event_subcategory
        parts.append(
            f"Recommended for {event_title} because {student_name} has {rel_count} verified "
            f"relevant {sub_label} {'activity' if rel_count == 1 else 'activities'} "
            f"({total_ver} total verified)"
        )
    elif total_ver > 0:
        parts.append(
            f"{student_name} has {total_ver} verified {'activity' if total_ver == 1 else 'activities'}, "
            f"though limited direct {event_subcategory} history"
        )
    else:
        parts.append(f"{student_name} has no verified activity history yet for {event_subcategory}")

    if matched_skills:
        verified_only = [s for s in matched_skills if s not in unverified_skills]
        if verified_only:
            parts.append(f"verified skills in {', '.join(verified_only[:4])}")
        if unverified_skills:
            parts.append(f"self-declared (unverified) skills in {', '.join(unverified_skills[:3])}")

    if missing_skills:
        parts.append(f"missing required skills: {', '.join(missing_skills[:3])}")

    if not is_eligible and eligibility_issues:
        parts.append(f"eligibility note: {'; '.join(eligibility_issues)}")
    elif not is_available:
        parts.append("currently marked unavailable for events")

    return ". ".join(parts) + "."
