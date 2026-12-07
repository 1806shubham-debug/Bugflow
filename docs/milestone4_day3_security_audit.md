# BugFlow – Milestone 4, Day 3: Security Audit Report

**Scope:** Read-only security audit of `C:\Users\Shubham\Documents\bugflow-improved` (Flask + `psycopg` 3 + PostgreSQL + Jinja2 + REST API + GitHub Webhook).  
**No code, schema, dependencies, or tests were modified.**

---

## Summary Table

| # | Security Area | Status | Notes |
|---|---|---|---|
| 1 | Authentication & Session Security | **NEEDS REVIEW** | Strong hashing & `session.clear()` on login; hardcoded `SECRET_KEY` fallback & missing `SESSION_COOKIE_SECURE` / `PERMANENT_SESSION_LIFETIME`. |
| 2 | Role-Based Authorization & IDOR | **PASS** | Roles (`ADMIN`, `PROJECT_MANAGER`, `DEVELOPER`, `TESTER`) and PM project ownership enforced across web & API routes; `GET /api/issues` & `/issues` are intentionally readable by all authenticated users. |
| 3 | SQL Injection | **PASS** | All user inputs passed as `%s` bind parameters; `f"""..."""` queries only interpolate hardcoded server-side `scope_filter` strings (`WHERE i.project_id = %s`); dynamic `PUT` columns use `psycopg.sql.Identifier` + whitelist. |
| 4 | Cross-Site Scripting (XSS) | **PASS** | Zero `\|safe` or `Markup(...)` in templates; `dashboard.html` escapes module names via `escapeHtml()` (`div.textContent = str; return div.innerHTML;`). |
| 5 | Cross-Site Request Forgery (CSRF) | **PASS** | `@app.before_request def csrf_protect()` validates `csrf_token` on HTML `POST`; `@api_login_required` enforces `X-CSRF-Token` / `csrf_token` with `secrets.compare_digest()` for session-authenticated `POST/PUT/DELETE/PATCH`. |
| 6 | Input Validation & File Uploads | **PASS** | Extension whitelist (`ALLOWED_EXTENSIONS`), 5 MB cap (`MAX_CONTENT_LENGTH` + byte check), `secure_filename()`, randomized `stored_filename`, `abspath` prefix check, and `@login_required` on download. |
| 7 | GitHub Webhook Security | **PASS** | Fails closed (`500`) if `GITHUB_WEBHOOK_SECRET` is unset; verifies `X-Hub-Signature-256` via HMAC-SHA256 + `secrets.compare_digest()`; ignores non-`push` events; idempotent `ON CONFLICT (commit_sha) DO NOTHING`. |

---

## Detailed Findings

### Finding 1: Hardcoded `SECRET_KEY` Fallback & Missing Session Cookie Hardening
* **Severity:** Medium
* **Location:** [app.py:34-36](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py#L34-L36)
* **Evidence:**
  ```python
  app.secret_key = os.getenv("SECRET_KEY", "bugflow-secret-session-key-dev-2026")
  app.config["SESSION_COOKIE_HTTPONLY"] = True
  app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
  ```
* **Risk & Status:** **Potential Concern** (for production deployment). If `SECRET_KEY` is omitted from environment variables in production, Flask falls back to a known string, allowing session cookie forgery. Additionally, `SESSION_COOKIE_SECURE` and `PERMANENT_SESSION_LIFETIME` are not configured.
* **Recommended Minimal Fix:** Require `SECRET_KEY` in production (or fail fast when `FLASK_ENV == "production"`), set `app.config["SESSION_COOKIE_SECURE"] = True` when served over HTTPS, and set `app.config["PERMANENT_SESSION_LIFETIME"] = datetime.timedelta(hours=8)`.

---

### Finding 2: `csrf_protect()` Uses `!=` Instead of `secrets.compare_digest()` for HTML Forms
* **Severity:** Informational / Low
* **Location:** [app.py:242-246](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py#L242-L246)
* **Evidence:**
  ```python
  if not token or token != session.get("csrf_token"):
  ```
* **Risk & Status:** **Potential Concern** (minor timing-attack surface compared to `api_login_required` at [app.py:2113](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py#L2113), which already uses `secrets.compare_digest()`).
* **Recommended Minimal Fix:** Replace `token != session.get("csrf_token")` with `not secrets.compare_digest(str(token), str(session.get("csrf_token", "")))`.

---

### Finding 3: `csrf_protect()` Bypasses `/api/*` Prefix Relying on `@api_login_required`
* **Severity:** Informational
* **Location:** [app.py:238-240](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py#L238-L240), [app.py:2105-2118](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py#L2105-L2118)
* **Evidence:** `csrf_protect()` skips `/api/` so API clients receive JSON `403` instead of an HTML redirect, and `@api_login_required` enforces `X-CSRF-Token` / `csrf_token` for `auth_type == "session"`.
* **Risk & Status:** **Verified Safe** today because every `/api/*` route uses `@api_login_required`. Any future `/api/*` route added without `@api_login_required` would bypass CSRF.
* **Recommended Minimal Fix:** Keep `@api_login_required` mandatory on all `/api/*` routes.

---

### Finding 4: Strong Areas Verified by Code Inspection
* **Authentication ([app.py:382-435](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py#L382-L435)):** Uses `werkzeug.security.check_password_hash` / `generate_password_hash`, blocks inactive accounts, calls `session.clear()` on login (preventing session fixation) and `/logout`.
* **RBAC & IDOR ([app.py:350-370, 1143-1155, 1765-1825, 2157-2770](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py#L350-L370)):** `ADMIN`, `PROJECT_MANAGER`, `DEVELOPER`, and `TESTER` boundaries are enforced server-side; PMs are scoped to `project_manager_id == user_id` across analytics, dashboard, HTML status/sprint routes, and REST APIs.
* **SQL Injection:** Parameterized `%s` queries throughout; `api_issue_update` uses `allowed_fields` whitelist + `psycopg.sql.Identifier`.
* **XSS & File Uploads:** Jinja2 autoescaping active with no `|safe`/`Markup`; uploads validate extension, 5 MB limit, `secure_filename()`, randomized disk names, and `abspath` prefix check.
* **GitHub Webhook ([app.py:2887-2990](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py#L2887-L2990)):** Fails closed (`500`) when secret is missing, verifies `X-Hub-Signature-256` with `secrets.compare_digest()`, validates issue existence, and deduplicates via `ON CONFLICT (commit_sha) DO NOTHING`.
