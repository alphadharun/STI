from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, notify_user, require_roles, write_audit_log
from app.database.session import get_db
from app.models import (
    Evaluation,
    Event,
    EventAllocation,
    EventApplication,
    EventCategory,
    EventInvitation,
    FileMetadata,
    Student,
    StudentActivity,
    User,
)

router = APIRouter(prefix="/events", tags=["Events"])


class CreateEventRequest(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=3)
    category_type: str = Field(default="TECHNICAL")
    subcategory: str = Field(min_length=2, max_length=120)
    organizer: str = Field(min_length=2, max_length=255)
    event_date: date
    application_deadline: date
    location: str = Field(default="College Campus")
    poster_url: Optional[str] = None
    required_skills: List[str] = Field(default_factory=list)
    required_experience: Optional[str] = None
    eligibility_conditions: Optional[str] = None
    department_restrictions: List[str] = Field(default_factory=list)
    academic_year_restrictions: List[int] = Field(default_factory=list)
    participation_type: str = Field(default="Individual")
    min_team_size: int = Field(default=1, ge=1)
    max_team_size: int = Field(default=1, ge=1)
    available_positions: int = Field(default=10, ge=1)
    status: str = Field(default="Published")


class ApplyEventRequest(BaseModel):
    statement: Optional[str] = None


class RespondInvitationRequest(BaseModel):
    status: str  # Accepted or Declined


def serialize_event(e: Event, db: Session, student_id: Optional[str] = None) -> dict:
    apps_count = db.query(EventApplication).filter(EventApplication.event_id == e.id).count()
    alloc_count = db.query(EventAllocation).filter(EventAllocation.event_id == e.id).count()
    my_app = None
    if student_id:
        app_row = (
            db.query(EventApplication)
            .filter(EventApplication.event_id == e.id, EventApplication.student_id == student_id)
            .first()
        )
        if app_row:
            my_app = app_row.status

    return {
        "id": e.id,
        "title": e.title,
        "description": e.description,
        "category_type": e.category_type,
        "subcategory": e.subcategory,
        "organizer": e.organizer,
        "event_date": e.event_date.isoformat(),
        "application_deadline": e.application_deadline.isoformat(),
        "location": e.location,
        "poster_url": e.poster_url,
        "required_skills": e.required_skills or [],
        "required_experience": e.required_experience,
        "eligibility_conditions": e.eligibility_conditions,
        "department_restrictions": e.department_restrictions or [],
        "academic_year_restrictions": e.academic_year_restrictions or [],
        "participation_type": e.participation_type,
        "min_team_size": e.min_team_size,
        "max_team_size": e.max_team_size,
        "available_positions": e.available_positions,
        "status": e.status,
        "is_demo": e.is_demo,
        "applications_count": apps_count,
        "allocated_count": alloc_count,
        "my_application_status": my_app,
    }


@router.get("/poster/{file_id}")
def get_event_poster(file_id: str, db: Session = Depends(get_db)):
    """Serve uploaded event poster images (public event flyers only)."""
    meta = db.query(FileMetadata).filter(FileMetadata.id == file_id).first()
    if not meta or not (meta.content_type or "").startswith("image/"):
        raise HTTPException(status_code=404, detail="Event poster image not found")
    return FileResponse(path=meta.storage_path, media_type=meta.content_type)


