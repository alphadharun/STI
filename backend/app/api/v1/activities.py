import hashlib
import os
import uuid
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.ai.certificate_analyzer import analyze_certificate_submission
from app.api.deps import get_current_user, notify_user, require_roles, write_audit_log
from app.core.config import get_settings
from app.database.session import get_db
from app.models import (
    ActivityCategory,
    ActivityEvidence,
    FileMetadata,
    Student,
    StudentActivity,
    User,
    VerificationHistory,
)

router = APIRouter(prefix="/activities", tags=["Activities"])
settings = get_settings()


class CreateActivityRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    category_type: str = Field(default="TECHNICAL")  # TECHNICAL / NON_TECHNICAL
    subcategory: str = Field(min_length=2, max_length=120)
    organizer: str = Field(min_length=2, max_length=255)
    event_date: date
    description: str = Field(min_length=5)
    participation_type: str = Field(default="Individual")
    achievement: str = Field(default="Participant")
    skills_demonstrated: List[str] = Field(default_factory=list)
    external_url: Optional[str] = None
    file_id: Optional[str] = None


def serialize_activity(act: StudentActivity) -> dict:
    return {
        "id": act.id,
        "student_id": act.student_id,
        "student_name": act.student.user.full_name if act.student and act.student.user else "",
        "register_number": act.student.register_number if act.student else "",
        "department_code": act.student.department.code if act.student and act.student.department else "",
        "title": act.title,
        "category_type": act.category_type,
        "subcategory": act.subcategory,
        "organizer": act.organizer,
        "event_date": act.event_date.isoformat() if act.event_date else None,
        "submission_date": act.submission_date.isoformat() if act.submission_date else None,
        "description": act.description,
        "participation_type": act.participation_type,
        "achievement": act.achievement,
        "skills_demonstrated": act.skills_demonstrated or [],
        "external_url": act.external_url,
        "official_status": act.official_status,
        "official_remarks": act.official_remarks,
        "ai_status": act.ai_status,
        "ai_confidence": act.ai_confidence,
        "ai_analysis": act.ai_analysis or {},
        "is_duplicate_suspected": act.is_duplicate_suspected,
        "evidence_count": len(act.evidence_items or []),
        "evidence_items": [
            {
                "id": ev.id,
                "label": ev.label,
                "evidence_type": ev.evidence_type,
                "url": ev.url or (f"/api/v1/files/{ev.file_id}" if ev.file_id else None),
                "file_id": ev.file_id,
            }
            for ev in (act.evidence_items or [])
        ],
    }


@router.get("/categories")
def list_activity_categories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cats = db.query(ActivityCategory).filter(ActivityCategory.is_active == True).order_by(ActivityCategory.name.asc()).all()
    return {
        "items": [
            {"id": c.id, "name": c.name, "category_type": c.category_type}
            for c in cats
        ]
    }


