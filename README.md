# Student Talent Intelligence & Event Allocation System (STI)

> **Right Student. Right Opportunity. Better Outcomes.**

A production-quality, full-stack, dark-first college talent intelligence platform with **strictly three primary user roles** (`STUDENT`, `FACULTY`, `ADMIN` — no HOD role or module), explainable AI event-specific candidate matching, human-in-the-loop verification, team formation, allocations, analytics, and audit trails.

## Demo Accounts (Clearly Labeled Demo Dataset)

Password for all demo accounts: **`Password123!`**

| Role | Email | Focus |
|---|---|---|
| **Student** | `student@sti.edu` | Aarav Nair (Cybersecurity/CTF profile, verified & pending activities) |
| **Faculty** | `faculty@sti.edu` | Prof. Rajesh Verma (Verification, Events, AI Matching, Teams, Allocations) |
| **Admin** | `admin@sti.edu` | Dr. Maya Krishnan (Users, Departments, Categories, AI Config, Audit Logs) |

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLAlchemy 2)
```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

By default, local development uses SQLite (`sti_platform.db`) with automatic idempotent seeding. Set `DATABASE_URL` in `.env` to use **PostgreSQL** in production.

### 2. Frontend (React 19 + TypeScript + Vite + Tailwind)
```powershell
npm install
npm run dev
```
Open `http://localhost:5173`

### 3. Automated Tests
```powershell
cd backend
pytest -v
```

### 4. Docker Compose Deployment (PostgreSQL + Redis + Nginx)
```bash
docker compose up --build
```
