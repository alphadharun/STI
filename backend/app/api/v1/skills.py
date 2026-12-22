from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.ai.github_verifier import verify_skill_via_github
from app.api.deps import get_current_user, notify_user, require_roles, write_audit_log
from app.database.session import get_db
from app.models import FileMetadata, Skill, SkillCategory, SkillVerification, Student, StudentSkill, User

router = APIRouter(prefix="/skills", tags=["Skills"])


class AddStudentSkillRequest(BaseModel):
    skill_id: str
    proficiency: str = "Intermediate"
    evidence_url: Optional[str] = None


class UpdateStudentSkillRequest(BaseModel):
    proficiency: Optional[str] = None
    evidence_url: Optional[str] = None


class VerifySkillRequest(BaseModel):
    action: str  # Verified, Rejected, Evidence Required
    remarks: Optional[str] = None


class VerifySkillGitHubRequest(BaseModel):
    github_url: Optional[str] = None


class AttachSkillProofRequest(BaseModel):
    file_id: str
    notes: Optional[str] = None


@router.get("/catalog")
def list_skill_catalog(
    category_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Skill).options(joinedload(Skill.category)).filter(Skill.is_active == True)
    if category_type:
        q = q.filter(Skill.category_type == category_type.upper())
    skills = q.order_by(Skill.name.asc()).all()
    return {
        "items": [
            {
                "id": s.id,
                "name": s.name,
                "category_type": s.category_type,
                "category_name": s.category.name if s.category else "",
                "category_id": s.category_id,
            }
            for s in skills
        ]
    }


@router.get("/my")
def list_my_skills(current_user: User = Depends(require_roles(["STUDENT"])), db: Session = Depends(get_db)):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student profile not found")
    items = (
        db.query(StudentSkill)
        .options(joinedload(StudentSkill.skill).joinedload(Skill.category))
        .filter(StudentSkill.student_id == st.id)
        .all()
    )
    return {
        "items": [
            {
                "id": ss.id,
                "skill_id": ss.skill_id,
                "name": ss.skill.name if ss.skill else "",
                "category_type": ss.skill.category_type if ss.skill else "TECHNICAL",
                "category_name": ss.skill.category.name if ss.skill and ss.skill.category else "",
                "proficiency": ss.proficiency,
                "verification_status": ss.verification_status,
                "evidence_url": ss.evidence_url,
                "remarks": ss.remarks,
            }
            for ss in items
        ]
    }


