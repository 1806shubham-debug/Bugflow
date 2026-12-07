# BugFlow – Testing Report

This report summarizes the verified test results, security checks, usability checks, performance measurements, and known limitations for BugFlow (`app.py`).

---

## 1. Automated Test Suites

### In-Process Regression Suite (`tests/run_all.py`)
All 5 test suites passed (`exit code 0`, total duration `170.62s`):

| Suite | Scope | Result | Duration |
| --- | --- | --- | --- |
| `tests/test_analytics.py` | Analytics endpoints, project scoping, monthly trends, module productivity (13 scenarios) | PASSED | 23.06s |
| `tests/test_dashboard.py` | Admin/PM dashboard metrics, KPI cards, chart data, access control (8 scenarios) | PASSED | 20.45s |
| `tests/test_github.py` | Signed GitHub `push` webhook, `BUG-XXXXX` commit linking, deduplication (10 scenarios) | PASSED | 9.01s |
| `tests/test_api.py` | REST API CRUD, assignment, status transitions, Basic Auth & CSRF | PASSED | 27.24s |
| `tests/test_app.py` | Core UI, authentication, RBAC, sprints, attachments, and regression checks #21–23 | PASSED | 90.86s |

### Live Server Verification (`tests/test_live_server.py`)
Executed against `http://127.0.0.1:5001` connected to the live Neon PostgreSQL database (`5/5` checks passed, `exit code 0`):
- Verified login and dashboard counts dynamically against Neon (`757` total issues, `321` pending, `57.6%` resolution rate).
- Verified `PRJ-001` filtered view (`118` total, `57` pending, `51.69%` resolution rate).
- Verified RBAC scoping (`PROJECT_MANAGER` receives HTTP `403` on unmanaged `PRJ-002`) and HTTP `404` on invalid project `PRJ-INVALID-999`.

---

## 2. Security Verification

Focused runtime verification (`13/13` checks passed) and code review confirmed:
- **`SECRET_KEY` Handling:** `resolve_secret_key()` raises `RuntimeError` if `SECRET_KEY` is missing when `FLASK_ENV=production` / `APP_ENV=production`, and generates a random token in development.
- **Session Cookies:** `SESSION_COOKIE_HTTPONLY=True`, `SESSION_COOKIE_SAMESITE="Lax"`, and `SESSION_COOKIE_SECURE` enabled automatically in production mode. `session.clear()` is called on login and logout.
- **CSRF Protection:** `csrf_protect()` checks HTML `POST` forms using `secrets.compare_digest()`; `api_login_required()` enforces `X-CSRF-Token` for session-authenticated mutating API requests (`POST`, `PUT`, `PATCH`, `DELETE`).
- **SQL Injection & XSS:** Queries use `psycopg` 3 `%s` bind parameters (and `psycopg.sql.Identifier` for whitelisted `PUT` columns). Jinja2 autoescaping is active with no `|safe` or `Markup` bypasses; `dashboard.html` escapes dynamic module names with `escapeHtml()`.
- **File Uploads:** Validates allowed extensions, 5 MB limit, `secure_filename()`, randomized stored names, and `abspath` prefix checks.
- **GitHub Webhook:** Fails closed (`500`) when `GITHUB_WEBHOOK_SECRET` is unset, verifies `X-Hub-Signature-256` with `secrets.compare_digest()`, and deduplicates commits via `ON CONFLICT (commit_sha) DO NOTHING`.

---

## 3. Usability & Permission Guard Verification

- Inspected `templates/issues/detail.html` and `templates/sprints/board.html` and confirmed UI action buttons are guarded by `can_edit(issue)`, `can_delete(issue)`, and `can_update_status(issue)`.
- Confirmed via `test_client()` that `DEVELOPER` users do not see `Edit Issue` or `Delete Issue` modals on unassigned issues, while `ADMIN` users retain full controls.

---

## 4. Performance Benchmarks (`tests/benchmark_api.py`)

Read-only GET endpoints were benchmarked against Neon PostgreSQL before and after introducing `psycopg_pool.ConnectionPool` (`min_size=1`, `max_size=10`):
- **Reports:** [tests/performance_report.txt](../tests/performance_report.txt) (baseline) and [tests/performance_report_after_pooling.txt](../tests/performance_report_after_pooling.txt) (after pooling).
- **Post-Pooling Result:** `450` GET requests across concurrency `1`, `5`, and `10` completed with `0.0%` errors and ~48%–82.5% latency reduction on single-issue, filtered-issue, and analytics endpoints:
  - `/api/issues/BUG-00757` (C=1): `502.1 ms` avg (`1.99 RPS`)
  - `/api/issues?status=Open&project_id=PRJ-001` (C=10): `575.0 ms` avg (`15.87 RPS`)
  - `/api/analytics/overview` (C=1): `622.5 ms` avg (`1.60 RPS`)
  - `/api/analytics/modules` (C=10): `540.8 ms` avg (`18.04 RPS`)
  - Unfiltered `/api/issues` (returns all rows without pagination) averaged `1401.3 ms` at C=1 and `4160.7 ms` at C=10.

---

## 5. Known Limitations

- **Code Coverage:** Not measured because `coverage.py` is not installed in the project environment.
- **Write Load Benchmarks:** Phase 2 write benchmarks (`POST`, `PUT`, `PATCH`, `DELETE`) were not executed because they require an isolated test database.
- **Defect Density Metric:** `/api/analytics/overview` returns `defect_density: {"available": false}` because the database schema does not store codebase size (`LOC`/`KLOC`).
- **Unfiltered `GET /api/issues`:** Returns all matching rows without pagination, making unfiltered list queries slower under higher concurrency.
- **External Proxy Controls:** TLS termination and brute-force rate limiting are not handled by Flask itself and rely on a production reverse proxy if deployed.
