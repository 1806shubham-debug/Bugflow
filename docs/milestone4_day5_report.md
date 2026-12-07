# BugFlow – Milestone 4, Day 5: Advanced Reporting & Documentation Report

## 1. Advanced Reporting Audit (Existing Analytics)

Inspected `/api/analytics/overview`, `/api/analytics/projects`, `/api/analytics/projects/<project_id>`, `/api/analytics/trends`, `/api/analytics/modules`, and `/dashboard` in `app.py`:

| Metric | Availability | Actual Calculation & Source Fields |
|---|---|---|
| **Monthly Issue Trends** | **Available** | `GET /api/analytics/trends`: `reported_count` grouped by `DATE_TRUNC('month', created_date)`; `resolved_count` for `status IN ('Resolved', 'Closed')` grouped by `DATE_TRUNC('month', COALESCE(MIN(activity_history.created_at WHERE new_value='Resolved'), resolved_date, updated_date))`. |
| **Bug-Fix Rate (Resolution %)** | **Available** | `GET /api/analytics/overview`: `round((resolved_issues + closed_issues) * 100.0 / total_issues, 2)` where `resolved_issues` = `status = 'Resolved'` and `closed_issues` = `status = 'Closed'`. |
| **Average Resolution Time** | **Available** | `GET /api/analytics/overview`: `AVG(COALESCE(resolution_time_hours, EXTRACT(EPOCH FROM (MIN(activity_history.created_at) - created_date::timestamp))/3600.0, (resolved_date - created_date)*24.0))` in hours and days (`/ 24.0`). |
| **Status & Severity Distribution** | **Available** | `GET /api/analytics/overview` & `/dashboard`: `COUNT(*) FILTER (WHERE status = ...)` and `COUNT(*) FILTER (WHERE severity = ...)` across `issues`. |
| **Project & Module Productivity** | **Available** | `GET /api/analytics/projects` (per-project totals, pending, resolved, resolution %) and `GET /api/analytics/modules` (grouped by `COALESCE(NULLIF(TRIM(component), ''), 'Unassigned')` with status & severity breakdowns). |
| **Defect Density (Defects / KLOC)** | **Unavailable** | `defect_density` returns `{"available": false, "reason": "Code-size denominator (KLOC/LOC) not present in database schema."}` because no `LOC`/`KLOC` table or column exists in the schema. |

## 2. Code Coverage Status
* **Check Performed:** Checked whether `coverage` (`coverage.py`) is installed in the project environment.
* **Result:** `coverage` is **not installed** (`coverage installed: False`). Per project rules, no new dependencies were installed without approval.
* **Status:** **Code coverage has not been measured.**

## 3. Documentation Deliverables Created
1. [docs/API_DOCUMENTATION.md](file:///c:/Users/Shubham/Documents/bugflow-improved/docs/API_DOCUMENTATION.md) — Verified REST API & GitHub webhook reference.
2. [docs/TECHNICAL_DOCUMENTATION.md](file:///c:/Users/Shubham/Documents/bugflow-improved/docs/TECHNICAL_DOCUMENTATION.md) — Architecture, stack, schema, RBAC, pooling, CI/CD, and env var reference.
3. [docs/USER_GUIDE.md](file:///c:/Users/Shubham/Documents/bugflow-improved/docs/USER_GUIDE.md) — Role-based user guide for `ADMIN`, `PROJECT_MANAGER`, `DEVELOPER`, and `TESTER`.
4. [docs/DEPLOYMENT_GUIDE.md](file:///c:/Users/Shubham/Documents/bugflow-improved/docs/DEPLOYMENT_GUIDE.md) — Setup, migrations, pooling, HTTPS/cookies, webhook, and verification checklist.
5. [docs/milestone4_day5_report.md](file:///c:/Users/Shubham/Documents/bugflow-improved/docs/milestone4_day5_report.md) — This Day 5 summary report.

## 4. Remaining Limitations
* **Defect Density:** Remains `available: false` until a code-size (`LOC`/`KLOC`) source is added to the schema.
* **Code Coverage:** Not measured because `coverage.py` is not installed.
* **Unfiltered `GET /api/issues`:** Returns all matching rows without pagination (identified in Day 2 performance testing).
* **Write Benchmarks:** Phase 2 write load testing was not executed because it requires an isolated test database.
