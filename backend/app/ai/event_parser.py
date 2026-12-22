from typing import Dict, List


def parse_event_requirements(event_dict: Dict) -> Dict:
    """Normalize event requirement metadata for the AI matching engine."""
    req_skills = [s.strip() for s in (event_dict.get("required_skills") or []) if s and s.strip()]
    depts = [d.strip().upper() for d in (event_dict.get("department_restrictions") or []) if d and d.strip()]
    years = [int(y) for y in (event_dict.get("academic_year_restrictions") or [])]
    return {
        "subcategory": (event_dict.get("subcategory") or "").strip(),
        "category_type": event_dict.get("category_type") or "TECHNICAL",
        "required_skills": req_skills,
        "department_restrictions": depts,
        "academic_year_restrictions": years,
    }
