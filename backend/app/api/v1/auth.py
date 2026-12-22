from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, write_audit_log
from app.core.authorized_students import (
    get_authorized_student_by_email,
    is_authorized_student_user,
)
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models import Department, Faculty, Role, Student, User, UserRole

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


class LoginRequest(BaseModel):
    email: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=6)


class RegisterStudentRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    register_number: str = Field(min_length=3, max_length=50)
    email: EmailStr
    department_code: str = Field(default="CSE")
    course: str = Field(default="B.Tech")
    academic_year: int = Field(ge=1, le=5, default=1)
    section: str = Field(min_length=1, max_length=16, default="A")
    password: str = Field(min_length=8)


class RegisterFacultyRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    employee_id: str = Field(min_length=3, max_length=50)
    email: EmailStr
    department_code: str = Field(default="CSE")
    designation: str = Field(default="Assistant Professor")
    specialization: Optional[str] = None
    password: str = Field(min_length=8)


def _serialize_user(user: User, db: Session) -> dict:
    dept_code = None
    dept_name = None
    profile_id = None
    register_number = None
    employee_id = None
    if user.primary_role == "STUDENT" and user.student_profile:
        st = user.student_profile
        profile_id = st.id
        register_number = st.register_number
        if st.department:
            dept_code = st.department.code
            dept_name = st.department.name
    elif user.primary_role == "FACULTY" and user.faculty_profile:
        fac = user.faculty_profile
        profile_id = fac.id
        employee_id = fac.employee_id
        if fac.department:
            dept_code = fac.department.code
            dept_name = fac.department.name

    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.primary_role,
        "avatar_url": user.avatar_url,
        "is_active": user.is_active,
        "is_demo": user.is_demo,
        "profile_id": profile_id,
        "register_number": register_number,
        "employee_id": employee_id,
        "department_code": dept_code,
        "department_name": dept_name,
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    identifier = payload.email.strip()
    user = None
    if "@" in identifier:
        user = db.query(User).filter(User.email == identifier.lower()).first()
    else:
        reg_or_emp = identifier.upper()
        st = db.query(Student).filter(Student.register_number == reg_or_emp).first()
        if st:
            user = db.query(User).filter(User.id == st.user_id).first()
        else:
            fac = db.query(Faculty).filter(Faculty.employee_id == reg_or_emp).first()
            if fac:
                user = db.query(User).filter(User.id == fac.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Only authorized student roster emails or approved staff accounts can sign in.",
        )
    if user.primary_role == "STUDENT":
        reg_no = user.student_profile.register_number if user.student_profile else None
        if not is_authorized_student_user(user.email, reg_no):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. Only authorized student roster emails can enter the portal.",
            )
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/ID or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact an administrator.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    write_audit_log(db, "USER_LOGIN", "user", user.id, actor=user, request=request)
    db.commit()

    token = create_access_token(subject=user.id, role=user.primary_role, email=user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user(user, db),
    }


@router.post("/register/student", status_code=status.HTTP_201_CREATED)
def register_student(payload: RegisterStudentRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    reg_no = payload.register_number.strip().upper()

    roster_entry = get_authorized_student_by_email(email)
    if not roster_entry or roster_entry["id_no"].upper() != reg_no:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration is restricted to authorized student roster emails and matching student IDs only.",
        )

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    if db.query(Student).filter(Student.register_number == reg_no).first():
        raise HTTPException(status_code=409, detail="This register number is already registered")

    dept = db.query(Department).filter(Department.code == payload.department_code.upper()).first()
    if not dept:
        dept = db.query(Department).first()

    role = db.query(Role).filter(Role.name == "STUDENT").first()
    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        primary_role="STUDENT",
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    db.flush()
    if role:
        db.add(UserRole(user_id=user.id, role_id=role.id))

    student = Student(
        user_id=user.id,
        register_number=payload.register_number.strip().upper(),
        department_id=dept.id if dept else None,
        course=payload.course.strip(),
        academic_year=payload.academic_year,
        section=payload.section.strip().upper(),
        is_available=True,
    )
    db.add(student)
    write_audit_log(db, "STUDENT_REGISTERED", "student", user.id, actor=user, request=request)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.primary_role, email=user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user(user, db),
    }


@router.post("/register/faculty", status_code=status.HTTP_201_CREATED)
def register_faculty(payload: RegisterFacultyRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    domain = email.split("@")[-1]
    if domain not in settings.COLLEGE_EMAIL_DOMAINS:
        raise HTTPException(
            status_code=400,
            detail=f"Faculty registration requires an authorized college email ({', '.join(settings.COLLEGE_EMAIL_DOMAINS)})",
        )

    dept = db.query(Department).filter(Department.code == payload.department_code.upper()).first()
    role = db.query(Role).filter(Role.name == "FACULTY").first()
    # Faculty accounts require administrator approval before activation
    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        primary_role="FACULTY",
        is_active=False,
        is_email_verified=True,
    )
    db.add(user)
    db.flush()
    if role:
        db.add(UserRole(user_id=user.id, role_id=role.id))

    db.add(
        Faculty(
            user_id=user.id,
            employee_id=payload.employee_id.strip().upper(),
            department_id=dept.id if dept else None,
            designation=payload.designation.strip(),
            specialization=payload.specialization,
            is_approved=False,
        )
    )
    write_audit_log(db, "FACULTY_ONBOARDING_REQUESTED", "faculty", user.id, actor=user, request=request)
    db.commit()
    return {
        "message": "Faculty onboarding request submitted. An administrator must approve your account before login.",
        "email": email,
        "status": "pending_approval",
    }


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize_user(current_user, db)


@router.post("/google/status")
def google_oauth_status():
    return {
        "enabled": bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET),
        "message": "Google OAuth 2.0 ready via environment configuration (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET)."
        if settings.GOOGLE_CLIENT_ID
        else "Google OAuth 2.0 is not configured in this local environment. Use college email login.",
    }
