from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.core import TimestampMixin, gen_uuid


class EventCategory(Base, TimestampMixin):
    __tablename__ = "event_categories"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(100), unique=True, nullable=False, index=True)
    category_type = Column(String(20), nullable=False, index=True)  # TECHNICAL / NON_TECHNICAL
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)


class Event(Base, TimestampMixin):
    __tablename__ = "events"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=False)
    category_type = Column(String(20), nullable=False, index=True)  # TECHNICAL / NON_TECHNICAL
    category_id = Column(String(36), ForeignKey("event_categories.id"), nullable=True, index=True)
    subcategory = Column(String(120), nullable=False, index=True)
    organizer = Column(String(255), nullable=False)
    event_date = Column(Date, nullable=False, index=True)
    application_deadline = Column(Date, nullable=False)
    location = Column(String(255), nullable=False, default="College Campus")
    poster_url = Column(String(500), nullable=True)
    required_skills = Column(JSON, nullable=False, default=list)
    required_experience = Column(Text, nullable=True)
    eligibility_conditions = Column(Text, nullable=True)
    department_restrictions = Column(JSON, nullable=False, default=list)  # list of department codes
    academic_year_restrictions = Column(JSON, nullable=False, default=list)  # list of ints
    participation_type = Column(String(30), nullable=False, default="Individual")
    min_team_size = Column(Integer, nullable=False, default=1)
    max_team_size = Column(Integer, nullable=False, default=1)
    available_positions = Column(Integer, nullable=False, default=10)
    status = Column(String(30), nullable=False, default="Published", index=True)
    created_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)

    category = relationship("EventCategory")
    requirements = relationship("EventRequirement", back_populates="event", cascade="all, delete-orphan")


class EventRequirement(Base, TimestampMixin):
    __tablename__ = "event_requirements"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    requirement_type = Column(String(50), nullable=False)  # skill, experience, department, year
    value = Column(String(200), nullable=False)
    is_mandatory = Column(Boolean, default=False, nullable=False)
    weight = Column(Float, default=1.0, nullable=False)

    event = relationship("Event", back_populates="requirements")


class EventApplication(Base, TimestampMixin):
    __tablename__ = "event_applications"
    __table_args__ = (UniqueConstraint("event_id", "student_id", name="uq_event_application"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    statement = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="Applied", index=True)
    reviewer_remarks = Column(Text, nullable=True)


class MatchingResult(Base, TimestampMixin):
    __tablename__ = "matching_results"
    __table_args__ = (UniqueConstraint("event_id", "student_id", name="uq_matching_result"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    rank = Column(Integer, nullable=False)
    overall_score = Column(Float, nullable=False)
    experience_score = Column(Float, nullable=False)
    skills_score = Column(Float, nullable=False)
    achievements_score = Column(Float, nullable=False)
    recency_score = Column(Float, nullable=False)
    reliability_score = Column(Float, nullable=False)
    is_eligible = Column(Boolean, nullable=False, default=True)
    eligibility_issues = Column(JSON, nullable=False, default=list)
    matched_skills = Column(JSON, nullable=False, default=list)
    missing_skills = Column(JSON, nullable=False, default=list)
    unverified_skills = Column(JSON, nullable=False, default=list)
    explanation = Column(Text, nullable=False)
    weights_snapshot = Column(JSON, nullable=False, default=dict)


class EventInvitation(Base, TimestampMixin):
    __tablename__ = "event_invitations"
    __table_args__ = (UniqueConstraint("event_id", "student_id", name="uq_event_invitation"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    invited_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    role_label = Column(String(100), nullable=True)
    message = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="Pending", index=True)
    responded_at = Column(DateTime(timezone=True), nullable=True)


class Team(Base, TimestampMixin):
    __tablename__ = "teams"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    status = Column(String(30), nullable=False, default="Draft")  # Draft, Finalized
    suitability_score = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    created_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")


class TeamMember(Base, TimestampMixin):
    __tablename__ = "team_members"
    __table_args__ = (UniqueConstraint("team_id", "student_id", name="uq_team_member"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    team_id = Column(String(36), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_role = Column(String(100), nullable=False, default="Member")
    is_leader = Column(Boolean, default=False, nullable=False)

    team = relationship("Team", back_populates="members")


class EventAllocation(Base, TimestampMixin):
    __tablename__ = "event_allocations"
    __table_args__ = (UniqueConstraint("event_id", "student_id", name="uq_event_allocation"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = Column(String(36), ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    allocated_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    role_label = Column(String(100), nullable=True)
    status = Column(String(30), nullable=False, default="Confirmed", index=True)
    remarks = Column(Text, nullable=True)


class Attendance(Base, TimestampMixin):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("event_id", "student_id", name="uq_event_attendance"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(30), nullable=False, default="Present")  # Present, Absent, Excused
    marked_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes = Column(String(255), nullable=True)


class Evaluation(Base, TimestampMixin):
    __tablename__ = "evaluations"
    __table_args__ = (UniqueConstraint("event_id", "student_id", name="uq_event_evaluation"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    evaluator_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    score = Column(Float, nullable=False)  # 0 - 100
    outcome = Column(String(100), nullable=False, default="Participated")
    feedback = Column(Text, nullable=True)
