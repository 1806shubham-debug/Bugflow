# BugFlow User Guide

## 1. Logging In and Out
1. Open the BugFlow URL (e.g., `http://127.0.0.1:5001/login`).
2. Enter your registered email and password and click **Sign In**.
3. Self-registration is available at `/register` (new accounts are created with the `DEVELOPER` role).
4. Click **Logout** in the sidebar or top bar to clear your session.

## 2. Dashboard Navigation & Filters
* **Sidebar:** Navigate between **Dashboard**, **Projects**, **Issues** (*My Issues* for Developers), **Sprints**, **Backlog**, **Reports** (Admin/PM/Tester), and **Users** / **Database** (Admin only).
* **Project Filter:** Use the project dropdown at the top of `/dashboard` to view system-wide metrics (Admin) or filter KPIs, Chart.js graphs, and module breakdowns to a specific project.

## 3. Creating, Editing & Assigning Issues
* **Create Issue (`/issues/create`):** Available to **Admin**, **Project Manager** (managed projects), and **Tester**. Provide Project, Title, Description, Type, Severity, Priority, and optional Component/Environment/Steps.
* **Edit & Assign (`/issues/<id>/edit`):**
  - **Admin:** Any issue.
  - **Project Manager:** Issues in projects they manage.
  - **Developer:** Issues assigned to them.
  - **Tester:** Issues they created.

## 4. Updating Issue Status
Issues follow a strict 5-stage workflow: **Open &rarr; In Progress &rarr; Testing &rarr; Resolved &rarr; Closed**.
* Open `/issues/<id>` (or use quick buttons on `/sprints/<id>`) and click the next permitted stage button.
* Authorized roles: **Admin**, **Project Manager** (managed projects), **Developer** (assigned issues), and **Tester**.

## 5. Comments, Attachments & Activity History
* On `/issues/<id>`, any logged-in user can post a comment or upload an attachment (`.png`, `.jpg`, `.jpeg`, `.pdf`, `.txt`, max 5 MB).
* The **Activity History** timeline automatically records issue creation, edits, assignments, comments, attachments, sprint assignments, and status changes.
* Linked **GitHub Commits** appear automatically when commits referencing `BUG-XXXXX` are pushed.

## 6. Sprint Management & Backlog
* **Admin** and **Project Manager** can create sprints (`/sprints`), assign backlog issues (`/backlog` or `/sprints/<id>`), and move issues across the 3-column Sprint Board (**To Do**, **In Progress**, **Done**).

## 7. Role Permissions Summary

| Action | ADMIN | PROJECT_MANAGER | DEVELOPER | TESTER |
|---|---|---|---|---|
| View Dashboard & Projects | All | Managed projects | Read-only | Read-only |
| Create Issues | Yes | Managed projects | No | Yes |
| Edit Issues | All | Managed projects | Assigned only | Created only |
| Update Status | All | Managed projects | Assigned only | Yes |
| Delete Issues | All | Managed projects | No | No |
| Manage Sprints & Assign | All | Managed projects | No | No |
| Manage Users & DB Settings | Yes | No | No | No |
