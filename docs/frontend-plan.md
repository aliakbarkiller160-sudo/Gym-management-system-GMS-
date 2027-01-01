# Frontend Plan

Branch: `Frontend-development`

## Decisions (confirmed)

- Stack: **FastAPI + Jinja2 + Tailwind CSS**. Plain server-rendered forms with a small `app.js`; HTMX was not needed.
- Storage: **JSON file** (`data/gym.json`) behind the `Repository` interface, written atomically. SQLite is not used.
- Login: admin-only for now. Member self-service login stays out of scope.
- Currency: PKR (`Rs.`).

## Status

Milestones 1-5 are built: folder structure fixed, all pages below, JSON API, check-in/out, dashboard, admin login.
The API contract in section 5 is implemented as written, plus `POST /payments/{id}/mark-paid`.
The sections below are the original draft, kept for reference; where they mention HTMX, a mock repository or SQLite, the decisions above replace them.

## 1. What the repo is today

- Python OOP project (README): Gym Management System covering members, membership plans, fees/payments, attendance, trainers and admin control.
- Existing code: `Person` (base), `Member`, `Trainer`, `MembershipPlan`, and a console `main.py` demo.
- Constraint from README: the project must demonstrate OOP (encapsulation, inheritance, polymorphism, abstraction). The domain layer must stay in Python classes.
- Gaps found:
  - No `Admin`, `Payment` or `Attendance` classes yet.
  - No persistence layer, no `requirements.txt`, no tests.
  - Folder nesting is broken: `models/models/models/models/main.py` imports `models.plan`, but `plan.py` lives in `models/models/`. Files should be flattened into a single `models/` package (separate PR, not part of this plan).
  - All branches (`main`, `development`, `Ali-Akbar`, `Frontend-development`) currently point to the same commit.

## 2. Framework decision

### Recommendation: FastAPI + Jinja2 templates + HTMX (Python)

| Option | Pros | Cons |
|---|---|---|
| **FastAPI + Jinja2 + HTMX** (recommended) | One language for the team. Reuses the existing OOP classes directly. The same app serves HTML pages and a JSON API, with auto docs at `/docs`. No Node toolchain. HTMX adds dynamic UI (search, inline check-in) without a JS framework. | Less polished component ecosystem than React. Rich client-side interactivity is more manual. |
| Next.js (React/TypeScript) | Best UI/UX ceiling, large component libraries (shadcn/ui), good for a future mobile-like SPA. | Adds a second language and stack. Python domain types have to be duplicated in TypeScript. Two deployments. Heavy for a team whose repo is a beginner-level Python OOP project. Does not show off the OOP requirement. |
| Flask + Jinja2 | Simple, familiar. | No built-in validation or OpenAPI docs. FastAPI covers the same ground with more features. |
| Streamlit / Gradio | Fastest to demo. | Poor fit for multi-page CRUD, roles, and forms. Hard to control layout and routing. Gradio targets ML demos. |

Revisit Next.js only if the client later asks for a standalone SPA or mobile app. The JSON API below keeps that path open.

## 3. Architecture

```
app/
  main.py              # FastAPI app, mounts routers, static, templates
  core/config.py       # settings (USE_MOCK=true by default)
  domain/              # OOP classes (moved from models/ later)
    person.py member.py trainer.py admin.py plan.py payment.py attendance.py
  repositories/
    base.py            # abstract Repository interface (abstraction)
    mock_repo.py       # in-memory seed data, used first
    sqlite_repo.py     # later
  services/            # business rules (expiry, dues, check-in validation)
  api/v1/              # JSON routers (contract below)
  web/                 # HTML routers, call the same services
  templates/
    base.html
    partials/          # HTMX fragments: tables, rows, modals, toasts
    pages/
  static/css/ static/js/htmx.min.js
tests/
requirements.txt       # fastapi, uvicorn, jinja2, python-multipart, pydantic
```

- Styling: Tailwind via CDN or Bootstrap 5 (choose one, no build step).
- Mock-first: `USE_MOCK=true` uses `MockRepository` with seed data, so pages can be built before the DB exists. Moving to a real DB only swaps the repository.
- Auth (phase 2): session cookie login. Roles: `admin`, `trainer`, `member`.

## 4. Pages and components

