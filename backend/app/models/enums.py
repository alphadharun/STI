from enum import Enum


class RoleName(str, Enum):
    STUDENT = "STUDENT"
    FACULTY = "FACULTY"
    ADMIN = "ADMIN"


class SkillCategoryType(str, Enum):
    TECHNICAL = "TECHNICAL"
    NON_TECHNICAL = "NON_TECHNICAL"


class ProficiencyLevel(str, Enum):
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"
    EXPERT = "Expert"


class SkillVerificationStatus(str, Enum):
    SELF_DECLARED = "Self-Declared"
    PENDING = "Pending Verification"
    VERIFIED = "Verified"
    REJECTED = "Rejected"
    EVIDENCE_REQUIRED = "Evidence Required"


class OfficialVerificationStatus(str, Enum):
    SUBMITTED = "Submitted"
    UNDER_REVIEW = "Under Review"
    REJECTED = "Rejected"
    RESUBMISSION_REQUIRED = "Resubmission Required"
    FACULTY_VERIFIED = "Faculty Verified"


class AIVerificationStatus(str, Enum):
    PENDING = "AI Check Pending"
    COMPLETED = "Analysis Completed"
    MATCHED = "Certificate Information Matched"
    EVIDENCE_VERIFIED = "Evidence Verified"
    MISMATCH = "Mismatch Detected"
    DUPLICATE = "Duplicate Suspected"
    MANUAL_REVIEW = "Manual Review Required"
    FAILED = "AI Check Failed"


class ParticipationType(str, Enum):
    INDIVIDUAL = "Individual"
    TEAM = "Team"


class EventStatus(str, Enum):
    DRAFT = "Draft"
    PUBLISHED = "Published"
    CLOSED = "Closed"
    COMPLETED = "Completed"


class ApplicationStatus(str, Enum):
    APPLIED = "Applied"
    SHORTLISTED = "Shortlisted"
    SELECTED = "Selected"
    REJECTED = "Rejected"
    WITHDRAWN = "Withdrawn"


class InvitationStatus(str, Enum):
    PENDING = "Pending"
    ACCEPTED = "Accepted"
    DECLINED = "Declined"


class AllocationStatus(str, Enum):
    PROPOSED = "Proposed"
    CONFIRMED = "Confirmed"
    WITHDRAWN = "Withdrawn"
    COMPLETED = "Completed"
