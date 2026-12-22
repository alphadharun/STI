from datetime import date, timedelta

from app.ai.certificate_analyzer import analyze_certificate_submission
from app.ai.ranking_engine import rank_candidates_for_event
from app.ai.skill_matcher import evaluate_skills
from app.ai.team_recommender import recommend_teams


def _sample_students():
    today = date.today()
    return [
        {
            "id": "stu-ctf",
            "full_name": "CTF Specialist",
            "register_number": "23CYB001",
            "department_code": "CYB",
            "academic_year": 3,
            "section": "A",
            "is_available": True,
            "skills": [
                {"name": "Cybersecurity", "proficiency": "Expert", "verification_status": "Verified"},
                {"name": "Web Exploitation", "proficiency": "Advanced", "verification_status": "Verified"},
            ],
            "activities": [
                {
                    "title": f"CTF Event {i}",
                    "category_type": "TECHNICAL",
                    "subcategory": "CTF",
                    "achievement": "1st Place Winner",
                    "event_date": today - timedelta(days=30 * (i + 1)),
                    "official_status": "Faculty Verified",
                    "skills_demonstrated": ["Cybersecurity", "Web Exploitation"],
                }
                for i in range(4)
            ],
        },
        {
            "id": "stu-hack",
            "full_name": "Hackathon Builder",
            "register_number": "23CSE002",
            "department_code": "CSE",
            "academic_year": 3,
            "section": "A",
            "is_available": True,
            "skills": [
                {"name": "React", "proficiency": "Expert", "verification_status": "Verified"},
                {"name": "FastAPI", "proficiency": "Advanced", "verification_status": "Verified"},
                {"name": "Python", "proficiency": "Expert", "verification_status": "Verified"},
            ],
            "activities": [
                {
                    "title": f"Hackathon {i}",
                    "category_type": "TECHNICAL",
                    "subcategory": "Hackathons",
                    "achievement": "1st Place Winner",
                    "event_date": today - timedelta(days=20 * (i + 1)),
                    "official_status": "Faculty Verified",
                    "skills_demonstrated": ["React", "FastAPI", "Python"],
                }
                for i in range(8)
            ],
        },
        {
            "id": "stu-unverified",
            "full_name": "Self Declared Only",
            "register_number": "23CSE003",
            "department_code": "CSE",
            "academic_year": 1,
            "section": "B",
            "is_available": True,
            "skills": [
                {"name": "Cybersecurity", "proficiency": "Expert", "verification_status": "Self-Declared"},
                {"name": "Web Exploitation", "proficiency": "Advanced", "verification_status": "Self-Declared"},
            ],
            "activities": [],
        },
    ]


def test_category_relevance_beats_raw_achievement_count():
    ctf_event = {
        "title": "Campus CTF",
        "category_type": "TECHNICAL",
        "subcategory": "CTF",
        "required_skills": ["Cybersecurity", "Web Exploitation"],
        "department_restrictions": ["CYB", "CSE"],
        "academic_year_restrictions": [2, 3, 4],
    }
    ranked = rank_candidates_for_event(ctf_event, _sample_students())
    assert ranked[0]["student_id"] == "stu-ctf"
    assert ranked[0]["overall_score"] > ranked[1]["overall_score"]


def test_eligibility_evaluated_separately_and_flagged():
    event = {
        "title": "Senior CTF",
        "category_type": "TECHNICAL",
        "subcategory": "CTF",
        "required_skills": ["Cybersecurity"],
        "department_restrictions": ["CYB"],
        "academic_year_restrictions": [3, 4],
    }
    ranked = rank_candidates_for_event(event, _sample_students())
    ineligible = next(r for r in ranked if r["student_id"] == "stu-unverified")
    assert ineligible["is_eligible"] is False
    assert len(ineligible["eligibility_issues"]) >= 1
    assert "eligibility note" in ineligible["explanation"].lower()


def test_unverified_skills_discounted_and_flagged():
    verified_score, _, _, unv_v = evaluate_skills(
        ["Cybersecurity"], [{"name": "Cybersecurity", "proficiency": "Expert", "verification_status": "Verified"}]
    )
    self_score, _, _, unv_s = evaluate_skills(
        ["Cybersecurity"], [{"name": "Cybersecurity", "proficiency": "Expert", "verification_status": "Self-Declared"}]
    )
    assert verified_score > self_score
    assert unv_v == []
    assert unv_s == ["Cybersecurity"]


def test_fairness_floor_for_skill_only_students():
    event = {
        "title": "Web Security Intro",
        "category_type": "TECHNICAL",
        "subcategory": "CTF",
        "required_skills": ["Cybersecurity", "Web Exploitation"],
    }
    ranked = rank_candidates_for_event(event, _sample_students())
    skill_only = next(r for r in ranked if r["student_id"] == "stu-unverified")
    assert skill_only["skills_score"] > 0
    assert skill_only["overall_score"] > 0


def test_configurable_weights_alter_score():
    event = {
        "title": "Intro CTF",
        "category_type": "TECHNICAL",
        "subcategory": "CTF",
        "required_skills": ["Cybersecurity"],
    }
    students = _sample_students()
    exp_heavy = rank_candidates_for_event(
        event, students, weights={"experience": 0.80, "skills": 0.10, "achievements": 0.05, "recency": 0.03, "reliability": 0.02}
    )
    skill_heavy = rank_candidates_for_event(
        event, students, weights={"experience": 0.05, "skills": 0.85, "achievements": 0.05, "recency": 0.03, "reliability": 0.02}
    )
    exp_u = next(r for r in exp_heavy if r["student_id"] == "stu-unverified")
    sk_u = next(r for r in skill_heavy if r["student_id"] == "stu-unverified")
    assert sk_u["overall_score"] > exp_u["overall_score"]


def test_duplicate_certificate_flagged_never_auto_approved():
    res = analyze_certificate_submission(
        title="National CTF",
        organizer="IIT",
        event_date_str="2026-11-10",
        has_file=True,
        filename="ctf_cert.pdf",
        external_url=None,
        duplicate_match=True,
    )
    assert res["ai_status"] == "Duplicate Suspected"
    assert res["confidence"] > 0.8


def test_team_recommender_assigns_complementary_roles():
    event = {
        "title": "Grand Hackathon",
        "category_type": "TECHNICAL",
        "subcategory": "Hackathons",
        "required_skills": ["React", "FastAPI", "Python"],
    }
    students = _sample_students()
    ranked = rank_candidates_for_event(event, students)
    teams = recommend_teams("Hackathons", ranked, {s["id"]: s for s in students}, team_size=3, num_teams=1)
    assert len(teams) == 1
    assert len(teams[0]["members"]) == 3
    roles = {m["assigned_role"] for m in teams[0]["members"]}
    assert len(roles) == 3
