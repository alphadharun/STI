from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.core import TimestampMixin, gen_uuid, utcnow


class SkillCategory(Base, TimestampMixin):
    __tablename__ = "skill_categories"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(100), unique=True, nullable=False)
    category_type = Column(String(20), nullable=False, index=True)  # TECHNICAL / NON_TECHNICAL
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)


class Skill(Base, TimestampMixin):
    __tablename__ = "skills"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(100), unique=True, nullable=False, index=True)
    category_id = Column(String(36), ForeignKey("skill_categories.id"), nullable=False, index=True)
    category_type = Column(String(20), nullable=False, index=True)  # TECHNICAL / NON_TECHNICAL
    aliases = Column(JSON, nullable=False, default=list)
    is_active = Column(Boolean, default=True, nullable=False)

    category = relationship("SkillCategory")


class StudentSkill(Base, TimestampMixin):
    __tablename__ = "student_skills"
    __table_args__ = (UniqueConstraint("student_id", "skill_id", name="uq_student_skill"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = Column(String(36), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency = Column(String(30), nullable=False, default="Intermediate")
    verification_status = Column(String(40), nullable=False, default="Self-Declared", index=True)
    evidence_url = Column(String(500), nullable=True)
    remarks = Column(Text, nullable=True)
    verified_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)

    student = relationship("Student", back_populates="skills")
    skill = relationship("Skill")


class SkillVerification(Base, TimestampMixin):
    __tablename__ = "skill_verifications"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    student_skill_id = Column(String(36), ForeignKey("student_skills.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(40), nullable=False)  # Verified, Rejected, Evidence Required
    previous_status = Column(String(40), nullable=True)
    new_status = Column(String(40), nullable=False)
    remarks = Column(Text, nullable=True)


class ActivityCategory(Base, TimestampMixin):
    __tablename__ = "activity_categories"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(100), unique=True, nullable=False, index=True)
    category_type = Column(String(20), nullable=False, index=True)  # TECHNICAL / NON_TECHNICAL
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)


class StudentActivity(Base, TimestampMixin):
    __tablename__ = "student_activities"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False, index=True)
    category_type = Column(String(20), nullable=False, index=True)  # TECHNICAL / NON_TECHNICAL
    category_id = Column(String(36), ForeignKey("activity_categories.id"), nullable=True, index=True)
    subcategory = Column(String(120), nullable=False, index=True)
    organizer = Column(String(255), nullable=False)
    event_date = Column(Date, nullable=False, index=True)
    description = Column(Text, nullable=False)
    participation_type = Column(String(30), nullable=False, default="Individual")
    achievement = Column(String(150), nullable=False, default="Participant")
    skills_demonstrated = Column(JSON, nullable=False, default=list)
    external_url = Column(String(500), nullable=True)
    submission_date = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    official_status = Column(String(40), nullable=False, default="Submitted", index=True)
    official_remarks = Column(Text, nullable=True)
    verified_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)

    ai_status = Column(String(60), nullable=False, default="AI Check Pending", index=True)
    ai_confidence = Column(Float, nullable=True)
    ai_analysis = Column(JSON, nullable=True)
    is_duplicate_suspected = Column(Boolean, default=False, nullable=False)

    student = relationship("Student", back_populates="activities")
    category = relationship("ActivityCategory")
    evidence_items = relationship("ActivityEvidence", back_populates="activity", cascade="all, delete-orphan")
    verification_history = relationship("VerificationHistory", back_populates="activity", cascade="all, delete-orphan")


class ActivityEvidence(Base, TimestampMixin):
    __tablename__ = "activity_evidence"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    activity_id = Column(String(36), ForeignKey("student_activities.id", ondelete="CASCADE"), nullable=False, index=True)
    file_id = Column(String(36), ForeignKey("file_metadata.id", ondelete="SET NULL"), nullable=True)
    evidence_type = Column(String(50), nullable=False, default="certificate")  # certificate, document, link
    label = Column(String(200), nullable=False)
    url = Column(String(500), nullable=True)
    extracted_text = Column(Text, nullable=True)

    activity = relationship("StudentActivity", back_populates="evidence_items")
    file_meta = relationship("FileMetadata")


class VerificationHistory(Base, TimestampMixin):
    __tablename__ = "verification_history"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    activity_id = Column(String(36), ForeignKey("student_activities.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewer_name = Column(String(255), nullable=False)
    reviewer_role = Column(String(32), nullable=False)
    action = Column(String(50), nullable=False)
    previous_status = Column(String(40), nullable=True)
    new_status = Column(String(40), nullable=False)
    remarks = Column(Text, nullable=True)

    activity = relationship("StudentActivity", back_populates="verification_history")


class Achievement(Base, TimestampMixin):
    __tablename__ = "achievements"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_id = Column(String(36), ForeignKey("student_activities.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    category_type = Column(String(20), nullable=False)
    subcategory = Column(String(120), nullable=False)
    award_level = Column(String(100), nullable=False)  # Winner, Runner-Up, Finalist, etc.
    points = Column(Float, nullable=False, default=10.0)
    achieved_date = Column(Date, nullable=False)
    is_verified = Column(Boolean, default=True, nullable=False)
