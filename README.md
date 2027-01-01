# 🏋️ Gym Management System (Python OOP)

## 📌 Problem Statement
Many gyms manage member registrations, fee payments, attendance, and membership records manually. This creates problems such as lost records, payment confusion, duplicate entries, and difficulty tracking memberships. Our project aims to solve these issues by developing a Gym Management System that automates registration, membership management, fee tracking, and attendance in one place, making gym operations easier, faster, and more organized.

## 📖 Project Description
The **Gym Management System** is a software application designed to manage gym operations efficiently. It allows users to register as members, choose membership plans, manage payments, track attendance, and view membership details. Admins can manage members, trainers, and membership packages. The system is developed using **Object-Oriented Programming (OOP)** concepts to ensure organized, reusable, and maintainable code.

## 🚀 Core Features
- **Member Management:** Register new members, update profiles, search records, and track active/expired memberships.
- **Membership Plans:** Create and assign packages (Monthly, Quarterly, Yearly) with expiry tracking.
- **Fee & Payment Tracking:** Record payments, track paid/pending dues, and view payment history.
- **Attendance System:** Daily check-in/check-out tracking with validation for active memberships.
- **Trainer & Admin Control:** Manage trainers, assign trainers to members, and handle system operations.

## 🧠 OOP Concepts Used
- **Encapsulation:** Protecting sensitive member and payment data.
- **Inheritance:** `Member`, `Trainer`, and `Admin` classes inheriting from a base `Person` class.
- **Polymorphism:** Method overriding (e.g., `get_details()`) across user roles.
- **Abstraction:** Clean separation of business logic and data storage.

## 🖥️ Web App (FastAPI + Jinja2 + Tailwind)

### Run it
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 and log in with **admin / admin123**. This demo password is public: change it on the **Account** page right away (the app shows a warning until you do). More admin accounts can be added on the same page.
After 5 wrong passwords in 5 minutes, logins for that username are blocked for a few minutes.
JSON API docs are at http://127.0.0.1:8000/docs.

Data is stored in `data/gym.json` (created with demo data on first run, ignored by git).
Delete that file to reset the demo data.

| Setting | Default | Purpose |
|---|---|---|
| `GMS_DATA_FILE` | `data/gym.json` | Where the JSON data lives |
| `GMS_SECRET_KEY` | generated once, saved in `data/.secret_key` | Signs login cookies. Set it explicitly in production |
| `GMS_HTTPS_ONLY` | `false` | Set `true` when served over HTTPS |

### Tests
```bash
pip install -r requirements-dev.txt
pytest
```

### Styling
The compiled `app/static/css/app.css` is committed, so Node is not needed to run the app.
After changing templates or `app/static/css/input.css`, rebuild it:
```bash
npm install
npm run build:css     # or: npm run watch:css
```

### Project layout
```
main.py              console demo of the OOP classes
models/              OOP domain classes (Person, Member, Trainer, Admin, MembershipPlan, Payment, Attendance)
app/repository.py    storage interface + JSON file implementation
app/services.py      business rules (expiry, renewals, dues, check-in validation)
app/api.py           JSON API  (/api/v1/...)
app/web.py           HTML pages
app/templates/       Jinja2 templates
app/static/          Tailwind CSS, JS, favicon
tests/               pytest suite
docs/frontend-plan.md
```

## 🌿 Repository Branching Structure
- `main` — Production-ready stable code
- `development` — Integration branch for team development
- `<member-name>` — Individual branches for each team member