@router.post("/my", status_code=status.HTTP_201_CREATED)
def add_my_skill(
    payload: AddStudentSkillRequest,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student profile not found")
    skill = db.query(Skill).filter(Skill.id == payload.skill_id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    if db.query(StudentSkill).filter(StudentSkill.student_id == st.id, StudentSkill.skill_id == skill.id).first():
        raise HTTPException(status_code=409, detail="Skill already added to your profile")

    ss = StudentSkill(
        student_id=st.id,
        skill_id=skill.id,
        proficiency=payload.proficiency,
        verification_status="Self-Declared",
        evidence_url=payload.evidence_url,
    )
    db.add(ss)
    db.flush()

    # Automatically inspect GitHub immediately when a technical skill is added with a GitHub URL
    auto_result = None
    github_target = (payload.evidence_url or st.github_url or "").strip()
    if skill.category_type == "TECHNICAL" and github_target and "github.com" in github_target.lower():
        auto_result = verify_skill_via_github(skill.name, github_target)
        if not auto_result.get("error"):
            if auto_result["verified"]:
                ss.verification_status = "Verified"
                ss.evidence_url = auto_result["primary_repo_url"]
                ss.remarks = auto_result["summary"]
                ss.verified_at = datetime.now(timezone.utc)
                db.add(
                    SkillVerification(
                        student_skill_id=ss.id,
                        reviewer_user_id=current_user.id,
                        action="Verified (GitHub Auto-Check)",
                        previous_status="Self-Declared",
                        new_status="Verified",
                        remarks=auto_result["summary"],
                    )
                )
            else:
                ss.remarks = auto_result["summary"]

    write_audit_log(db, "SKILL_ADDED", "student_skill", st.id, actor=current_user, details={"skill": skill.name, "status": ss.verification_status})
    db.commit()
    db.refresh(ss)
    return {
        "id": ss.id,
        "skill_id": ss.skill_id,
        "name": skill.name,
        "category_type": skill.category_type,
        "proficiency": ss.proficiency,
        "verification_status": ss.verification_status,
        "evidence_url": ss.evidence_url,
        "remarks": ss.remarks,
    }


@router.put("/my/{student_skill_id}")
def update_my_skill(
    student_skill_id: str,
    payload: UpdateStudentSkillRequest,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    ss = db.query(StudentSkill).filter(StudentSkill.id == student_skill_id, StudentSkill.student_id == st.id).first()
    if not ss:
        raise HTTPException(status_code=404, detail="Student skill not found")
    if payload.proficiency:
        ss.proficiency = payload.proficiency
    if payload.evidence_url is not None:
        ss.evidence_url = payload.evidence_url
    db.commit()
    return {"id": ss.id, "proficiency": ss.proficiency, "evidence_url": ss.evidence_url}


@router.delete("/my/{student_skill_id}")
def delete_my_skill(
    student_skill_id: str,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    ss = db.query(StudentSkill).filter(StudentSkill.id == student_skill_id, StudentSkill.student_id == st.id).first()
    if not ss:
        raise HTTPException(status_code=404, detail="Student skill not found")
    db.delete(ss)
    db.commit()
    return {"deleted": True}


@router.post("/my/{student_skill_id}/verify-github")
def verify_my_skill_via_github(
    student_skill_id: str,
    payload: VerifySkillGitHubRequest,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student profile not found")
    ss = (
        db.query(StudentSkill)
        .options(joinedload(StudentSkill.skill))
        .filter(StudentSkill.id == student_skill_id, StudentSkill.student_id == st.id)
        .first()
    )
    if not ss or not ss.skill:
        raise HTTPException(status_code=404, detail="Student skill not found")
    if ss.skill.category_type != "TECHNICAL":
        raise HTTPException(
            status_code=400,
            detail="GitHub verification is only for technical skills. For non-technical skills, please upload a certificate or proof.",
        )

    github_target = (payload.github_url or st.github_url or "").strip()
    if not github_target:
        raise HTTPException(
            status_code=400,
            detail="Please provide a GitHub profile URL (or add it in My Profile) to auto-verify this technical skill.",
        )

    result = verify_skill_via_github(ss.skill.name, github_target)
    if result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])

    prev = ss.verification_status
    if result["verified"]:
        ss.verification_status = "Verified"
        ss.evidence_url = result["primary_repo_url"]
        ss.remarks = result["summary"]
        ss.verified_at = datetime.now(timezone.utc)
        db.add(
            SkillVerification(
                student_skill_id=ss.id,
                reviewer_user_id=current_user.id,
                action="Verified (GitHub Auto-Check)",
                previous_status=prev,
                new_status="Verified",
                remarks=result["summary"],
            )
        )
        notify_user(
            db,
            current_user.id,
            f"Skill Verified via GitHub",
            result["summary"],
            category="verification",
            action_url="/student/skills",
        )
        write_audit_log(
            db,
            "SKILL_GITHUB_VERIFIED",
            "student_skill",
            ss.id,
            actor=current_user,
            details={"skill": ss.skill.name, "repos": [r["name"] for r in result["matched_repos"]]},
        )
    else:
        ss.remarks = result["summary"]

    db.commit()
    return {
        "id": ss.id,
        "skill_name": ss.skill.name,
        "verified": result["verified"],
        "verification_status": ss.verification_status,
        "evidence_url": ss.evidence_url,
        "remarks": ss.remarks,
        "matched_repos": result["matched_repos"],
    }


@router.post("/my/{student_skill_id}/attach-proof")
def attach_skill_proof(
    student_skill_id: str,
    payload: AttachSkillProofRequest,
    current_user: User = Depends(require_roles(["STUDENT"])),
    db: Session = Depends(get_db),
):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    ss = (
        db.query(StudentSkill)
        .options(joinedload(StudentSkill.skill))
        .filter(StudentSkill.id == student_skill_id, StudentSkill.student_id == st.id)
        .first()
    )
    if not ss or not ss.skill:
        raise HTTPException(status_code=404, detail="Student skill not found")
    meta = db.query(FileMetadata).filter(FileMetadata.id == payload.file_id).first()
    if not meta:
        raise HTTPException(status_code=404, detail="Uploaded proof file not found")

    ss.evidence_url = f"/api/v1/files/{meta.id}"
    ss.verification_status = "Pending Verification"
    ss.remarks = payload.notes or f"Proof uploaded: {meta.original_filename}. Awaiting faculty verification."
    write_audit_log(
        db,
        "SKILL_PROOF_UPLOADED",
        "student_skill",
        ss.id,
        actor=current_user,
        details={"skill": ss.skill.name, "filename": meta.original_filename},
    )
    db.commit()
    return {
        "id": ss.id,
        "verification_status": ss.verification_status,
        "evidence_url": ss.evidence_url,
        "remarks": ss.remarks,
    }


@router.get("/verification-queue")
def skill_verification_queue(
    status_filter: Optional[str] = Query(None),
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    q = db.query(StudentSkill).options(
        joinedload(StudentSkill.skill),
        joinedload(StudentSkill.student).joinedload(Student.user),
        joinedload(StudentSkill.student).joinedload(Student.department),
    )
    if status_filter:
        q = q.filter(StudentSkill.verification_status == status_filter)
    rows = q.all()
    return {
        "items": [
            {
                "id": r.id,
                "student_id": r.student_id,
                "student_name": r.student.user.full_name if r.student and r.student.user else "",
                "register_number": r.student.register_number if r.student else "",
                "department_code": r.student.department.code if r.student and r.student.department else "",
                "skill_name": r.skill.name if r.skill else "",
                "category_type": r.skill.category_type if r.skill else "",
                "proficiency": r.proficiency,
                "verification_status": r.verification_status,
                "evidence_url": r.evidence_url,
                "remarks": r.remarks,
            }
            for r in rows
        ]
    }


@router.post("/{student_skill_id}/verify")
def verify_student_skill(
    student_skill_id: str,
    payload: VerifySkillRequest,
    current_user: User = Depends(require_roles(["FACULTY", "ADMIN"])),
    db: Session = Depends(get_db),
):
    allowed_actions = {"Verified", "Rejected", "Evidence Required"}
    if payload.action not in allowed_actions:
        raise HTTPException(status_code=400, detail="Invalid verification action")
    ss = (
        db.query(StudentSkill)
        .options(joinedload(StudentSkill.skill), joinedload(StudentSkill.student))
        .filter(StudentSkill.id == student_skill_id)
        .first()
    )
    if not ss:
        raise HTTPException(status_code=404, detail="Student skill not found")

    prev = ss.verification_status
    ss.verification_status = payload.action
    ss.remarks = payload.remarks
    ss.verified_by_user_id = current_user.id
    ss.verified_at = datetime.now(timezone.utc)

    db.add(
        SkillVerification(
            student_skill_id=ss.id,
            reviewer_user_id=current_user.id,
            action=payload.action,
            previous_status=prev,
            new_status=payload.action,
            remarks=payload.remarks,
        )
    )
    if ss.student:
        notify_user(
            db,
            ss.student.user_id,
            f"Skill {payload.action}",
            f"Your skill '{ss.skill.name if ss.skill else ''}' was marked as {payload.action}.",
            category="verification",
            action_url="/student/skills",
        )
    write_audit_log(
        db,
        "SKILL_VERIFIED",
        "student_skill",
        ss.id,
        actor=current_user,
        details={"action": payload.action, "skill": ss.skill.name if ss.skill else ""},
    )
    db.commit()
    return {"id": ss.id, "verification_status": ss.verification_status, "remarks": ss.remarks}
