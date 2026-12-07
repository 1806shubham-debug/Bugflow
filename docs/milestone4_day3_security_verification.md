# BugFlow – Milestone 4, Day 3: Focused Runtime Security Verification

**Scope:** Runtime verification of authentication, session cookies, CSRF protection, API authentication, and role-based authorization against [app.py](file:///c:/Users/Shubham/Documents/bugflow-improved/app.py) using Flask's `test_client()` and isolated in-memory configuration.  
*Note: This is a focused runtime verification of targeted controls, not a full penetration test or security certification.*

---

## Verification Summary

| Area | Check | Status | Evidence / Result |
|---|---|---|---|
| **1. `SECRET_KEY`** | Production startup fails when `SECRET_KEY` is missing | **PASS** | `resolve_secret_key()` with `FLASK_ENV=production` and `SECRET_KEY` unset raised `RuntimeError`. |
| **1. `SECRET_KEY`** | Production startup succeeds when `SECRET_KEY` is supplied | **PASS** | `resolve_secret_key()` with `FLASK_ENV=production` and `SECRET_KEY` set returned the supplied secret. |
| **1. `SECRET_KEY`** | Development mode generates a non-hardcoded secret | **PASS** | `resolve_secret_key()` with `FLASK_ENV=development` generated a random non-hardcoded token. |
| **2. Session Cookies** | Production response sets `Secure`, `HttpOnly`, `SameSite=Lax` | **PASS** | `GET /login` over HTTPS with `SESSION_COOKIE_SECURE=True` emitted `Set-Cookie` containing `Secure`, `HttpOnly`, and `SameSite=Lax`. |
| **2. Session Cookies** | Local HTTP development works without `Secure` cookie | **PASS** | `GET /login` over HTTP with `SESSION_COOKIE_SECURE=False` emitted `Set-Cookie` containing `HttpOnly` and `SameSite=Lax` without `Secure`. |
| **3. CSRF** | Missing CSRF token rejected on HTML `POST` | **PASS** | `POST /login` without `csrf_token` returned `"Security check failed"`. |
| **3. CSRF** | Invalid/forged CSRF token rejected on HTML `POST` | **PASS** | `POST /login` with forged `csrf_token` returned `"Security check failed"`. |
| **3. CSRF** | Valid CSRF token accepted on HTML `POST` | **PASS** | `POST /login` with valid `csrf_token` bypassed CSRF block and reached credential validation (`"Invalid email or password"`). |
| **4. API Auth** | Unauthenticated API request rejected | **PASS** | `GET /api/issues` without credentials returned HTTP `401`. |
| **4. API Auth** | Authenticated API request continues working | **PASS** | `GET /api/issues?project_id=PRJ-001` as `USR-001` (`ADMIN`) returned HTTP `200`. |
| **5. Role Auth** | `PROJECT_MANAGER` scoped to managed projects | **PASS** | `USR-002` (`PROJECT_MANAGER`) received `200` on managed `PRJ-001` and `403` on unmanaged `PRJ-002`. |
| **5. Role Auth** | `DEVELOPER` blocked from issue creation | **PASS** | `USR-005` (`DEVELOPER`) received `403` on `POST /api/issues`. |
| **5. Role Auth** | `TESTER` blocked from issue deletion | **PASS** | Active `TESTER` user received `403` on `DELETE /api/issues/BUG-00001`. |
| **Other** | External HTTPS/TLS termination & brute-force rate limiting | **NOT TESTED** | Out of scope for local Flask `test_client()` verification; relies on deployment reverse proxy. |

---

## Execution Details

* **Command Executed:** Focused Python runtime verification script against `app.py` (`FLASK_ENV` toggling, `app.test_client()`, `Set-Cookie` header inspection, CSRF `POST /login` checks, and `X-Test-User-ID` RBAC checks).
* **Outcome:** **13/13 checks PASSED** (exit code `0`).
* **Database Impact:** Zero records modified; no schema or application code changes were made.
