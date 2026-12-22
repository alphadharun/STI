from typing import Dict, List, Tuple

PROFICIENCY_WEIGHT: Dict[str, float] = {
    "Beginner": 0.45,
    "Intermediate": 0.70,
    "Advanced": 0.90,
    "Expert": 1.00,
}


def evaluate_skills(
    required_skills: List[str],
    student_skills: List[Dict],
) -> Tuple[float, List[str], List[str], List[str]]:
    """
    Compare event required skills against student's skill records.
    Returns (score_0_to_100, matched_verified_or_declared, missing, unverified).
    Verified skills receive full credit; self-declared skills receive 0.55x credit.
    """
    if not required_skills:
        verified_count = sum(1 for s in student_skills if s.get("verification_status") == "Verified")
        base = min(100.0, 50.0 + verified_count * 10.0)
        return round(base, 2), [], [], []

    student_map = {s["name"].strip().lower(): s for s in student_skills if s.get("name")}
    matched: List[str] = []
    missing: List[str] = []
    unverified: List[str] = []
    total_credit = 0.0

    for req in required_skills:
        key = req.strip().lower()
        found = student_map.get(key)
        if not found:
            # Soft substring match for compound skill names
            for skey, sval in student_map.items():
                if key in skey or skey in key:
                    found = sval
                    break

        if not found:
            missing.append(req)
            continue

        prof_factor = PROFICIENCY_WEIGHT.get(found.get("proficiency", "Intermediate"), 0.7)
        status = found.get("verification_status", "Self-Declared")
        if status == "Verified":
            total_credit += 1.0 * prof_factor
            matched.append(req)
        else:
            total_credit += 0.55 * prof_factor
            matched.append(req)
            unverified.append(req)

    score = min(100.0, (total_credit / max(1, len(required_skills))) * 100.0)
    return round(score, 2), matched, missing, unverified
