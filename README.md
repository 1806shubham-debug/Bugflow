# BugFlow — Intelligent Defect Tracking & Project Analytics System

BugFlow is a full-stack defect tracking, sprint planning, and project analytics web application built with **Python Flask** and **PostgreSQL (Neon)**.

---

## Key Features (Milestones 1–4)

* **Milestone 1 — Core Defect Tracking & RBAC:** Session-based authentication, role-based access control (`ADMIN`, `PROJECT_MANAGER`, `DEVELOPER`, `TESTER`), issue CRUD, search/filtering, and PostgreSQL persistence.
* **Milestone 2 — Workflow & Collaboration:** Strict 5-stage sequential workflow (`Open -> In Progress -> Testing -> Resolved -> Closed`), comments, validated file attachments (whitelist + 5 MB cap), activity history timeline, sprint planning, and 3-column Sprint Board.
* **Milestone 3 — REST API, GitHub Integration, Analytics & CI/CD:**
  - JSON REST API (`/api/issues/*`, `/api/projects/<id>/issues`, `/api/analytics/*`) with HTTP Basic Auth and session CSRF protection.
  - Signed GitHub `push` webhook (`POST /webhooks/github`) linking commits (`BUG-XXXXX`) to issues.
  - Admin Dashboard with 9 KPI cards, Chart.js visualizations, and project filtering.
  - GitHub Actions CI pipeline (`.github/workflows/ci.yml`).
* **Milestone 4 — Testing, Optimization & Finalization:**
  - `psycopg_pool.ConnectionPool` database connection pooling.
  - Hardened `SECRET_KEY`, `SESSION_COOKIE_SECURE`, and constant-time CSRF comparison.
  - Read-only API performance benchmarking, security verification, usability audit, and complete documentation.

---

## Technology Stack

* **Backend:** Python 3.12 / 3.14, Flask, Werkzeug, `python-dotenv`
* **Database:** PostgreSQL 16+ (Neon), `psycopg[binary]`, `psycopg-pool`
* **Frontend:** HTML5, CSS3, Bootstrap 5, Jinja2, JavaScript, Chart.js
* **CI/CD:** GitHub Actions

---

## Project Structure

```text
bugflow-improved/
├── app.py                     # Flask application, routes, RBAC, pooling, REST APIs
├── schema.sql                 # Core database schema
├── migrate.py                 # Ensures users.password_hash column
├── import_data.py             # Seeds baseline CSV data from data/
├── setup_admin.py             # Configures administrator password hash
├── requirements.txt           # Python dependencies
├── migrations/                # Additive SQL migrations (milestone2.sql, milestone3.sql)
├── data/                      # Baseline CSV datasets
├── templates/                 # Jinja2 HTML templates
├── static/css/style.css       # Custom styles
├── tests/                     # Test suites, run_all.py, benchmark_api.py, reports
└── docs/                      # API, Technical, User, Deployment guides & M4 reports
```

---

## Installation & Setup

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell: .venv\Scripts\Activate.ps1
   # Linux/macOS: source .venv/bin/activate
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure environment variables (`.env`):**
   Create a `.env` file in the project root (never commit `.env`):
   ```env
   DATABASE_URL=postgresql://<user>:<password>@<host>/<dbname>?sslmode=require
   SECRET_KEY=<your-random-secret-key>
   FLASK_ENV=development
   GITHUB_WEBHOOK_SECRET=<your-webhook-secret>
   ```
4. **Initialize PostgreSQL/Neon database:**
   - Apply `schema.sql`, `migrations/milestone2.sql`, and `migrations/milestone3.sql`.
   - Run `python migrate.py`
   - Run `python import_data.py`
   - Run `python setup_admin.py --user-id USR-001`

---

## Running the Application

```bash
python app.py
```
The local development server listens on `http://127.0.0.1:5001`. For production deployments, use a WSGI server behind HTTPS (see [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)).

---

## Running the Test Suite

Execute all five in-process test suites sequentially:
```bash
python tests/run_all.py
```

---

## Documentation & Reports

* **API Documentation:** [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)
* **Technical Documentation:** [docs/TECHNICAL_DOCUMENTATION.md](docs/TECHNICAL_DOCUMENTATION.md)
* **User Guide:** [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
* **Deployment Guide:** [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)
* **GitHub Webhook Setup:** See [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) (`POST /webhooks/github` with `X-Hub-Signature-256` and `GITHUB_WEBHOOK_SECRET`).
* **Performance Reports:** [tests/performance_report.txt](tests/performance_report.txt) and [tests/performance_report_after_pooling.txt](tests/performance_report_after_pooling.txt)
* **Security Reports:** [docs/milestone4_day3_security_audit.md](docs/milestone4_day3_security_audit.md) and [docs/milestone4_day3_security_verification.md](docs/milestone4_day3_security_verification.md)
