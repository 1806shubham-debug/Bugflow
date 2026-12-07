# BugFlow Technical Documentation

## 1. Project Overview & Architecture
BugFlow is a full-stack defect tracking, sprint planning, and analytics web application built with **Python Flask** and **PostgreSQL (Neon)** using `psycopg` 3. It serves:
- Server-rendered **HTML/Jinja2 + Bootstrap 5** views for interactive workflows.
- **Chart.js** dashboard visualizations hydrated via `/api/analytics/*` `fetch()` calls.
- A **JSON REST API** (`/api/*`) for programmatic issue management and analytics.
- A **GitHub Webhook** (`POST /webhooks/github`) for linking commits to issues.

## 2. Technology Stack
* **Backend:** Python 3.14 / 3.12, Flask (`>=3.0.0`), Werkzeug (`>=3.0.0`), `python-dotenv` (`>=1.0.0`)
* **Database:** PostgreSQL 16/18 (Neon), `psycopg[binary]>=3.2.0`, `psycopg-pool>=3.2.0`
* **Frontend:** HTML5, CSS3 (`static/css/style.css`), Bootstrap 5, Jinja2, vanilla JavaScript, Chart.js
* **CI/CD:** GitHub Actions (`.github/workflows/ci.yml`)

## 3. Folder Structure
```text
bugflow-improved/
├── app.py                     # Main Flask application, routes, RBAC, pooling, APIs
├── schema.sql                 # Core database tables
├── migrate.py                 # Adds users.password_hash if missing
├── import_data.py             # Seeds baseline CSVs from data/
├── setup_admin.py             # Sets admin password hash
├── requirements.txt           # Minimal Python dependencies
├── migrations/                # Additive SQL migrations (milestone2.sql, milestone3.sql)
├── data/                      # Baseline CSV datasets (750 issues, 8 projects, 20 users)
├── templates/                 # Jinja2 templates (auth, dashboard, issues, projects, sprints, users, settings)
├── static/css/style.css       # Custom styling
├── tests/                     # Automated test suites, run_all.py, benchmark_api.py
└── docs/                      # Audits, guides, and Milestone 4 reports
```

## 4. Database Tables & Relationships
* **Core (`schema.sql`):** `users`, `projects` (`project_manager_id -> users`), `workflow_states`, `sprints` (`project_id -> projects`), `issues` (`project_id`, `assigned_to`, `created_by`, `sprint_id`, `duplicate_of_issue_id`), `resolution_suggestions` (`issue_id -> issues`).
* **Milestone 2 (`migrations/milestone2.sql`):** `comments`, `attachments`, `activity_history` (all `ON DELETE CASCADE` on `issues`).
* **Milestone 3 (`migrations/milestone3.sql`):** `commits` (`issue_id -> issues ON DELETE CASCADE`, `UNIQUE(commit_sha)`).

## 5. Authentication & RBAC
* **Session Auth:** `POST /login` verifies `werkzeug.security.check_password_hash`, calls `session.clear()`, and sets `user_id`, `role`, `display_name`, `email`, and `csrf_token`.
* **API Auth:** `@api_login_required` supports HTTP Basic Auth and Flask session cookies (requiring `X-CSRF-Token` or `csrf_token` on state-changing methods).
* **Roles:** `ADMIN`, `PROJECT_MANAGER` (scoped to managed projects), `DEVELOPER` (scoped to assigned issues for edits/status), `TESTER`.

## 6. Issue Lifecycle
Sequential forward-only 5-stage workflow enforced in both HTML and REST API:
`Open` &rarr; `In Progress` &rarr; `Testing` &rarr; `Resolved` &rarr; `Closed` (terminal).

## 7. Connection Pooling
`app.py` uses a lazy, thread-safe `psycopg_pool.ConnectionPool` (`min_size=1`, `max_size=10`, `max_lifetime=1800`, `max_idle=300`, `timeout=15.0`, `check=ConnectionPool.check_connection`). `get_db()` checks out a connection per request; `close_db()` rolls back any unfinished transaction and returns it via `putconn()`.

## 8. CI/CD Workflow (`.github/workflows/ci.yml`)
Runs on push/PR to `main`/`master` using `ubuntu-latest`, a `postgres:18` service container, Python `3.14`, schema + CSV initialization, and `python tests/run_all.py`.

## 9. Configuration Variables (Names Only)
* `DATABASE_URL` — PostgreSQL connection string
* `SECRET_KEY` — Flask session signing key (required in `FLASK_ENV=production`)
* `FLASK_ENV` / `APP_ENV` — Environment mode (`development` or `production`)
* `SESSION_COOKIE_SECURE` — Optional override (`true`/`false`)
* `GITHUB_WEBHOOK_SECRET` — HMAC-SHA256 secret for `/webhooks/github`
