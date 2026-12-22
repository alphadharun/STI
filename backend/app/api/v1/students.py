from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_roles, write_audit_log
from app.database.session import get_db
from app.models import (
    Department,
    Event,
    EventAllocation,
    EventInvitation,
    Student,
    StudentActivity,
    StudentSkill,
    User,
)

router = APIRouter(prefix="/students", tags=["Students"])


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    bio: Optional[str] = None
    phone: Optional[str] = None
    section: Optional[str] = None
    academic_year: Optional[int] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    cgpa: Optional[float] = None
    is_available: Optional[bool] = None
    availability_notes: Optional[str] = None


def _profile_completion(st: Student) -> int:
    checks = [
        bool(st.user.full_name if st.user else False),
        bool(st.register_number),
        bool(st.department_id),
        bool(st.bio and len(st.bio.strip()) > 10),
        bool(st.linkedin_url),
        bool(st.github_url),
        bool(st.phone or st.portfolio_url),
        len(st.skills or []) >= 2,
        len(st.activities or []) >= 1,
    ]
    return int(round((sum(checks) / len(checks)) * 100))


def serialize_student(st: Student, include_details: bool = False) -> dict:
    activities = st.activities or []
    verified_acts = [a for a in activities if a.official_status == "Faculty Verified"]
    pending_acts = [a for a in activities if a.official_status in ("Submitted", "Under Review", "Resubmission Required")]
    skills = st.skills or []

    base = {
        "id": st.id,
        "user_id": st.user_id,
        "full_name": st.user.full_name if st.user else "",
        "email": st.user.email if st.user else "",
        "register_number": st.register_number,
        "department_id": st.department_id,
        "department_code": st.department.code if st.department else None,
        "department_name": st.department.name if st.department else None,
        "course": st.course,
        "academic_year": st.academic_year,
        "section": st.section,
        "bio": st.bio,
        "phone": st.phone,
        "linkedin_url": st.linkedin_url,
        "github_url": st.github_url,
        "portfolio_url": st.portfolio_url,
        "cgpa": st.cgpa,
        "is_available": st.is_available,
        "availability_notes": st.availability_notes,
        "profile_completion": _profile_completion(st),
        "total_activities": len(activities),
        "verified_activities": len(verified_acts),
        "pending_activities": len(pending_acts),
        "total_skills": len(skills),
        "verified_skills": sum(1 for s in skills if s.verification_status == "Verified"),
        "skills_summary": [
            {
                "id": sk.id,
                "skill_id": sk.skill_id,
                "name": sk.skill.name if sk.skill else "",
                "category_type": sk.skill.category_type if sk.skill else "TECHNICAL",
                "proficiency": sk.proficiency,
                "verification_status": sk.verification_status,
            }
            for sk in skills
        ],
    }
    if include_details:
        base["activities"] = [
            {
                "id": a.id,
                "title": a.title,
                "category_type": a.category_type,
                "subcategory": a.subcategory,
                "organizer": a.organizer,
                "event_date": a.event_date.isoformat() if a.event_date else None,
                "achievement": a.achievement,
                "official_status": a.official_status,
                "ai_status": a.ai_status,
                "skills_demonstrated": a.skills_demonstrated or [],
            }
            for a in sorted(activities, key=lambda x: x.event_date, reverse=True)
        ]
    return base


@router.get("/me/dashboard")
def student_dashboard(current_user: User = Depends(require_roles(["STUDENT"])), db: Session = Depends(get_db)):
    st = (
        db.query(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.department),
            joinedload(Student.skills).joinedload(StudentSkill.skill),
            joinedload(Student.activities),
        )
        .filter(Student.user_id == current_user.id)
        .first()
    )
    if not st:
        raise HTTPException(status_code=404, detail="Student profile not found")

    upcoming_events = db.query(Event).filter(Event.status == "Published").order_by(Event.event_date.asc()).limit(5).all()
    invitations_count = (
        db.query(EventInvitation)
        .filter(EventInvitation.student_id == st.id, EventInvitation.status == "Pending")
        .count()
    )
    allocations_count = db.query(EventAllocation).filter(EventAllocation.student_id == st.id).count()

    data = serialize_student(st, include_details=True)
    return {
        "profile": data,
        "stats": {
            "profile_completion": data["profile_completion"],
            "total_activities": data["total_activities"],
            "verified_achievements": data["verified_activities"],
            "pending_verification": data["pending_activities"],
            "registered_skills": data["total_skills"],
            "verified_skills": data["verified_skills"],
            "upcoming_events": db.query(Event).filter(Event.status == "Published").count(),
            "pending_invitations": invitations_count,
            "allocated_events": allocations_count,
        },
        "upcoming_events": [
            {
                "id": e.id,
                "title": e.title,
                "category_type": e.category_type,
                "subcategory": e.subcategory,
                "event_date": e.event_date.isoformat(),
                "application_deadline": e.application_deadline.isoformat(),
                "available_positions": e.available_positions,
            }
            for e in upcoming_events
        ],
    }


