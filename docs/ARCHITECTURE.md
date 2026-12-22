# STI — Architecture & Design Reference

## System Architecture (Modular Monolith)

```mermaid
flowchart TD
  subgraph FE["React 19 + TypeScript + Vite SPA"]
    S[Student Portal]
    F[Faculty Portal]
    A[Admin Portal]
  end
  FE -->|REST /api/v1| API["FastAPI (Auth, RBAC, Validation)"]
  API --> AI["Independent AI Layer (app/ai/)"]
  API --> DB[("PostgreSQL / SQLite dev")]
  API --> RD[("Redis + Celery Workers")]
  API --> FS["Private Evidence Storage (/api/v1/files)"]
```

## Core Design Principles
1. **Strictly 3 Roles**: `STUDENT`, `FACULTY`, `ADMIN`. No HOD role or module exists. `Dean Verified` is purely a configurable verification status.
2. **Independent AI Package**: `backend/app/ai/` has zero imports from `api/` or `models/`. It accepts plain dicts and returns deterministic, explainable scores.
3. **Human-in-the-Loop Verification**: AI analysis updates only `ai_status`, `ai_confidence`, and `ai_analysis` — never `official_status`.
4. **Event-Specific Ranking Weights** (stored in `ai_configuration` and editable by Admin):
   - Relevant Event Experience: **40%**
   - Required Skills (verified = 1.0x, self-declared = 0.55x): **25%**
   - Verified Achievements in relevant category: **20%**
   - Recency (2-year smooth decay): **10%**
   - Verification Reliability: **5%**
5. **Security**: JWT authentication, PBKDF2-SHA256 password hashing, backend role checks on every protected route, owner-checked private file downloads, audit logging of logins/verifications/matching/allocations/config changes.

## API Groups (`/api/v1/`)
- `/auth` — Login, student registration, faculty onboarding, current user profile
- `/students` — Dashboard summary, profile CRUD, faculty student directory
- `/skills` — Catalog, student skills CRUD, faculty skill verification queue
- `/activities` — Activity CRUD, secure file upload, advisory AI check
- `/verification` — Faculty review queue, official decisions + `verification_history`
- `/events` — Categories, event CRUD, applications, invitations, participation history
- `/matching` — Explainable AI matching, side-by-side comparison, team recommendation
- `/allocations` — Allocations, teams, finalization, evaluations, attendance
- `/notifications` — In-app notification feed & read state
- `/analytics` — Real DB KPIs, charts, CSV exports (activities & allocations)
- `/admin` — User provisioning/deactivation, departments, categories, AI config, audit logs
- `/files` — RBAC-protected private evidence file downloads