| Page | Route | Role | Key components |
|---|---|---|---|
| Login | `/login` | all | LoginForm |
| Dashboard | `/` | admin | StatCards (active members, expiring in 7 days, dues pending, today's check-ins), RecentPayments, ExpiringList |
| Members list | `/members` | admin | SearchBar (HTMX live), StatusFilter, MembersTable, Pagination |
| Member detail | `/members/{id}` | admin, member (self) | ProfileCard, PlanBadge, PaymentHistory, AttendanceHistory, AssignTrainer |
| Add/Edit member | `/members/new`, `/members/{id}/edit` | admin | MemberForm, PlanSelect |
| Plans | `/plans` | admin | PlansTable, PlanForm modal |
| Payments | `/payments` | admin | PaymentsTable, RecordPaymentForm, DuesFilter (paid/pending) |
| Attendance | `/attendance` | admin, trainer | CheckInBox (member ID), TodayList, CheckOut button |
| Trainers | `/trainers` | admin | TrainersTable, TrainerForm, AssignedMembers |
| My profile | `/me` | member | ProfileCard, PlanStatus, MyPayments, MyAttendance |

Shared: `base.html` layout, Sidebar/Navbar, Toast, ConfirmModal, EmptyState, StatusBadge.

## 5. API contract (v1, mocked first)

Base: `/api/v1`. JSON. Errors: `{"detail": "message"}` with 400/404/409/422.
List endpoints accept `?q=&page=1&page_size=20` and return `{"items": [...], "total": n, "page": 1, "page_size": 20}`.

### Models

```json
Plan:       { "id": "P-1", "name": "Monthly Standard", "duration_months": 1, "fee": 3000 }
Member:     { "id": "M-101", "name": "Ali Akbar", "phone": "0300-1234567",
              "plan_id": "P-1", "trainer_id": "T-01",
              "start_date": "2027-01-01", "expiry_date": "2027-02-01",
              "status": "active | expired | inactive" }
Trainer:    { "id": "T-01", "name": "Usman Khan", "phone": "0321-7654321",
              "specialization": "Strength & Conditioning" }
Payment:    { "id": "PAY-1", "member_id": "M-101", "amount": 3000,
              "date": "2027-01-01", "status": "paid | pending", "method": "cash | card | bank" }
Attendance: { "id": "A-1", "member_id": "M-101", "date": "2027-01-01",
              "check_in": "07:05", "check_out": "08:30 | null" }
```

### Endpoints

| Method | Path | Notes |
|---|---|---|
| POST | `/auth/login` | `{username, password}` returns session cookie and `{role, user_id}` |
| POST | `/auth/logout` | |
| GET | `/dashboard/stats` | `{active_members, expiring_7d, pending_dues, checkins_today}` |
| GET/POST | `/members` | list/search, create |
| GET/PUT/DELETE | `/members/{id}` | DELETE sets status `inactive` (soft delete) |
| POST | `/members/{id}/assign-trainer` | `{trainer_id}` |
| POST | `/members/{id}/renew` | `{plan_id}` extends `expiry_date` |
| GET/POST | `/plans` | |
| PUT/DELETE | `/plans/{id}` | 409 if plan is in use |
| GET/POST | `/trainers` | |
| GET/PUT/DELETE | `/trainers/{id}` | |
| GET/POST | `/payments` | filter `?member_id=&status=` |
| GET | `/attendance` | filter `?date=&member_id=` |
| POST | `/attendance/check-in` | `{member_id}`; 409 if membership expired or already checked in today |
| POST | `/attendance/{id}/check-out` | |

HTML routes (`web/`) call the same services and return full pages or HTMX partials.

## 6. Milestones

1. Fix the folder structure, add `requirements.txt` and the FastAPI skeleton with `base.html` (separate PR).
2. Mock repository with seed data. Members list, detail and form pages.
3. Plans, Trainers, Payments pages.
4. Attendance check-in/out and Dashboard stats.
5. Login and roles.
6. Real persistence (SQLite with SQLAlchemy) behind the same repository interface.

## 7. Open questions

- Confirm the stack (FastAPI + Jinja2 + HTMX) versus Next.js.
- Tailwind or Bootstrap?
- Is member self-service login in scope, or admin-only?
- Currency and locale: PKR (`Rs.`) confirmed?
- Target database later: SQLite, PostgreSQL, or file/JSON (the course may require this)?