@router.get("/me/profile")
def get_my_profile(current_user: User = Depends(require_roles(["STUDENT"])), db: Session = Depends(get_db)):
    st = (
        db.query(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.department),
            joinedload(Student.skills).joinedload(StudentSkill.skill),
            joinedload(Student.activities),
        )
        .filter(Student.user_id == current_user.id)
        .first()
    )
    if not st:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return serialize_student(st, include_details=True)


@router.put("/me/profile")
def update_my_profile(
    payload: UpdateProfileRequest,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student profile not found")

    if payload.full_name is not None and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()
    for field in [
        "bio", "phone", "section", "academic_year",
        "linkedin_url", "github_url", "portfolio_url",
        "cgpa", "is_available", "availability_notes",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(st, field, val)

    write_audit_log(db, "PROFILE_UPDATED", "student", st.id, actor=current_user)
    db.commit()
    db.refresh(st)
    return serialize_student(st, include_details=False)


@router.get("")
def list_students(
    search: Optional[str] = Query(None),
    department_code: Optional[str] = Query(None),
    academic_year: Optional[int] = Query(None),
    skill: Optional[str] = Query(None),
    category_type: Optional[str] = Query(None),
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    q = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.department),
        joinedload(Student.skills).joinedload(StudentSkill.skill),
        joinedload(Student.activities),
    )
    if department_code:
        dept = db.query(Department).filter(Department.code == department_code.upper()).first()
        if dept:
            q = q.filter(Student.department_id == dept.id)
    if academic_year:
        q = q.filter(Student.academic_year == academic_year)

    students = q.all()
    out: List[dict] = []
    for st in students:
        item = serialize_student(st, include_details=False)
        if search:
            s_low = search.lower()
            hay = f"{item['full_name']} {item['register_number']} {item['email']} {item['department_code'] or ''}".lower()
            if s_low not in hay:
                continue
        if skill:
            sk_low = skill.lower()
            if not any(sk_low in sk["name"].lower() for sk in item["skills_summary"]):
                continue
        if category_type:
            if not any(a.category_type == category_type for a in (st.activities or [])):
                continue
        out.append(item)
    return {"items": out, "total": len(out)}


@router.get("/leaderboard")
def student_leaderboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Public-safe ranked leaderboard computed strictly from real Faculty Verified activities & verified skills."""
    students = (
        db.query(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.skills).joinedload(StudentSkill.skill),
            joinedload(Student.activities),
        )
        .all()
    )
    rows = []
    for st in students:
        verified_acts = [a for a in (st.activities or []) if a.official_status == "Faculty Verified"]
        verified_skills = sum(1 for s in (st.skills or []) if s.verification_status == "Verified")
        points = 0
        wins = 0
        for a in verified_acts:
            ach = (a.achievement or "").lower()
            if "1st" in ach or "winner" in ach or "gold" in ach:
                points += 30
                wins += 1
            elif "runner" in ach or "2nd" in ach or "silver" in ach:
                points += 22
            elif "3rd" in ach or "bronze" in ach or "finalist" in ach:
                points += 18
            else:
                points += 10
        points += verified_skills * 5

        rows.append({
            "student_id": st.id,
            "full_name": st.user.full_name if st.user else "",
            "register_number": st.register_number,
            "academic_year": st.academic_year,
            "section": st.section,
            "verified_activities": len(verified_acts),
            "verified_skills": verified_skills,
            "wins": wins,
            "points": points,
            "is_me": st.user_id == current_user.id,
        })

    rows.sort(key=lambda r: (r["points"], r["wins"], r["verified_activities"]), reverse=True)
    for idx, row in enumerate(rows, start=1):
        row["rank"] = idx
    return {"items": rows, "total": len(rows)}


@router.get("/{student_id}")
def get_student_detail(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    st = (
        db.query(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.department),
            joinedload(Student.skills).joinedload(StudentSkill.skill),
            joinedload(Student.activities),
        )
        .filter(Student.id == student_id)
        .first()
    )
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")
    # Students can only view their own private profile
    if current_user.primary_role == "STUDENT" and st.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return serialize_student(st, include_details=True)
