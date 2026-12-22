import csv
import io
from collections import Counter

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_roles
from app.database.session import get_db
from app.models import (
    Department,
    Event,
    EventAllocation,
    Faculty,
    Skill,
    Student,
    StudentActivity,
    StudentSkill,
    User,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def analytics_overview(
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    students = db.query(Student).options(joinedload(Student.department)).all()
    activities = db.query(StudentActivity).options(joinedload(StudentActivity.student).joinedload(Student.department)).all()
    skills = db.query(StudentSkill).options(joinedload(StudentSkill.skill)).all()
    events = db.query(Event).all()
    allocations = db.query(EventAllocation).all()
    faculty_count = db.query(Faculty).count()
    dept_count = db.query(Department).count()

    verified_statuses = {"Faculty Verified"}
    pending_statuses = {"Submitted", "Under Review", "Resubmission Required"}

    verified_count = sum(1 for a in activities if a.official_status in verified_statuses)
    pending_count = sum(1 for a in activities if a.official_status in pending_statuses)
    rejected_count = sum(1 for a in activities if a.official_status == "Rejected")

    tech_count = sum(1 for a in activities if a.category_type == "TECHNICAL")
    non_tech_count = sum(1 for a in activities if a.category_type == "NON_TECHNICAL")

    dept_counter = Counter()
    for a in activities:
        dcode = a.student.department.code if a.student and a.student.department else "Other"
        dept_counter[dcode] += 1

    dept_student_counter = Counter()
    for s in students:
        dcode = s.department.code if s.department else "Other"
        dept_student_counter[dcode] += 1

    skill_counter = Counter()
    for ss in skills:
        if ss.skill:
            skill_counter[ss.skill.name] += 1

    status_counter = Counter(a.official_status for a in activities)

    return {
        "kpis": {
            "total_students": len(students),
            "total_faculty": faculty_count,
            "total_departments": dept_count,
            "total_activities": len(activities),
            "verified_activities": verified_count,
            "pending_verifications": pending_count,
            "rejected_activities": rejected_count,
            "total_events": len(events),
            "active_events": sum(1 for e in events if e.status == "Published"),
            "allocated_students": len(allocations),
        },
        "charts": {
            "department_participation": [
                {"department": k, "activities": v, "students": dept_student_counter.get(k, 0)}
                for k, v in sorted(dept_student_counter.items())
            ],
            "category_split": [
                {"name": "Technical", "value": tech_count},
                {"name": "Non-Technical", "value": non_tech_count},
            ],
            "verification_breakdown": [
                {"status": k, "count": v}
                for k, v in status_counter.items()
            ],
            "top_skills": [
                {"skill": k, "count": v}
                for k, v in skill_counter.most_common(8)
            ],
        },
    }


@router.get("/export/activities.csv")
def export_activities_csv(
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    rows = db.query(StudentActivity).options(
        joinedload(StudentActivity.student).joinedload(Student.user),
        joinedload(StudentActivity.student).joinedload(Student.department),
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Student", "Register No", "Department", "Title", "Category", "Subcategory", "Organizer", "Event Date", "Achievement", "Official Status", "AI Status"])
    for a in rows:
        writer.writerow([
            a.student.user.full_name if a.student and a.student.user else "",
            a.student.register_number if a.student else "",
            a.student.department.code if a.student and a.student.department else "",
            a.title,
            a.category_type,
            a.subcategory,
            a.organizer,
            a.event_date.isoformat() if a.event_date else "",
            a.achievement,
            a.official_status,
            a.ai_status,
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sti_activities_report.csv"},
    )


@router.get("/export/allocations.csv")
def export_allocations_csv(
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    rows = db.query(EventAllocation).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Event", "Student", "Register No", "Department", "Role", "Allocation Status", "Remarks"])
    for a in rows:
        ev = db.query(Event).filter(Event.id == a.event_id).first()
        st = db.query(Student).options(joinedload(Student.user), joinedload(Student.department)).filter(Student.id == a.student_id).first()
        writer.writerow([
            ev.title if ev else "",
            st.user.full_name if st and st.user else "",
            st.register_number if st else "",
            st.department.code if st and st.department else "",
            a.role_label or "",
            a.status,
            a.remarks or "",
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sti_allocations_report.csv"},
    )
