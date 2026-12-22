from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import require_roles, write_audit_log
from app.core.security import hash_password
from app.database.session import get_db
from app.models import (
    AIConfiguration,
    AcademicBatch,
    ActivityCategory,
    AuditLog,
    Department,
    EventCategory,
    Faculty,
    Role,
    Semester,
    SkillCategory,
    User,
    UserRole,
)

router = APIRouter(prefix="/admin", tags=["Admin"])


class CreateUserRequest(BaseModel):
    full_name: str = Field(min_length=2)
    email: str
    role: str  # STUDENT, FACULTY, ADMIN ONLY (no HOD)
    password: str = Field(min_length=8)


class UpdateUserRequest(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[str] = None
    full_name: Optional[str] = None


class CreateDepartmentRequest(BaseModel):
    code: str = Field(min_length=2, max_length=20)
    name: str = Field(min_length=2, max_length=200)
    description: Optional[str] = None


class CreateCategoryRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    category_type: str = "TECHNICAL"  # TECHNICAL or NON_TECHNICAL
    kind: str = "event"  # event, activity, skill


class UpdateAIConfigRequest(BaseModel):
    weight_experience: float = Field(ge=0, le=1)
    weight_skills: float = Field(ge=0, le=1)
    weight_achievements: float = Field(ge=0, le=1)
    weight_recency: float = Field(ge=0, le=1)
    weight_reliability: float = Field(ge=0, le=1)
    model_name: str = "sti-hybrid-semantic-v1"


@router.get("/users")
def list_users(
    role: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if role:
        q = q.filter(User.primary_role == role.upper())
    rows = q.order_by(User.created_at.desc()).all()
    items = []
    for u in rows:
        if search and search.lower() not in f"{u.full_name} {u.email}".lower():
            continue
        items.append({
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.primary_role,
            "is_active": u.is_active,
            "is_demo": u.is_demo,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        })
    return {"items": items, "total": len(items)}


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: CreateUserRequest,
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    role_name = payload.role.upper()
    if role_name not in ("STUDENT", "FACULTY", "ADMIN"):
        raise HTTPException(status_code=400, detail="Role must be STUDENT, FACULTY, or ADMIN (HOD role is not supported).")
    if db.query(User).filter(User.email == payload.email.lower().strip()).first():
        raise HTTPException(status_code=409, detail="Email already exists")

    u = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        primary_role=role_name,
        is_active=True,
    )
    db.add(u)
    db.flush()
    role = db.query(Role).filter(Role.name == role_name).first()
    if role:
        db.add(UserRole(user_id=u.id, role_id=role.id))
    write_audit_log(db, "ADMIN_USER_CREATED", "user", u.id, actor=current_user, details={"role": role_name, "email": u.email})
    db.commit()
    return {"id": u.id, "email": u.email, "role": u.primary_role, "is_active": u.is_active}


@router.patch("/users/{user_id}")
def update_user(
    user_id: str,
    payload: UpdateUserRequest,
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.is_active is not None:
        u.is_active = payload.is_active
        if u.primary_role == "FACULTY" and u.faculty_profile:
            u.faculty_profile.is_approved = payload.is_active
    if payload.full_name:
        u.full_name = payload.full_name.strip()
    if payload.role:
        rname = payload.role.upper()
        if rname not in ("STUDENT", "FACULTY", "ADMIN"):
            raise HTTPException(status_code=400, detail="Only STUDENT, FACULTY, and ADMIN roles are allowed")
        u.primary_role = rname
    write_audit_log(db, "ADMIN_USER_UPDATED", "user", u.id, actor=current_user, details=payload.model_dump(exclude_none=True))
    db.commit()
    return {"id": u.id, "is_active": u.is_active, "role": u.primary_role}


@router.get("/departments")
def list_departments(db: Session = Depends(get_db)):
    rows = db.query(Department).order_by(Department.code.asc()).all()
    return {"items": [{"id": d.id, "code": d.code, "name": d.name, "description": d.description, "is_active": d.is_active} for d in rows]}


@router.post("/departments", status_code=status.HTTP_201_CREATED)
def create_department(
    payload: CreateDepartmentRequest,
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    code = payload.code.upper().strip()
    if db.query(Department).filter(Department.code == code).first():
        raise HTTPException(status_code=409, detail="Department code already exists")
    d = Department(code=code, name=payload.name.strip(), description=payload.description)
    db.add(d)
    write_audit_log(db, "DEPARTMENT_CREATED", "department", code, actor=current_user, details={"name": d.name})
    db.commit()
    db.refresh(d)
    return {"id": d.id, "code": d.code, "name": d.name}


@router.get("/academic-config")
def get_academic_config(current_user: User = Depends(require_roles(["ADMIN", "FACULTY"])), db: Session = Depends(get_db)):
    batches = db.query(AcademicBatch).order_by(AcademicBatch.start_year.desc()).all()
    semesters = db.query(Semester).order_by(Semester.number.asc()).all()
    return {
        "batches": [{"id": b.id, "name": b.name, "start_year": b.start_year, "end_year": b.end_year} for b in batches],
        "semesters": [{"id": s.id, "number": s.number, "name": s.name} for s in semesters],
    }


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CreateCategoryRequest,
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    model = EventCategory if payload.kind == "event" else ActivityCategory if payload.kind == "activity" else SkillCategory
    if db.query(model).filter(model.name == payload.name.strip()).first():
        raise HTTPException(status_code=409, detail="Category already exists")
    row = model(name=payload.name.strip(), category_type=payload.category_type.upper())
    db.add(row)
    write_audit_log(db, "CATEGORY_CREATED", payload.kind, row.name, actor=current_user)
    db.commit()
    return {"id": row.id, "name": row.name, "category_type": row.category_type, "kind": payload.kind}


@router.get("/ai-config")
def get_ai_config(current_user: User = Depends(require_roles(["ADMIN", "FACULTY"])), db: Session = Depends(get_db)):
    cfg = db.query(AIConfiguration).filter(AIConfiguration.key == "default").first()
    if not cfg:
        raise HTTPException(status_code=404, detail="AI configuration not found")
    return {
        "weight_experience": cfg.weight_experience,
        "weight_skills": cfg.weight_skills,
        "weight_achievements": cfg.weight_achievements,
        "weight_recency": cfg.weight_recency,
        "weight_reliability": cfg.weight_reliability,
        "model_name": cfg.model_name,
        "change_history": cfg.change_history or [],
    }


@router.put("/ai-config")
def update_ai_config(
    payload: UpdateAIConfigRequest,
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    total = (
        payload.weight_experience
        + payload.weight_skills
        + payload.weight_achievements
        + payload.weight_recency
        + payload.weight_reliability
    )
    if abs(total - 1.0) > 0.02:
        raise HTTPException(status_code=400, detail=f"Matching weights must sum to 1.00 (currently {total:.2f})")

    cfg = db.query(AIConfiguration).filter(AIConfiguration.key == "default").first()
    if not cfg:
        cfg = AIConfiguration(key="default")
        db.add(cfg)

    cfg.weight_experience = payload.weight_experience
    cfg.weight_skills = payload.weight_skills
    cfg.weight_achievements = payload.weight_achievements
    cfg.weight_recency = payload.weight_recency
    cfg.weight_reliability = payload.weight_reliability
    cfg.model_name = payload.model_name
    cfg.updated_by_user_id = current_user.id

    hist = list(cfg.change_history or [])
    hist.insert(0, {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "actor": current_user.email,
        "summary": (
            f"Weights updated to Exp {int(payload.weight_experience*100)}% / "
            f"Skills {int(payload.weight_skills*100)}% / Ach {int(payload.weight_achievements*100)}% / "
            f"Rec {int(payload.weight_recency*100)}% / Rel {int(payload.weight_reliability*100)}%"
        ),
    })
    cfg.change_history = hist[:25]

    write_audit_log(db, "AI_CONFIG_UPDATED", "ai_configuration", cfg.id, actor=current_user, details=payload.model_dump())
    db.commit()
    return {"updated": True, "weights_sum": round(total, 2), "change_history": cfg.change_history}


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": r.id,
                "actor_email": r.actor_email,
                "actor_role": r.actor_role,
                "action": r.action,
                "entity_type": r.entity_type,
                "entity_id": r.entity_id,
                "details": r.details,
                "ip_address": r.ip_address,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }
