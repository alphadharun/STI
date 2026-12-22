"""Authorized Student Email Roster (single source of truth for portal access)."""

from typing import Dict, List, Optional, TypedDict


class AuthorizedStudent(TypedDict):
    id_no: str
    full_name: str
    email: str


AUTHORIZED_STUDENTS: List[AuthorizedStudent] = [
    {"id_no": "STU-2026-001", "full_name": "Aarav Mehta", "email": "aarav.mehta@example.com"},
    {"id_no": "STU-2026-002", "full_name": "Diya Sharma", "email": "diya.sharma@example.com"},
    {"id_no": "STU-2026-003", "full_name": "Ishaan Patel", "email": "ishaan.patel@example.com"},
    {"id_no": "STU-2026-004", "full_name": "Ananya Rao", "email": "ananya.rao@example.com"},
    {"id_no": "STU-2026-005", "full_name": "Kabir Nair", "email": "kabir.nair@example.com"},
    {"id_no": "STU-2026-006", "full_name": "Meera Iyer", "email": "meera.iyer@example.com"},
    {"id_no": "STU-2026-007", "full_name": "Arjun Das", "email": "arjun.das@example.com"},
    {"id_no": "STU-2026-008", "full_name": "Sana Khan", "email": "sana.khan@example.com"},
    {"id_no": "STU-2026-009", "full_name": "Rohan Gupta", "email": "rohan.gupta@example.com"},
    {"id_no": "STU-2026-010", "full_name": "Kavya Menon", "email": "kavya.menon@example.com"},
    {"id_no": "STU-2026-011", "full_name": "Vivaan Shah", "email": "vivaan.shah@example.com"},
    {"id_no": "STU-2026-012", "full_name": "Nisha Reddy", "email": "nisha.reddy@example.com"},
    {"id_no": "STU-2026-013", "full_name": "Aditya Sen", "email": "aditya.sen@example.com"},
    {"id_no": "STU-2026-014", "full_name": "Tara Joseph", "email": "tara.joseph@example.com"},
    {"id_no": "STU-2026-015", "full_name": "Neel Kapoor", "email": "neel.kapoor@example.com"},
    {"id_no": "STU-2026-016", "full_name": "Pooja Das", "email": "pooja.das@example.com"},
    {"id_no": "STU-2026-017", "full_name": "Reyansh Kulkarni", "email": "reyansh.kulkarni@example.com"},
    {"id_no": "STU-2026-018", "full_name": "Aisha Thomas", "email": "aisha.thomas@example.com"},
    {"id_no": "STU-2026-019", "full_name": "Dev Malhotra", "email": "dev.malhotra@example.com"},
    {"id_no": "STU-2026-020", "full_name": "Mira Chawla", "email": "mira.chawla@example.com"},
]

AUTHORIZED_BY_EMAIL: Dict[str, AuthorizedStudent] = {
    s["email"].lower(): s for s in AUTHORIZED_STUDENTS
}

AUTHORIZED_BY_ID: Dict[str, AuthorizedStudent] = {
    s["id_no"].upper(): s for s in AUTHORIZED_STUDENTS
}


def get_authorized_student_by_email(email: str) -> Optional[AuthorizedStudent]:
    return AUTHORIZED_BY_EMAIL.get(email.strip().lower())


def get_authorized_student_by_id(student_id: str) -> Optional[AuthorizedStudent]:
    return AUTHORIZED_BY_ID.get(student_id.strip().upper())


def is_authorized_student_user(email: str, register_number: Optional[str]) -> bool:
    entry = get_authorized_student_by_email(email)
    if not entry:
        return False
    if not register_number:
        return False
    return entry["id_no"].upper() == register_number.strip().upper()