@router.post("/upload-evidence")
async def upload_evidence(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles(["STUDENT", "FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(settings.ALLOWED_UPLOAD_EXTENSIONS)}",
        )
    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB")

    sha = hashlib.sha256(content).hexdigest()
    duplicate_file = db.query(FileMetadata).filter(FileMetadata.sha256_hash == sha).first()
    stored_name = f"{uuid.uuid4()}{ext}"
    path = os.path.join(settings.UPLOAD_DIR, stored_name)
    with open(path, "wb") as f:
        f.write(content)

    meta = FileMetadata(
        owner_user_id=current_user.id,
        original_filename=file.filename or stored_name,
        stored_filename=stored_name,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        sha256_hash=sha,
        storage_path=path,
        is_private=True,
    )
    db.add(meta)
    db.commit()
    db.refresh(meta)
    return {
        "file_id": meta.id,
        "original_filename": meta.original_filename,
        "size_bytes": meta.size_bytes,
        "duplicate_file_detected": duplicate_file is not None,
    }


@router.get("")
def list_activities(
    search: Optional[str] = Query(None),
    category_type: Optional[str] = Query(None),
    official_status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(StudentActivity).options(
        joinedload(StudentActivity.student).joinedload(Student.user),
        joinedload(StudentActivity.student).joinedload(Student.department),
        joinedload(StudentActivity.evidence_items),
    )
    if current_user.primary_role == "STUDENT":
        st = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not st:
            return {"items": [], "total": 0}
        q = q.filter(StudentActivity.student_id == st.id)

    if category_type:
        q = q.filter(StudentActivity.category_type == category_type.upper())
    if official_status:
        q = q.filter(StudentActivity.official_status == official_status)

    rows = q.order_by(StudentActivity.submission_date.desc()).all()
    items = [serialize_activity(r) for r in rows]
    if search:
        s_low = search.lower()
        items = [
            it for it in items
            if s_low in f"{it['title']} {it['subcategory']} {it['organizer']} {it['student_name']}".lower()
        ]
    return {"items": items, "total": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: CreateActivityRequest,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student profile not found")

    # Duplicate detection (same student, similar title, same event date)
    dup = (
        db.query(StudentActivity)
        .filter(
            StudentActivity.student_id == st.id,
            StudentActivity.event_date == payload.event_date,
        )
        .all()
    )
    is_dup = any(d.title.strip().lower() == payload.title.strip().lower() for d in dup)

    file_meta = None
    if payload.file_id:
        file_meta = db.query(FileMetadata).filter(FileMetadata.id == payload.file_id).first()

    cat = db.query(ActivityCategory).filter(ActivityCategory.name == payload.subcategory).first()

    # Assistive AI check — NEVER auto-approves!
    ai_result = analyze_certificate_submission(
        title=payload.title,
        organizer=payload.organizer,
        event_date_str=payload.event_date.isoformat(),
        has_file=file_meta is not None,
        filename=file_meta.original_filename if file_meta else None,
        external_url=payload.external_url,
        duplicate_match=is_dup,
    )

    act = StudentActivity(
        student_id=st.id,
        title=payload.title.strip(),
        category_type=payload.category_type.upper(),
        category_id=cat.id if cat else None,
        subcategory=payload.subcategory.strip(),
        organizer=payload.organizer.strip(),
        event_date=payload.event_date,
        description=payload.description.strip(),
        participation_type=payload.participation_type,
        achievement=payload.achievement.strip(),
        skills_demonstrated=payload.skills_demonstrated,
        external_url=payload.external_url,
        official_status="Submitted",  # Strictly requires human faculty verification
        ai_status=ai_result["ai_status"],
        ai_confidence=ai_result["confidence"],
        ai_analysis=ai_result,
        is_duplicate_suspected=is_dup,
    )
    db.add(act)
    db.flush()

    if file_meta:
        db.add(
            ActivityEvidence(
                activity_id=act.id,
                file_id=file_meta.id,
                evidence_type="certificate",
                label=file_meta.original_filename,
            )
        )
    if payload.external_url:
        db.add(
            ActivityEvidence(
                activity_id=act.id,
                evidence_type="link",
                label="External Verification Link",
                url=payload.external_url,
            )
        )

    db.add(
        VerificationHistory(
            activity_id=act.id,
            reviewer_user_id=current_user.id,
            reviewer_name=current_user.full_name,
            reviewer_role="STUDENT",
            action="Submitted",
            previous_status=None,
            new_status="Submitted",
            remarks=f"Activity submitted. Advisory AI status: {ai_result['ai_status']}.",
        )
    )

    notify_user(
        db,
        current_user.id,
        "Activity Submitted",
        f"'{act.title}' was submitted. AI check: {ai_result['ai_status']}. Awaiting faculty verification.",
        category="activity",
        action_url="/student/verification",
    )
    write_audit_log(
        db,
        "ACTIVITY_SUBMITTED",
        "student_activity",
        act.id,
        actor=current_user,
        details={"title": act.title, "ai_status": ai_result["ai_status"]},
    )
    db.commit()
    db.refresh(act)
    return serialize_activity(act)


@router.delete("/{activity_id}")
def delete_activity(
    activity_id: str,
    current_user: User = Depends(require_roles(["STUDENT", "ADMIN"])),
    db: Session = Depends(get_db),
):
    act = db.query(StudentActivity).filter(StudentActivity.id == activity_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    if current_user.primary_role == "STUDENT":
        st = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not st or act.student_id != st.id:
            raise HTTPException(status_code=403, detail="Access denied")
        if act.official_status == "Faculty Verified":
            raise HTTPException(status_code=400, detail="Verified activities cannot be deleted")
    db.delete(act)
    db.commit()
    return {"deleted": True}


@router.delete("/{activity_id}/evidence/{evidence_id}")
def delete_activity_evidence(
    activity_id: str,
    evidence_id: str,
    current_user: User = Depends(require_roles(["STUDENT", "ADMIN"])),
    db: Session = Depends(get_db),
):
    act = db.query(StudentActivity).filter(StudentActivity.id == activity_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    if current_user.primary_role == "STUDENT":
        st = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not st or act.student_id != st.id:
            raise HTTPException(status_code=403, detail="Access denied")
        if act.official_status == "Faculty Verified":
            raise HTTPException(status_code=400, detail="Cannot delete certificate from a verified activity")

    ev = (
        db.query(ActivityEvidence)
        .filter(ActivityEvidence.id == evidence_id, ActivityEvidence.activity_id == activity_id)
        .first()
    )
    if not ev:
        raise HTTPException(status_code=404, detail="Certificate / evidence not found")

    db.delete(ev)
    write_audit_log(
        db,
        "ACTIVITY_CERTIFICATE_DELETED",
        "activity_evidence",
        evidence_id,
        actor=current_user,
        details={"activity_id": activity_id, "label": ev.label},
    )
    db.commit()
    return {"deleted": True}
