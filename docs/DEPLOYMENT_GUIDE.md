# BugFlow Deployment Guide

## 1. Prerequisites
* Python 3.12+ (tested on Python 3.12 and 3.14)
* PostgreSQL 16+ (or Neon PostgreSQL)
* Git

## 2. Virtual Environment & Dependencies
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Environment Variables (`.env`)
Create a `.env` file in the project root (never commit `.env` to Git):
```env
DATABASE_URL=postgresql://<user>:<password>@<host>/<dbname>?sslmode=require
SECRET_KEY=<generate-a-long-random-hex-secret>
FLASK_ENV=production
GITHUB_WEBHOOK_SECRET=<optional-webhook-hmac-secret>
```
* **`SECRET_KEY` Requirement:** When `FLASK_ENV=production` (or `APP_ENV=production`), `app.py` fails fast with `RuntimeError` if `SECRET_KEY` is missing.
* **Secure Cookies:** In production mode, `SESSION_COOKIE_SECURE` is automatically enabled (`True`), alongside `SESSION_COOKIE_HTTPONLY=True` and `SESSION_COOKIE_SAMESITE="Lax"`. Serve the app behind HTTPS in production.

## 4. Database Initialization & Migrations
Run in order on a fresh PostgreSQL database:
1. Apply `schema.sql`, `migrations/milestone2.sql`, and `migrations/milestone3.sql`.
2. Run `python migrate.py` (ensures `users.password_hash`).
3. Seed baseline data: `python import_data.py`.
4. Configure an Admin password: `python setup_admin.py --user-id USR-001`.

## 5. Connection Pool Configuration
`app.py` configures `psycopg_pool.ConnectionPool` (`min_size=1`, `max_size=10`, `max_lifetime=1800`, `max_idle=300`, `timeout=15.0`, `check=ConnectionPool.check_connection`). Adjust `max_size` if your PostgreSQL plan or WSGI worker count requires different per-process limits.

## 6. Running the Application
* **Local Development:** `python app.py` (listens on `127.0.0.1:5001`).
* **Production:** Run behind a production WSGI server (e.g., Gunicorn/Waitress) with HTTPS termination.

## 7. GitHub Webhook Setup
1. Set `GITHUB_WEBHOOK_SECRET` in `.env` / host environment.
2. In GitHub **Settings &rarr; Webhooks &rarr; Add webhook**, set Payload URL to `https://<your-domain>/webhooks/github`, Content type to `application/json`, Secret to your `GITHUB_WEBHOOK_SECRET`, and select **Just the push event**.

## 8. Deployment Verification Checklist
- [ ] `DATABASE_URL` and `SECRET_KEY` set in environment (not committed).
- [ ] `schema.sql`, `milestone2.sql`, `milestone3.sql`, and `migrate.py` applied.
- [ ] HTTPS enabled so `SESSION_COOKIE_SECURE=True` works cleanly.
- [ ] `/login`, `/dashboard`, and `/api/issues` verified.
- [ ] `python tests/run_all.py` passes against test database.