@router.get("/categories")
def list_event_categories(
    category_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(EventCategory).filter(EventCategory.is_active == True)
    if category_type:
        q = q.filter(EventCategory.category_type == category_type.upper())
    cats = q.order_by(EventCategory.name.asc()).all()
    return {"items": [{"id": c.id, "name": c.name, "category_type": c.category_type} for c in cats]}


@router.get("")
def list_events(
    search: Optional[str] = Query(None),
    category_type: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    student_id = None
    if current_user.primary_role == "STUDENT":
        st = db.query(Student).filter(Student.user_id == current_user.id).first()
        student_id = st.id if st else None

    q = db.query(Event)
    if current_user.primary_role == "STUDENT" and not status_filter:
        q = q.filter(Event.status == "Published")
    elif status_filter:
        q = q.filter(Event.status == status_filter)
    if category_type:
        q = q.filter(Event.category_type == category_type.upper())

    rows = q.order_by(Event.event_date.asc()).all()
    items = [serialize_event(e, db, student_id=student_id) for e in rows]
    if search:
        s_low = search.lower()
        items = [it for it in items if s_low in f"{it['title']} {it['subcategory']} {it['description']}".lower()]
    return {"items": items, "total": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_event(
    payload: CreateEventRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    if payload.application_deadline > payload.event_date:
        raise HTTPException(status_code=400, detail="Application deadline must be on or before the event date")
    ec = db.query(EventCategory).filter(EventCategory.name == payload.subcategory).first()
    ev = Event(
        title=payload.title.strip(),
        description=payload.description.strip(),
        category_type=payload.category_type.upper(),
        category_id=ec.id if ec else None,
        subcategory=payload.subcategory.strip(),
        organizer=payload.organizer.strip(),
        event_date=payload.event_date,
        application_deadline=payload.application_deadline,
        location=payload.location.strip(),
        poster_url=payload.poster_url,
        required_skills=payload.required_skills,
        required_experience=payload.required_experience,
        eligibility_conditions=payload.eligibility_conditions,
        department_restrictions=[d.upper() for d in payload.department_restrictions],
        academic_year_restrictions=payload.academic_year_restrictions,
        participation_type=payload.participation_type,
        min_team_size=payload.min_team_size,
        max_team_size=max(payload.min_team_size, payload.max_team_size),
        available_positions=payload.available_positions,
        status=payload.status,
        created_by_user_id=current_user.id,
        is_demo=False,
    )
    db.add(ev)
    write_audit_log(db, "EVENT_CREATED", "event", ev.id, actor=current_user, details={"title": ev.title})
    db.commit()
    db.refresh(ev)
    return serialize_event(ev, db)


@router.post("/{event_id}/apply", status_code=status.HTTP_201_CREATED)
def apply_to_event(
    event_id: str,
    payload: ApplyEventRequest,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev or ev.status != "Published":
        raise HTTPException(status_code=404, detail="Event not available for applications")
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student profile not found")
    existing = (
        db.query(EventApplication)
        .filter(EventApplication.event_id == ev.id, EventApplication.student_id == st.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="You have already applied to this event")

    app_row = EventApplication(
        event_id=ev.id,
        student_id=st.id,
        statement=payload.statement,
        status="Applied",
    )
    db.add(app_row)
    notify_user(
        db,
        current_user.id,
        "Application Submitted",
        f"Your application for '{ev.title}' has been submitted.",
        category="event",
        action_url="/student/applications",
    )
    db.commit()
    return {"id": app_row.id, "event_id": ev.id, "status": app_row.status}


@router.get("/my/applications")
def list_my_applications(current_user: User = Depends(require_roles(["STUDENT"])), db: Session = Depends(get_db)):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        return {"items": []}
    rows = db.query(EventApplication).filter(EventApplication.student_id == st.id).all()
    out = []
    for r in rows:
        ev = db.query(Event).filter(Event.id == r.event_id).first()
        if not ev:
            continue
        out.append({
            "id": r.id,
            "event_id": ev.id,
            "event_title": ev.title,
            "category_type": ev.category_type,
            "subcategory": ev.subcategory,
            "event_date": ev.event_date.isoformat(),
            "statement": r.statement,
            "status": r.status,
            "applied_at": r.created_at.isoformat() if r.created_at else None,
        })
    return {"items": out}


@router.get("/my/invitations")
def list_my_invitations(current_user: User = Depends(require_roles(["STUDENT"])), db: Session = Depends(get_db)):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        return {"items": []}
    rows = db.query(EventInvitation).filter(EventInvitation.student_id == st.id).all()
    out = []
    for r in rows:
        ev = db.query(Event).filter(Event.id == r.event_id).first()
        if not ev:
            continue
        out.append({
            "id": r.id,
            "event_id": ev.id,
            "event_title": ev.title,
            "category_type": ev.category_type,
            "subcategory": ev.subcategory,
            "event_date": ev.event_date.isoformat(),
            "location": ev.location,
            "role_label": r.role_label,
            "message": r.message,
            "status": r.status,
            "invited_at": r.created_at.isoformat() if r.created_at else None,
        })
    return {"items": out}


@router.post("/invitations/{invitation_id}/respond")
def respond_invitation(
    invitation_id: str,
    payload: RespondInvitationRequest,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    if payload.status not in ("Accepted", "Declined"):
        raise HTTPException(status_code=400, detail="Status must be Accepted or Declined")
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    inv = (
        db.query(EventInvitation)
        .filter(EventInvitation.id == invitation_id, EventInvitation.student_id == st.id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Invitation not found")
    inv.status = payload.status
    inv.responded_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": inv.id, "status": inv.status}


@router.get("/my/participation-history")
def my_participation_history(current_user: User = Depends(require_roles(["STUDENT"])), db: Session = Depends(get_db)):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        return {"items": []}
    items = []

    # Include all completely verified (Faculty Verified) activities in History
    verified_acts = (
        db.query(StudentActivity)
        .filter(StudentActivity.student_id == st.id, StudentActivity.official_status == "Faculty Verified")
        .all()
    )
    for act in verified_acts:
        items.append({
            "id": f"act-{act.id}",
            "source": "Activity",
            "event_title": act.title,
            "subcategory": act.subcategory,
            "event_date": act.event_date.isoformat() if act.event_date else None,
            "role_label": act.participation_type,
            "status": act.official_status,
            "outcome": act.achievement,
            "feedback": act.official_remarks or f"Verified activity ({act.organizer}).",
        })

    # Include event allocations & evaluations
    allocs = db.query(EventAllocation).filter(EventAllocation.student_id == st.id).all()
    for a in allocs:
        ev = db.query(Event).filter(Event.id == a.event_id).first()
        evl = db.query(Evaluation).filter(Evaluation.event_id == a.event_id, Evaluation.student_id == st.id).first()
        items.append({
            "id": f"alloc-{a.id}",
            "source": "Event",
            "event_title": ev.title if ev else "",
            "subcategory": ev.subcategory if ev else "",
            "event_date": ev.event_date.isoformat() if ev else None,
            "role_label": a.role_label,
            "status": a.status,
            "outcome": evl.outcome if evl else None,
            "feedback": evl.feedback if evl else None,
        })

    items.sort(key=lambda x: x.get("event_date") or "", reverse=True)
    return {"items": items}
