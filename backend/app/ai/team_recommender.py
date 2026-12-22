from typing import Dict, List


ROLE_TEMPLATES: Dict[str, List[Dict[str, object]]] = {
    "ctf": [
        {"role": "Web Exploitation", "keywords": ["web", "owasp", "cybersecurity", "ctf", "ethical hacking", "networking"]},
        {"role": "Cryptography", "keywords": ["cryptography", "python", "mathematics", "cybersecurity", "ctf"]},
        {"role": "Reverse Engineering", "keywords": ["c++", "reverse", "cybersecurity", "ctf", "linux", "programming"]},
        {"role": "Network Security", "keywords": ["networking", "cybersecurity", "cloud", "linux", "ctf"]},
        {"role": "Digital Forensics", "keywords": ["forensics", "cybersecurity", "python", "data science", "ctf"]},
    ],
    "hackathon": [
        {"role": "Frontend", "keywords": ["react", "web development", "typescript", "ui/ux", "javascript"]},
        {"role": "Backend", "keywords": ["python", "fastapi", "java", "database management", "cloud computing", "networking"]},
        {"role": "AI/ML", "keywords": ["artificial intelligence", "machine learning", "data science", "python"]},
        {"role": "UI/UX", "keywords": ["ui/ux", "design", "photography", "web development"]},
        {"role": "Presentation", "keywords": ["public speaking", "communication", "leadership", "entrepreneurship", "debate"]},
    ],
    "default": [
        {"role": "Team Lead", "keywords": ["leadership", "event management", "communication"]},
        {"role": "Core Specialist", "keywords": ["python", "web development", "cybersecurity", "data science"]},
        {"role": "Strategy & Pitch", "keywords": ["public speaking", "debate", "writing", "entrepreneurship"]},
        {"role": "Operations & Support", "keywords": ["teamwork", "volunteering", "event management"]},
    ],
}


def recommend_teams(
    event_subcategory: str,
    ranked_candidates: List[Dict],
    students_by_id: Dict[str, Dict],
    team_size: int = 4,
    num_teams: int = 1,
) -> List[Dict]:
    """Recommend complementary teams based on role coverage and AI match score."""
    sub_low = (event_subcategory or "").lower()
    if "ctf" in sub_low or "cyber" in sub_low:
        template = ROLE_TEMPLATES["ctf"]
    elif "hack" in sub_low or "project" in sub_low or "innovation" in sub_low:
        template = ROLE_TEMPLATES["hackathon"]
    else:
        template = ROLE_TEMPLATES["default"]

    roles = template[: max(2, min(team_size, len(template)))]
    pool = [c for c in ranked_candidates if c.get("is_eligible") and c.get("is_available")]
    if len(pool) < team_size:
        pool = list(ranked_candidates)

    used_ids = set()
    teams: List[Dict] = []

    for t_idx in range(1, num_teams + 1):
        members: List[Dict] = []
        for slot in roles:
            best = None
            best_fit = -1.0
            slot_keywords = [k.lower() for k in slot["keywords"]]
            for cand in pool:
                sid = cand["student_id"]
                if sid in used_ids:
                    continue
                stu = students_by_id.get(sid, {})
                skill_names = [s["name"].lower() for s in (stu.get("skills") or [])]
                verified_bonus = sum(
                    1.0 if s.get("verification_status") == "Verified" else 0.5
                    for s in (stu.get("skills") or [])
                    if any(k in s["name"].lower() or s["name"].lower() in k for k in slot_keywords)
                )
                role_fit = min(100.0, verified_bonus * 28.0 + cand["overall_score"] * 0.55)
                if role_fit > best_fit:
                    best_fit = role_fit
                    best = cand

            if best:
                used_ids.add(best["student_id"])
                members.append({
                    "student_id": best["student_id"],
                    "full_name": best["full_name"],
                    "department_code": best.get("department_code"),
                    "assigned_role": slot["role"],
                    "role_fit_score": round(best_fit, 1),
                    "overall_score": best["overall_score"],
                    "is_leader": len(members) == 0,
                })

        if members:
            suitability = round(sum(m["role_fit_score"] for m in members) / len(members), 2)
            teams.append({
                "suggested_name": f"{event_subcategory} Squad {t_idx}",
                "suitability_score": suitability,
                "members": members,
            })

    return teams
