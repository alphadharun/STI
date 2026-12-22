from typing import Dict, List

from app.ai.experience_analyzer import analyze_experience_and_achievements
from app.ai.explanation_generator import generate_match_explanation
from app.ai.skill_matcher import evaluate_skills


DEFAULT_WEIGHTS = {
    "experience": 0.40,
    "skills": 0.25,
    "achievements": 0.20,
    "recency": 0.10,
    "reliability": 0.05,
}


def rank_candidates_for_event(
    event: Dict,
    students_payload: List[Dict],
    weights: Dict[str, float] | None = None,
) -> List[Dict]:
    """
    Evaluate and rank students for an event using explainable, event-specific weights.
    Mandatory eligibility is evaluated separately from the ranking score.
    """
    w = weights or DEFAULT_WEIGHTS
    w_sum = sum(w.values()) or 1.0
    norm_w = {k: v / w_sum for k, v in w.items()}

    dept_restrictions = [d.upper() for d in (event.get("department_restrictions") or [])]
    year_restrictions = [int(y) for y in (event.get("academic_year_restrictions") or [])]
    required_skills = list(event.get("required_skills") or [])

    results: List[Dict] = []

    for stu in students_payload:
        eligibility_issues: List[str] = []
        dept_code = (stu.get("department_code") or "").upper()
        if dept_restrictions and dept_code not in dept_restrictions:
            eligibility_issues.append(f"Department {dept_code or 'Unknown'} not in {', '.join(dept_restrictions)}")
        if year_restrictions and int(stu.get("academic_year") or 0) not in year_restrictions:
            eligibility_issues.append(
                f"Year {stu.get('academic_year')} not in {', '.join(str(y) for y in year_restrictions)}"
            )
        is_eligible = len(eligibility_issues) == 0
        is_available = bool(stu.get("is_available", True))

        skills_score, matched_skills, missing_skills, unverified_skills = evaluate_skills(
            required_skills, stu.get("skills") or []
        )
        exp_score, ach_score, rec_score, rel_score, exp_details = analyze_experience_and_achievements(
            event_subcategory=event.get("subcategory") or "",
            event_category_type=event.get("category_type") or "TECHNICAL",
            event_required_skills=required_skills,
            activities=stu.get("activities") or [],
        )

        overall = (
            exp_score * norm_w.get("experience", 0.40)
            + skills_score * norm_w.get("skills", 0.25)
            + ach_score * norm_w.get("achievements", 0.20)
            + rec_score * norm_w.get("recency", 0.10)
            + rel_score * norm_w.get("reliability", 0.05)
        )

        explanation = generate_match_explanation(
            student_name=stu.get("full_name") or "Student",
            event_title=event.get("title") or "Event",
            event_subcategory=event.get("subcategory") or "",
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            unverified_skills=unverified_skills,
            experience_details=exp_details,
            is_eligible=is_eligible,
            eligibility_issues=eligibility_issues,
            is_available=is_available,
        )

        results.append({
            "student_id": stu["id"],
            "full_name": stu.get("full_name"),
            "register_number": stu.get("register_number"),
            "department_code": stu.get("department_code"),
            "department_name": stu.get("department_name"),
            "academic_year": stu.get("academic_year"),
            "section": stu.get("section"),
            "is_available": is_available,
            "is_eligible": is_eligible,
            "eligibility_issues": eligibility_issues,
            "overall_score": round(overall, 2),
            "experience_score": exp_score,
            "skills_score": skills_score,
            "achievements_score": ach_score,
            "recency_score": rec_score,
            "reliability_score": rel_score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "unverified_skills": unverified_skills,
            "relevant_verified_count": exp_details["relevant_verified_count"],
            "total_verified_count": exp_details["total_verified_count"],
            "explanation": explanation,
            "weights_snapshot": {k: round(v, 3) for k, v in norm_w.items()},
        })

    # Eligible & available students first, then by overall score descending
    results.sort(key=lambda r: (r["is_eligible"], r["is_available"], r["overall_score"]), reverse=True)
    for idx, row in enumerate(results, start=1):
        row["rank"] = idx
    return results
