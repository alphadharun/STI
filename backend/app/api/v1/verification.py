from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.api.deps import notify_user, require_roles, write_audit_log
from app.api.v1.activities import serialize_activity
from app.database.session import get_db
from app.models import (
    AIConfiguration,
    Achievement,
    Student,
    StudentActivity,
    User,
    VerificationHistory,
)

router = APIRouter(prefix="/verification", tags=["Verification"])


class VerificationDecisionRequest(BaseModel):
    action: str  # Faculty Verified, Rejected, Resubmission Required, Under Review
    remarks: Optional[str] = None


@router.get("/queue")
def get_verification_queue(
    official_status: Optional[str] = Query(None),
    ai_status: Optional[str] = Query(None),
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    q = db.query(StudentActivity).options(
        joinedload(StudentActivity.student).joinedload(Student.user),
        joinedload(StudentActivity.student).joinedload(Student.department),
        joinedload(StudentActivity.evidence_items),
        joinedload(StudentActivity.verification_history),
    )
    if official_status:
        q = q.filter(StudentActivity.official_status == official_status)
    if ai_status:
        q = q.filter(StudentActivity.ai_status == ai_status)
    rows = q.order_by(StudentActivity.submission_date.desc()).all()
    items = []
    for r in rows:
        d = serialize_activity(r)
        d["history"] = [
            {
                "id": h.id,
                "reviewer_name": h.reviewer_name,
                "reviewer_role": h.reviewer_role,
                "action": h.action,
                "previous_status": h.previous_status,
                "new_status": h.new_status,
                "remarks": h.remarks,
                "created_at": h.created_at.isoformat() if h.created_at else None,
            }
            for h in sorted(r.verification_history or [], key=lambda x: x.created_at, reverse=True)
        ]
        items.append(d)
    return {"items": items, "total": len(items)}


@router.post("/{activity_id}/decision")
def decide_verification(
    activity_id: str,
    payload: VerificationDecisionRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    allowed = {
        "Under Review",
        "Rejected",
        "Resubmission Required",
        "Faculty Verified",
    }
    if payload.action not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {', '.join(sorted(allowed))}")

    if payload.action in ("Rejected", "Resubmission Required") and not (payload.remarks and payload.remarks.strip()):
        raise HTTPException(status_code=400, detail="Remarks are required when rejecting or requesting resubmission")

    act = (
        db.query(StudentActivity)
        .options(joinedload(StudentActivity.student))
        .filter(StudentActivity.id == activity_id)
        .first()
    )
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")

    prev = act.official_status
    act.official_status = payload.action
    act.official_remarks = payload.remarks
    act.verified_by_user_id = current_user.id
    act.verified_at = datetime.now(timezone.utc)

    db.add(
        VerificationHistory(
            activity_id=act.id,
            reviewer_user_id=current_user.id,
            reviewer_name=current_user.full_name,
            reviewer_role=current_user.primary_role,
            action=payload.action,
            previous_status=prev,
            new_status=payload.action,
            remarks=payload.remarks or f"Status updated to {payload.action}.",
        )
    )

    if payload.action == "Faculty Verified":
        existing_ach = db.query(Achievement).filter(Achievement.activity_id == act.id).first()
        if not existing_ach:
            db.add(
                Achievement(
                    student_id=act.student_id,
                    activity_id=act.id,
                    title=act.title,
                    category_type=act.category_type,
                    subcategory=act.subcategory,
                    award_level=act.achievement,
                    points=20.0,
                    achieved_date=act.event_date,
                    is_verified=True,
                )
            )

    if act.student:
        notify_user(
            db,
            act.student.user_id,
            f"Activity {payload.action}",
            f"Your activity '{act.title}' was updated to {payload.action}. {payload.remarks or ''}".strip(),
            category="verification",
            action_url="/student/verification",
        )

    write_audit_log(
        db,
        "ACTIVITY_VERIFICATION_DECISION",
        "student_activity",
        act.id,
        actor=current_user,
        details={"previous": prev, "new": payload.action, "remarks": payload.remarks},
    )
    db.commit()
    return {
        "id": act.id,
        "official_status": act.official_status,
        "official_remarks": act.official_remarks,
        "verified_by": current_user.full_name,
    }
