from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.ai import DEFAULT_WEIGHTS, rank_candidates_for_event, recommend_teams
from app.api.deps import require_roles, write_audit_log
from app.database.session import get_db
from app.models import AIConfiguration, Event, MatchingResult, Student, StudentSkill, User

router = APIRouter(prefix="/matching", tags=["AI Matching"])


class CompareCandidatesRequest(BaseModel):
    event_id: str
    student_ids: List[str]


class RecommendTeamsRequest(BaseModel):
    event_id: str
    team_size: int = 4
    num_teams: int = 1


def _load_weights(db: Session) -> dict:
    cfg = db.query(AIConfiguration).filter(AIConfiguration.key == "default").first()
    if not cfg:
        return dict(DEFAULT_WEIGHTS)
    return {
        "experience": cfg.weight_experience,
        "skills": cfg.weight_skills,
        "achievements": cfg.weight_achievements,
        "recency": cfg.weight_recency,
        "reliability": cfg.weight_reliability,
    }


def _load_students_payload(db: Session) -> List[dict]:
    students = (
        db.query(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.department),
            joinedload(Student.skills).joinedload(StudentSkill.skill),
            joinedload(Student.activities),
        )
        .all()
    )
    payload = []
    for st in students:
        payload.append({
            "id": st.id,
            "full_name": st.user.full_name if st.user else "",
            "register_number": st.register_number,
            "department_code": st.department.code if st.department else None,
            "department_name": st.department.name if st.department else None,
            "academic_year": st.academic_year,
            "section": st.section,
            "is_available": st.is_available,
            "skills": [
                {
                    "name": sk.skill.name if sk.skill else "",
                    "proficiency": sk.proficiency,
                    "verification_status": sk.verification_status,
                }
                for sk in (st.skills or [])
            ],
            "activities": [
                {
                    "title": a.title,
                    "category_type": a.category_type,
                    "subcategory": a.subcategory,
                    "achievement": a.achievement,
                    "event_date": a.event_date,
                    "official_status": a.official_status,
                    "skills_demonstrated": a.skills_demonstrated or [],
                }
                for a in (st.activities or [])
            ],
        })
    return payload


def _event_to_dict(ev: Event) -> dict:
    return {
        "id": ev.id,
        "title": ev.title,
        "category_type": ev.category_type,
        "subcategory": ev.subcategory,
        "required_skills": ev.required_skills or [],
        "department_restrictions": ev.department_restrictions or [],
        "academic_year_restrictions": ev.academic_year_restrictions or [],
    }


@router.post("/run/{event_id}")
def run_matching_for_event(
    event_id: str,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")

    weights = _load_weights(db)
    students_payload = _load_students_payload(db)
    ranked = rank_candidates_for_event(_event_to_dict(ev), students_payload, weights=weights)

    # Persist snapshot to matching_results
    db.query(MatchingResult).filter(MatchingResult.event_id == ev.id).delete()
    for r in ranked:
        db.add(
            MatchingResult(
                event_id=ev.id,
                student_id=r["student_id"],
                rank=r["rank"],
                overall_score=r["overall_score"],
                experience_score=r["experience_score"],
                skills_score=r["skills_score"],
                achievements_score=r["achievements_score"],
                recency_score=r["recency_score"],
                reliability_score=r["reliability_score"],
                is_eligible=r["is_eligible"],
                eligibility_issues=r["eligibility_issues"],
                matched_skills=r["matched_skills"],
                missing_skills=r["missing_skills"],
                unverified_skills=r["unverified_skills"],
                explanation=r["explanation"],
                weights_snapshot=r["weights_snapshot"],
            )
        )
    write_audit_log(
        db,
        "AI_MATCHING_RUN",
        "event",
        ev.id,
        actor=current_user,
        details={"event_title": ev.title, "candidates_evaluated": len(ranked), "weights": weights},
    )
    db.commit()
    return {
        "event": _event_to_dict(ev),
        "weights": weights,
        "advisory_notice": "AI rankings assist faculty decision-making and never automatically finalize student selection.",
        "results": ranked,
    }


@router.post("/compare")
def compare_candidates(
    payload: CompareCandidatesRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == payload.event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    weights = _load_weights(db)
    students_payload = _load_students_payload(db)
    ranked = rank_candidates_for_event(_event_to_dict(ev), students_payload, weights=weights)
    selected = [r for r in ranked if r["student_id"] in set(payload.student_ids)]
    return {"event": _event_to_dict(ev), "candidates": selected}


@router.post("/recommend-teams")
def get_team_recommendations(
    payload: RecommendTeamsRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == payload.event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    weights = _load_weights(db)
    students_payload = _load_students_payload(db)
    ranked = rank_candidates_for_event(_event_to_dict(ev), students_payload, weights=weights)
    by_id = {s["id"]: s for s in students_payload}
    teams = recommend_teams(
        event_subcategory=ev.subcategory,
        ranked_candidates=ranked,
        students_by_id=by_id,
        team_size=max(2, min(6, payload.team_size)),
        num_teams=max(1, min(4, payload.num_teams)),
    )
    return {"event": _event_to_dict(ev), "recommended_teams": teams}
