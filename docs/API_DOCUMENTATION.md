# BugFlow REST API & Webhook Documentation

All `/api/*` endpoints are defined in `app.py` and protected by `@api_login_required`.

## Authentication & CSRF

* **HTTP Basic Auth (Recommended for API clients):** `Authorization: Basic <base64(email:password)>` (no CSRF token required).
* **Session Cookie Auth:** Active Flask login session; state-changing requests (`POST`, `PUT`, `DELETE`, `PATCH`) must include `X-CSRF-Token` header or `csrf_token` JSON field.
* **Unauthenticated response:** `401 Unauthorized`.

---

## 1. Issue Endpoints

### `GET /api/issues`
* **Purpose:** List issues with optional filters.
* **Permissions:** Any authenticated user.
* **Query Parameters:** `status`, `priority`, `severity`, `project_id` (all optional).
* **Success (`200 OK`):** `{"success": true, "count": 757, "issues": [...]}`

### `GET /api/issues/<issue_id>`
* **Purpose:** Retrieve a single issue by ID.
* **Permissions:** Any authenticated user.
* **Success (`200 OK`):** `{"success": true, "issue": {...}}`
* **Errors:** `404 Not Found` if `issue_id` does not exist.

### `POST /api/issues`
* **Purpose:** Create a new issue (initial status is always `"Open"`).
* **Permissions:** `ADMIN`, `PROJECT_MANAGER` (managed projects only), `TESTER`. (`DEVELOPER` &rarr; `403`).
* **Required JSON Fields:** `project_id`, `title`, `description`.
* **Optional JSON Fields:** `issue_type` (`Bug`, `Feature Request`, `Enhancement`, `Technical Debt`), `severity` (`Critical`, `High`, `Medium`, `Low`), `priority` (`P1`–`P4`), `assigned_to`, `sprint_id`, `component`, `environment`, `steps_to_reproduce`, `expected_result`, `actual_result`, `business_impact`.
* **Example Request:**
  ```json
  {
    "project_id": "PRJ-001",
    "title": "Login timeout on slow network",
    "description": "Request times out after 10s.",
    "issue_type": "Bug",
    "severity": "High",
    "priority": "P1"
  }
  ```
* **Success (`201 Created`):** `{"success": true, "issue_id": "BUG-00758", "issue": {...}}`
* **Errors:** `400 Bad Request` (validation/unexpected fields), `403 Forbidden`.

### `PUT /api/issues/<issue_id>`
* **Purpose:** Update permitted metadata fields (does **not** update `status`).
* **Permissions:** `ADMIN`, `PROJECT_MANAGER` (managed project), `DEVELOPER` (assigned to them), `TESTER` (created by them).
* **Allowed JSON Fields:** `title`, `description`, `issue_type` (`ALL_ISSUE_TYPES`), `severity`, `priority` (`P0`–`P4`), `component`, `environment`, `steps_to_reproduce`, `expected_result`, `actual_result`, `business_impact`, `resolution_summary`, `root_cause`, `assigned_to`, `sprint_id`, `project_id`.
* **Success (`200 OK`):** `{"success": true, "message": "Issue updated successfully.", "issue": {...}}`
* **Errors:** `400`, `403`, `404`.

### `DELETE /api/issues/<issue_id>`
* **Purpose:** Atomically delete an issue, its `resolution_suggestions`, cascaded DB rows, and physical attachment files.
* **Permissions:** `ADMIN`, or `PROJECT_MANAGER` (managed project only).
* **Success (`200 OK`):** `{"success": true, "message": "Issue 'BUG-00758' deleted successfully."}`
* **Errors:** `400` (if referenced via `duplicate_of_issue_id`), `403`, `404`.

### `PATCH /api/issues/<issue_id>/assign`
* **Purpose:** Assign an issue to an active user.
* **Permissions:** `ADMIN`, `PROJECT_MANAGER` (managed project only).
* **Required JSON:** `{"assigned_to": "USR-005"}`
* **Success (`200 OK`):** `{"success": true, "issue_id": "...", "assigned_to": "USR-005", "assignee_name": "Riley Chen"}`
* **Errors:** `400` (inactive/non-existent user or unexpected fields), `403`, `404`.

### `PATCH /api/issues/<issue_id>/status`
* **Purpose:** Advance issue status sequentially (`Open -> In Progress -> Testing -> Resolved -> Closed`).
* **Permissions:** `ADMIN`, `PROJECT_MANAGER` (managed project), `DEVELOPER` (assigned), `TESTER`.
* **Required JSON:** `{"status": "In Progress"}` (optional `resolution_summary` when moving to `Resolved`).
* **Success (`200 OK`):** `{"success": true, "issue_id": "...", "old_status": "Open", "new_status": "In Progress"}`
* **Errors:** `400` (invalid/skipped transition), `403`, `404`.

### `GET /api/projects/<project_id>/issues`
* **Purpose:** Retrieve all issues for a specific project (supports optional `status`, `priority`, `severity` filters).
* **Success (`200 OK`):** `{"success": true, "project_id": "PRJ-001", "count": 118, "issues": [...]}`
* **Errors:** `404` if project does not exist.

---

## 2. Analytics Endpoints

All analytics endpoints enforce `PROJECT_MANAGER` scoping (managed projects only; `403` on unmanaged projects).

* **`GET /api/analytics/overview`** (optional `?project_id=`): Returns `summary` (counts + `resolution_percentage`), `severity_breakdown`, `resolution_time` (`sample_size`, `average_resolution_hours`, `average_resolution_days`), and `defect_density` (`available: false`, reason: `"Code-size denominator (KLOC/LOC) not present in database schema."`).
* **`GET /api/analytics/projects`**: Returns per-project issue counts and resolution percentages.
* **`GET /api/analytics/projects/<project_id>`**: Returns single-project summary, `resolution_time`, `severity_breakdown`, and `modules`.
* **`GET /api/analytics/trends`** (optional `?project_id=`): Returns monthly `reported_count` and `resolved_count` ordered chronologically (`YYYY-MM`).
* **`GET /api/analytics/modules`** (optional `?project_id=`): Returns module/component defect counts, status breakdown, and severity breakdown (`NULL`/empty grouped as `"Unassigned"`).

---

## 3. GitHub Webhook Endpoint

### `POST /webhooks/github`
* **Purpose:** Receive GitHub `push` events, verify `X-Hub-Signature-256` (HMAC-SHA256 with `GITHUB_WEBHOOK_SECRET`), extract `BUG-\d+` IDs from commit messages, and insert idempotently into `commits`.
* **Responses:** `200 OK` (`processed_commits`, `linked_commits`), `400` (invalid JSON), `401` (missing signature), `403` (invalid signature), `500` (secret not configured).
