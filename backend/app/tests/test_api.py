import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str = "Password123!"):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    data = res.json()
    return data["access_token"], data["user"]


def test_root_declares_strictly_three_roles(client):
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert set(body["roles"]) == {"STUDENT", "FACULTY", "ADMIN"}
    assert "HOD" not in body["roles"]


def test_auth_and_rbac_enforcement(client):
    stu_token, stu_user = _login(client, "student@sti.edu")
    assert stu_user["role"] == "STUDENT"

    # Student MUST be blocked from Admin & Faculty verification endpoints
    res = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {stu_token}"})
    assert res.status_code == 403

    res = client.get("/api/v1/verification/queue", headers={"Authorization": f"Bearer {stu_token}"})
    assert res.status_code == 403

    # Unauthenticated request MUST return 401
    assert client.get("/api/v1/students").status_code == 401


def test_ctf_vs_hackathon_explainable_ai_matching(client):
    fac_token, fac_user = _login(client, "faculty@sti.edu")
    assert fac_user["role"] == "FACULTY"
    headers = {"Authorization": f"Bearer {fac_token}"}

    events = client.get("/api/v1/events", headers=headers).json()["items"]
    ctf_event = next(e for e in events if e["subcategory"] == "CTF")
    hack_event = next(e for e in events if e["subcategory"] == "Hackathons")

    # For CTF, Aarav Nair (verified CTF/Cybersecurity experience) should rank #1
    ctf_res = client.post(f"/api/v1/matching/run/{ctf_event['id']}", headers=headers)
    assert ctf_res.status_code == 200
    ctf_ranked = ctf_res.json()["results"]
    assert ctf_ranked[0]["full_name"] == "Aarav Nair"
    assert "verified" in ctf_ranked[0]["explanation"].lower()

    # For Hackathon, Diya Menon (verified Hackathon/Full-Stack experience) should rank #1
    hack_res = client.post(f"/api/v1/matching/run/{hack_event['id']}", headers=headers)
    assert hack_res.status_code == 200
    hack_ranked = hack_res.json()["results"]
    assert hack_ranked[0]["full_name"] == "Diya Menon"


def test_student_activity_never_auto_approved(client):
    stu_token, _ = _login(client, "student@sti.edu")
    res = client.post(
        "/api/v1/activities",
        headers={"Authorization": f"Bearer {stu_token}"},
        json={
            "title": "Pytest Security Workshop",
            "category_type": "TECHNICAL",
            "subcategory": "Cybersecurity",
            "organizer": "STI Test Org",
            "event_date": "2026-12-01",
            "description": "Hands-on security workshop submission test.",
            "participation_type": "Individual",
            "achievement": "Participant",
            "skills_demonstrated": ["Cybersecurity"],
        },
    )
    assert res.status_code == 201
    act = res.json()
    assert act["official_status"] == "Submitted"  # AI never auto-approves

    # Clean up test activity
    del_res = client.delete(f"/api/v1/activities/{act['id']}", headers={"Authorization": f"Bearer {stu_token}"})
    assert del_res.status_code == 200


def test_admin_config_and_audit_logs(client):
    adm_token, adm_user = _login(client, "admin@sti.edu")
    assert adm_user["role"] == "ADMIN"
    headers = {"Authorization": f"Bearer {adm_token}"}

    cfg = client.get("/api/v1/admin/ai-config", headers=headers)
    assert cfg.status_code == 200
    assert abs(cfg.json()["weight_experience"] - 0.40) < 0.001

    logs = client.get("/api/v1/admin/audit-logs", headers=headers)
    assert logs.status_code == 200
    assert len(logs.json()["items"]) > 0


def test_faculty_create_event_with_short_description(client):
    fac_token, _ = _login(client, "faculty@sti.edu")
    headers = {"Authorization": f"Bearer {fac_token}"}
    res = client.post(
        "/api/v1/events",
        headers=headers,
        json={
            "title": "Quick Test Event",
            "description": "short",
            "category_type": "TECHNICAL",
            "subcategory": "Hackathons",
            "organizer": "IT Dept",
            "event_date": "2027-01-10",
            "application_deadline": "2027-01-02",
            "location": "Lab 1",
            "required_skills": ["Python", "React"],
            "participation_type": "Team",
            "min_team_size": 2,
            "max_team_size": 4,
            "available_positions": 16,
        },
    )
    assert res.status_code == 201, res.text
    assert res.json()["title"] == "Quick Test Event"


def test_student_leaderboard_returns_ranked_items(client):
    stu_token, _ = _login(client, "student@sti.edu")
    res = client.get("/api/v1/students/leaderboard", headers={"Authorization": f"Bearer {stu_token}"})
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) >= 2
    assert items[0]["rank"] == 1
    assert any(it["is_me"] for it in items)
