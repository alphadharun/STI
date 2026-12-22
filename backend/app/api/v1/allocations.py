from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.api.deps import notify_user, require_roles, write_audit_log
from app.database.session import get_db
from app.models import (
    Attendance,
    Evaluation,
    Event,
    EventAllocation,
    EventInvitation,
    Student,
    Team,
    TeamMember,
    User,
)

router = APIRouter(prefix="/allocations", tags=["Allocations & Teams"])


class CreateAllocationRequest(BaseModel):
    event_id: str
    student_id: str
    role_label: Optional[str] = "Selected Participant"
    team_id: Optional[str] = None
    remarks: Optional[str] = None
    send_invitation: bool = True


class TeamMemberInput(BaseModel):
    student_id: str
    assigned_role: str = "Member"
    is_leader: bool = False


class CreateTeamRequest(BaseModel):
    event_id: str
    name: str = Field(min_length=2, max_length=150)
    notes: Optional[str] = None
    suitability_score: Optional[float] = None
    members: List[TeamMemberInput] = Field(default_factory=list)


class CreateEvaluationRequest(BaseModel):
    event_id: str
    student_id: str
    score: float = Field(ge=0, le=100)
    outcome: str = "Participated"
    feedback: Optional[str] = None


@router.get("")
def list_allocations(
    event_id: Optional[str] = Query(None),
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    q = db.query(EventAllocation)
    if event_id:
        q = q.filter(EventAllocation.event_id == event_id)
    rows = q.all()
    items = []
    for r in rows:
        ev = db.query(Event).filter(Event.id == r.event_id).first()
        st = db.query(Student).options(joinedload(Student.user), joinedload(Student.department)).filter(Student.id == r.student_id).first()
        inv = (
            db.query(EventInvitation)
            .filter(EventInvitation.event_id == r.event_id, EventInvitation.student_id == r.student_id)
            .first()
        )
        items.append({
            "id": r.id,
            "event_id": r.event_id,
            "event_title": ev.title if ev else "",
            "student_id": r.student_id,
            "student_name": st.user.full_name if st and st.user else "",
            "register_number": st.register_number if st else "",
            "department_code": st.department.code if st and st.department else "",
            "team_id": r.team_id,
            "role_label": r.role_label,
            "status": r.status,
            "invitation_status": inv.status if inv else "Not Invited",
            "remarks": r.remarks,
        })
    return {"items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
def allocate_student(
    payload: CreateAllocationRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == payload.event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    st = db.query(Student).filter(Student.id == payload.student_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")

    existing = (
        db.query(EventAllocation)
        .filter(EventAllocation.event_id == ev.id, EventAllocation.student_id == st.id)
        .first()
    )
    if existing:
        existing.role_label = payload.role_label
        existing.team_id = payload.team_id
        existing.remarks = payload.remarks
        existing.status = "Confirmed"
        alloc = existing
    else:
        alloc = EventAllocation(
            event_id=ev.id,
            student_id=st.id,
            team_id=payload.team_id,
            allocated_by_user_id=current_user.id,
            role_label=payload.role_label,
            status="Confirmed",
            remarks=payload.remarks,
        )
        db.add(alloc)

    if payload.send_invitation:
        inv = (
            db.query(EventInvitation)
            .filter(EventInvitation.event_id == ev.id, EventInvitation.student_id == st.id)
            .first()
        )
        if not inv:
            db.add(
                EventInvitation(
                    event_id=ev.id,
                    student_id=st.id,
                    invited_by_user_id=current_user.id,
                    role_label=payload.role_label,
                    message=payload.remarks or f"You have been selected for {ev.title}.",
                    status="Pending",
                )
            )
    notify_user(
        db,
        st.user_id,
        "Selected for Event",
        f"You were allocated to '{ev.title}' ({payload.role_label or 'Participant'}).",
        category="allocation",
        action_url="/student/invitations",
    )
    write_audit_log(
        db,
        "EVENT_ALLOCATED",
        "event_allocation",
        ev.id,
        actor=current_user,
        details={"student_id": st.id, "role": payload.role_label},
    )
    db.commit()
    return {"id": alloc.id, "event_id": ev.id, "student_id": st.id, "status": alloc.status}


@router.delete("/{allocation_id}")
def remove_allocation(
    allocation_id: str,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    alloc = db.query(EventAllocation).filter(EventAllocation.id == allocation_id).first()
    if not alloc:
        raise HTTPException(status_code=404, detail="Allocation not found")
    db.delete(alloc)
    write_audit_log(db, "ALLOCATION_REMOVED", "event_allocation", allocation_id, actor=current_user)
    db.commit()
    return {"deleted": True}


@router.get("/teams")
def list_teams(
    event_id: Optional[str] = Query(None),
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    q = db.query(Team).options(joinedload(Team.members))
    if event_id:
        q = q.filter(Team.event_id == event_id)
    teams = q.all()
    items = []
    for t in teams:
        ev = db.query(Event).filter(Event.id == t.event_id).first()
        members = []
        for m in t.members or []:
            st = db.query(Student).options(joinedload(Student.user), joinedload(Student.department)).filter(Student.id == m.student_id).first()
            members.append({
                "id": m.id,
                "student_id": m.student_id,
                "full_name": st.user.full_name if st and st.user else "",
                "department_code": st.department.code if st and st.department else "",
                "assigned_role": m.assigned_role,
                "is_leader": m.is_leader,
            })
        items.append({
            "id": t.id,
            "event_id": t.event_id,
            "event_title": ev.title if ev else "",
            "name": t.name,
            "status": t.status,
            "suitability_score": t.suitability_score,
            "notes": t.notes,
            "members": members,
        })
    return {"items": items}


@router.post("/teams", status_code=status.HTTP_201_CREATED)
def create_team(
    payload: CreateTeamRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == payload.event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    team = Team(
        event_id=ev.id,
        name=payload.name.strip(),
        status="Draft",
        suitability_score=payload.suitability_score,
        notes=payload.notes,
        created_by_user_id=current_user.id,
    )
    db.add(team)
    db.flush()
    for m in payload.members:
        db.add(TeamMember(team_id=team.id, student_id=m.student_id, assigned_role=m.assigned_role, is_leader=m.is_leader))
    write_audit_log(db, "TEAM_CREATED", "team", team.id, actor=current_user, details={"name": team.name})
    db.commit()
    return {"id": team.id, "name": team.name, "status": team.status}


@router.post("/teams/{team_id}/finalize")
def finalize_team(
    team_id: str,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    team = db.query(Team).options(joinedload(Team.members)).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    team.status = "Finalized"
    for m in team.members or []:
        st = db.query(Student).filter(Student.id == m.student_id).first()
        if st:
            notify_user(
                db,
                st.user_id,
                "Team Finalized",
                f"Your team '{team.name}' has been finalized with your role: {m.assigned_role}.",
                category="team",
                action_url="/student/invitations",
            )
    write_audit_log(db, "TEAM_FINALIZED", "team", team.id, actor=current_user, details={"name": team.name})
    db.commit()
    return {"id": team.id, "status": team.status}


@router.get("/evaluations")
def list_evaluations(
    event_id: Optional[str] = Query(None),
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    q = db.query(Evaluation)
    if event_id:
        q = q.filter(Evaluation.event_id == event_id)
    rows = q.all()
    out = []
    for r in rows:
        ev = db.query(Event).filter(Event.id == r.event_id).first()
        st = db.query(Student).options(joinedload(Student.user)).filter(Student.id == r.student_id).first()
        out.append({
            "id": r.id,
            "event_id": r.event_id,
            "event_title": ev.title if ev else "",
            "student_id": r.student_id,
            "student_name": st.user.full_name if st and st.user else "",
            "score": r.score,
            "outcome": r.outcome,
            "feedback": r.feedback,
        })
    return {"items": out}


@router.post("/evaluations", status_code=status.HTTP_201_CREATED)
def upsert_evaluation(
    payload: CreateEvaluationRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(Evaluation)
        .filter(Evaluation.event_id == payload.event_id, Evaluation.student_id == payload.student_id)
        .first()
    )
    if existing:
        existing.score = payload.score
        existing.outcome = payload.outcome
        existing.feedback = payload.feedback
        existing.evaluator_user_id = current_user.id
        evl = existing
    else:
        evl = Evaluation(
            event_id=payload.event_id,
            student_id=payload.student_id,
            evaluator_user_id=current_user.id,
            score=payload.score,
            outcome=payload.outcome,
            feedback=payload.feedback,
        )
        db.add(evl)
    db.commit()
    return {"id": evl.id, "score": evl.score, "outcome": evl.outcome}


class UpsertAttendanceRequest(BaseModel):
    event_id: str
    student_id: str
    status: str = "Present"  # Present, Absent, Excused
    notes: Optional[str] = None


@router.get("/attendance")
def list_attendance(
    event_id: Optional[str] = Query(None),
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    q = db.query(Attendance)
    if event_id:
        q = q.filter(Attendance.event_id == event_id)
    rows = q.all()
    items = []
    for r in rows:
        ev = db.query(Event).filter(Event.id == r.event_id).first()
        st = db.query(Student).options(joinedload(Student.user)).filter(Student.id == r.student_id).first()
        items.append({
            "id": r.id,
            "event_id": r.event_id,
            "event_title": ev.title if ev else "",
            "student_id": r.student_id,
            "student_name": st.user.full_name if st and st.user else "",
            "status": r.status,
            "notes": r.notes,
        })
    return {"items": items}


@router.post("/attendance", status_code=status.HTTP_201_CREATED)
def upsert_attendance(
    payload: UpsertAttendanceRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    if payload.status not in ("Present", "Absent", "Excused"):
        raise HTTPException(status_code=400, detail="Status must be Present, Absent, or Excused")
    existing = (
        db.query(Attendance)
        .filter(Attendance.event_id == payload.event_id, Attendance.student_id == payload.student_id)
        .first()
    )
    if existing:
        existing.status = payload.status
        existing.notes = payload.notes
        existing.marked_by_user_id = current_user.id
        att = existing
    else:
        att = Attendance(
            event_id=payload.event_id,
            student_id=payload.student_id,
            status=payload.status,
            notes=payload.notes,
            marked_by_user_id=current_user.id,
        )
        db.add(att)
    write_audit_log(db, "ATTENDANCE_MARKED", "attendance", payload.event_id, actor=current_user, details={"student_id": payload.student_id, "status": payload.status})
    db.commit()
    return {"id": att.id, "status": att.status}
