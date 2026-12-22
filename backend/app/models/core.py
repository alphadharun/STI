import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Float,
    JSON,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Role(Base, TimestampMixin):
    __tablename__ = "roles"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(32), unique=True, nullable=False, index=True)  # STUDENT, FACULTY, ADMIN
    description = Column(String(255), nullable=True)


class Permission(Base, TimestampMixin):
    __tablename__ = "permissions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    code = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    password_hash = Column(String(255), nullable=False)
    avatar_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_email_verified = Column(Boolean, default=True, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)
    primary_role = Column(String(32), nullable=False, index=True)  # STUDENT, FACULTY, ADMIN
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    user_roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")
    student_profile = relationship("Student", back_populates="user", uselist=False, cascade="all, delete-orphan")
    faculty_profile = relationship("Faculty", back_populates="user", uselist=False, cascade="all, delete-orphan")


class UserRole(Base, TimestampMixin):
    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_user_role"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role_id = Column(String(36), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True)

    user = relationship("User", back_populates="user_roles")
    role = relationship("Role")


class Department(Base, TimestampMixin):
    __tablename__ = "departments"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(200), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)


class AcademicBatch(Base, TimestampMixin):
    __tablename__ = "academic_batches"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(50), unique=True, nullable=False)  # e.g., 2023-2027
    start_year = Column(Integer, nullable=False)
    end_year = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class Semester(Base, TimestampMixin):
    __tablename__ = "semesters"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    number = Column(Integer, unique=True, nullable=False)
    name = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class Student(Base, TimestampMixin):
    __tablename__ = "students"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    register_number = Column(String(50), unique=True, nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id"), nullable=True, index=True)
    course = Column(String(120), nullable=False, default="B.Tech")
    academic_year = Column(Integer, nullable=False, default=1)
    section = Column(String(16), nullable=False, default="A")
    batch_id = Column(String(36), ForeignKey("academic_batches.id"), nullable=True)
    semester_id = Column(String(36), ForeignKey("semesters.id"), nullable=True)
    bio = Column(Text, nullable=True)
    phone = Column(String(30), nullable=True)
    linkedin_url = Column(String(500), nullable=True)
    github_url = Column(String(500), nullable=True)
    portfolio_url = Column(String(500), nullable=True)
    resume_file_id = Column(String(36), nullable=True)
    cgpa = Column(Float, nullable=True)
    is_available = Column(Boolean, default=True, nullable=False)
    availability_notes = Column(String(255), nullable=True)

    user = relationship("User", back_populates="student_profile")
    department = relationship("Department")
    skills = relationship("StudentSkill", back_populates="student", cascade="all, delete-orphan")
    activities = relationship("StudentActivity", back_populates="student", cascade="all, delete-orphan")


class StudentAvailability(Base, TimestampMixin):
    __tablename__ = "student_availability"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(40), nullable=False, default="Available")  # Available, Busy, Exam Period, Unavailable
    available_from = Column(DateTime(timezone=True), nullable=True)
    available_until = Column(DateTime(timezone=True), nullable=True)
    notes = Column(String(255), nullable=True)


class Faculty(Base, TimestampMixin):
    __tablename__ = "faculty"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    employee_id = Column(String(50), unique=True, nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id"), nullable=True, index=True)
    designation = Column(String(120), nullable=False, default="Assistant Professor")
    specialization = Column(String(255), nullable=True)
    phone = Column(String(30), nullable=True)
    is_approved = Column(Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="faculty_profile")
    department = relationship("Department")


class FileMetadata(Base, TimestampMixin):
    __tablename__ = "file_metadata"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    owner_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), unique=True, nullable=False)
    content_type = Column(String(120), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), nullable=False, index=True)
    storage_path = Column(String(500), nullable=False)
    is_private = Column(Boolean, default=True, nullable=False)


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(50), nullable=False, default="info")
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    action_url = Column(String(255), nullable=True)


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    actor_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_email = Column(String(255), nullable=True)
    actor_role = Column(String(32), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(80), nullable=False, index=True)
    entity_id = Column(String(36), nullable=True)
    details = Column(JSON, nullable=True)
    ip_address = Column(String(64), nullable=True)


class AIConfiguration(Base, TimestampMixin):
    __tablename__ = "ai_configuration"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    key = Column(String(80), unique=True, nullable=False, default="default")
    weight_experience = Column(Float, nullable=False, default=0.40)
    weight_skills = Column(Float, nullable=False, default=0.25)
    weight_achievements = Column(Float, nullable=False, default=0.20)
    weight_recency = Column(Float, nullable=False, default=0.10)
    weight_reliability = Column(Float, nullable=False, default=0.05)
    min_match_threshold = Column(Float, nullable=False, default=0.20)
    enable_dean_verified_status = Column(Boolean, nullable=False, default=True)
    model_name = Column(String(120), nullable=False, default="sti-hybrid-semantic-v1")
    updated_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    change_history = Column(JSON, nullable=False, default=list)
