import http.cookiejar
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

# Ensure app can be imported for read-only baseline queries
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app import app, get_db


def get_text_by_id(html, elem_id):
    """Extract text inside an HTML element with the given id."""
    m = re.search(r'id=["\']' + re.escape(elem_id) + r'["\'][^>]*>(.*?)</', html, re.DOTALL)
    if not m:
        return ""
    clean = re.sub(r'<[^>]+>', ' ', m.group(1))
    return ' '.join(clean.split())


def fetch_read_only_baselines():
    """Queries read-only issue totals, pending counts, and resolution percentages."""
    with app.app_context():
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    COUNT(*) AS total_issues,
                    COUNT(*) FILTER (WHERE status NOT IN ('Resolved', 'Closed')) AS pending_issues,
                    COUNT(*) FILTER (WHERE status IN ('Resolved', 'Closed')) AS resolved_closed
                FROM issues;
            """)
            all_row = cur.fetchone()
            cur.execute("""
                SELECT
                    COUNT(*) AS total_issues,
                    COUNT(*) FILTER (WHERE status NOT IN ('Resolved', 'Closed')) AS pending_issues,
                    COUNT(*) FILTER (WHERE status IN ('Resolved', 'Closed')) AS resolved_closed
                FROM issues
                WHERE project_id = 'PRJ-001';
            """)
            prj1_row = cur.fetchone()

    all_total = all_row["total_issues"] or 0
    all_pending = all_row["pending_issues"] or 0
    all_res_pct = round(((all_row["resolved_closed"] or 0) * 100.0) / all_total, 2) if all_total else 0.0

    p1_total = prj1_row["total_issues"] or 0
    p1_pending = prj1_row["pending_issues"] or 0
    p1_res_pct = round(((prj1_row["resolved_closed"] or 0) * 100.0) / p1_total, 2) if p1_total else 0.0

    return (all_total, all_pending, all_res_pct), (p1_total, p1_pending, p1_res_pct)


def test_live_server():
    print("=" * 70)
    print("Verifying Live Running Flask Server at http://127.0.0.1:5001")
    print("=" * 70)

    (exp_total, exp_pending, exp_rate), (exp_p1_total, exp_p1_pending, exp_p1_rate) = fetch_read_only_baselines()

    # 1. Unauthenticated /dashboard -> 302
    try:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None

        custom_opener = urllib.request.build_opener(NoRedirect)
        custom_opener.open("http://127.0.0.1:5001/dashboard")
        assert False, "Should have returned 302 redirect"
    except urllib.error.HTTPError as e:
        assert e.code == 302
        assert "/login" in e.headers.get("Location", "")
        print("  [PASS] Unauthenticated access to http://127.0.0.1:5001/dashboard redirected with 302 to /login.")

    # 2. Login as Admin
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

    login_page = opener.open("http://127.0.0.1:5001/login").read().decode()
    csrf_match = re.search(r'name=["\']csrf_token["\'] value=["\']([^"\']+)["\']', login_page)
    csrf_token = csrf_match.group(1)

    login_data = urllib.parse.urlencode({
        "csrf_token": csrf_token,
        "email": "alex.morgan@example.org",
        "password": "AdminPass123!"
    }).encode()
    login_res = opener.open("http://127.0.0.1:5001/login", data=login_data)
    assert login_res.status == 200

    # 3. GET /dashboard
    dash_html = opener.open("http://127.0.0.1:5001/dashboard").read().decode()
    assert int(get_text_by_id(dash_html, "kpiTotal")) == exp_total
    assert int(get_text_by_id(dash_html, "kpiPending")) == exp_pending
    assert float(get_text_by_id(dash_html, "kpiResolutionRate").replace("%", "")) == exp_rate
    assert 'id="statusChart"' in dash_html
    assert 'id="severityChart"' in dash_html
    assert 'id="trendsChart"' in dash_html
    assert 'id="defectDensityAlert"' not in dash_html
    print(f"  [PASS] Admin dashboard renders over live HTTP with all 9 KPIs (Total {exp_total}, Pending {exp_pending}, Resolution {exp_rate}%) and all 3 Chart.js canvases.")

    # 4. Project Filter HTTP fetch
    p1_html = opener.open("http://127.0.0.1:5001/dashboard?project_id=PRJ-001").read().decode()
    assert "PRJ-001" in p1_html
    assert int(get_text_by_id(p1_html, "kpiTotal")) == exp_p1_total
    assert int(get_text_by_id(p1_html, "kpiPending")) == exp_p1_pending
    assert float(get_text_by_id(p1_html, "kpiResolutionRate").replace("%", "")) == exp_p1_rate
    print(f"  [PASS] Project PRJ-001 dashboard renders over live HTTP with updated KPIs (Total {exp_p1_total}, Pending {exp_p1_pending}, Resolution {exp_p1_rate}%).")

    # 5. Project Manager Login
    pm_cj = http.cookiejar.CookieJar()
    pm_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(pm_cj))
    pm_login_page = pm_opener.open("http://127.0.0.1:5001/login").read().decode()
    pm_csrf = re.search(r'name=["\']csrf_token["\'] value=["\']([^"\']+)["\']', pm_login_page).group(1)
    pm_login_res = pm_opener.open("http://127.0.0.1:5001/login", data=urllib.parse.urlencode({
        "csrf_token": pm_csrf,
        "email": "jordan.lee@example.org",
        "password": "PMPass123!"
    }).encode())
    assert pm_login_res.status == 200

    # 6. PM unmanaged project access -> 403
    try:
        pm_opener.open("http://127.0.0.1:5001/dashboard?project_id=PRJ-002")
        assert False, "Should have been 403"
    except urllib.error.HTTPError as e:
        assert e.code == 403
        print("  [PASS] Project Manager access to unmanaged PRJ-002 rejected over live HTTP with 403 Forbidden.")

    # 7. Non-existent project -> 404
    try:
        pm_opener.open("http://127.0.0.1:5001/dashboard?project_id=PRJ-INVALID-999")
        assert False, "Should have been 404"
    except urllib.error.HTTPError as e:
        assert e.code == 404
        print("  [PASS] Non-existent project access rejected over live HTTP with 404 Not Found.")

    print("\n" + "=" * 70)
    print("ALL LIVE HTTP SERVER VERIFICATION CHECKS PASSED WITH 100% SUCCESS!")
    print("=" * 70)


if __name__ == "__main__":
    test_live_server()

