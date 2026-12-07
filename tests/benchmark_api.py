"""
BugFlow Milestone 4 - Day 2: Read-Only API Performance Benchmark
Uses Python standard-library modules only for HTTP benchmarking, concurrency, and statistics.
"""
import concurrent.futures
import datetime
import http.cookiejar
import json
import math
import os
import re
import statistics
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if WORKSPACE_ROOT not in sys.path:
    sys.path.insert(0, WORKSPACE_ROOT)

DEFAULT_BASE_URL = os.getenv("BUGFLOW_BASE_URL", "http://127.0.0.1:5001").rstrip("/")
TEST_EMAIL = os.getenv("BUGFLOW_TEST_EMAIL", "alex.morgan@example.org")
TEST_PASSWORD = os.getenv("BUGFLOW_TEST_PASSWORD", "AdminPass123!")

WARMUP_REQUESTS = 5
CONCURRENCY_PLANS = [
    (1, 20),   # 1 worker, 20 requests
    (5, 25),   # 5 workers, 25 requests
    (10, 30),  # 10 workers, 30 requests
]
REQUEST_TIMEOUT_SEC = 15
MAX_CONSECUTIVE_ERRORS = 5
REPORT_PATH = os.path.join(os.path.dirname(__file__), "performance_report.txt")


def is_server_reachable(base_url):
    """Checks whether a BugFlow HTTP server is already listening."""
    try:
        with urllib.request.urlopen(f"{base_url}/login", timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def start_local_server():
    """Starts an in-process threaded WSGI server on an ephemeral localhost port."""
    from werkzeug.serving import make_server
    from app import app

    server = make_server("127.0.0.1", 0, app, threaded=True)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}"


def authenticate_session(base_url):
    """Logs in via GET/POST /login and returns the Cookie header string."""
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

    login_html = opener.open(f"{base_url}/login", timeout=REQUEST_TIMEOUT_SEC).read().decode("utf-8")
    csrf_match = re.search(r'name=["\']csrf_token["\']\s+value=["\']([^"\']+)["\']', login_html)
    if not csrf_match:
        raise RuntimeError("Could not extract CSRF token from /login page.")

    form_data = urllib.parse.urlencode({
        "csrf_token": csrf_match.group(1),
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD,
    }).encode("utf-8")

    resp = opener.open(f"{base_url}/login", data=form_data, timeout=REQUEST_TIMEOUT_SEC)
    if resp.status != 200:
        raise RuntimeError(f"Login failed with HTTP status {resp.status}.")

    cookies = [f"{c.name}={c.value}" for c in cj]
    if not cookies:
        raise RuntimeError("No session cookie received after login.")
    return "; ".join(cookies)


def fetch_existing_issue_id(base_url, cookie_header):
    """Fetches a valid existing issue_id using read-only GET /api/issues."""
    req = urllib.request.Request(
        f"{base_url}/api/issues?project_id=PRJ-001",
        headers={"Cookie": cookie_header},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SEC) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        issues = data.get("issues", [])
        if not issues:
            raise RuntimeError("No issues returned from GET /api/issues?project_id=PRJ-001.")
        return issues[0]["issue_id"]


def percentile(sorted_values, pct):
    """Computes linear-interpolated percentile from a sorted list of floats."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    k = (len(sorted_values) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_values[int(k)]
    return sorted_values[f] * (c - k) + sorted_values[c] * (k - f)


def timed_get(url, cookie_header):
    """Executes one timed GET request and returns (elapsed_ms, status_code, error_str)."""
    req = urllib.request.Request(url, headers={"Cookie": cookie_header}, method="GET")
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SEC) as resp:
            resp.read()
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return elapsed_ms, resp.status, None
    except urllib.error.HTTPError as e:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return elapsed_ms, e.code, f"HTTP {e.code}"
    except Exception as e:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return elapsed_ms, 0, str(e)


def run_endpoint_benchmark(base_url, path, cookie_header):
    """Runs warm-up + concurrency levels for one GET endpoint."""
    url = f"{base_url}{path}"

    # 5 warm-up requests (excluded from metrics)
    for _ in range(WARMUP_REQUESTS):
        _, status, err = timed_get(url, cookie_header)
        if err or status >= 500:
            raise RuntimeError(f"Warm-up failed for {path}: status={status}, err={err}")

    rows = []
    aborted = False

    for workers, total_requests in CONCURRENCY_PLANS:
        latencies_ms = []
        status_counts = {}
        error_count = 0
        consecutive_errors = 0

        batch_start = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(timed_get, url, cookie_header) for _ in range(total_requests)]
            for fut in concurrent.futures.as_completed(futures):
                elapsed_ms, status, err = fut.result()
                latencies_ms.append(elapsed_ms)
                status_counts[status] = status_counts.get(status, 0) + 1
                if err or status >= 400 or status == 0:
                    error_count += 1
                    consecutive_errors += 1
                    if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                        aborted = True
                        break
                else:
                    consecutive_errors = 0

        batch_wall_sec = max(time.perf_counter() - batch_start, 1e-6)
        completed = len(latencies_ms)
        sorted_lat = sorted(latencies_ms)

        avg_ms = statistics.mean(sorted_lat) if sorted_lat else 0.0
        med_ms = statistics.median(sorted_lat) if sorted_lat else 0.0
        p95_ms = percentile(sorted_lat, 95)
        p99_ms = percentile(sorted_lat, 99)
        rps = completed / batch_wall_sec
        err_rate = (error_count / completed * 100.0) if completed else 100.0

        rows.append({
            "endpoint": path,
            "workers": workers,
            "requests": completed,
            "avg_ms": avg_ms,
            "median_ms": med_ms,
            "p95_ms": p95_ms,
            "p99_ms": p99_ms,
            "rps": rps,
            "statuses": ", ".join(f"{k}:{v}" for k, v in sorted(status_counts.items())),
            "error_rate": err_rate,
        })

        if aborted:
            raise RuntimeError(
                f"Aborted {path} at concurrency={workers} after {MAX_CONSECUTIVE_ERRORS} consecutive errors."
            )

    return rows


def format_report(all_rows, issue_id, target_mode):
    """Formats a concise benchmark table and Phase 2 notice without exposing secrets."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "=" * 112,
        "BugFlow Milestone 4 - Day 2: Read-Only API Performance Benchmark Report",
        "=" * 112,
        f"Timestamp          : {timestamp}",
        f"Server Mode        : {target_mode}",
        f"Auth Method        : Session Cookie (POST /login)",
        f"Sample Issue ID    : {issue_id}",
        f"Warm-up Requests   : {WARMUP_REQUESTS} per endpoint (excluded from statistics)",
        f"Concurrency Plans  : 1 worker (20 reqs), 5 workers (25 reqs), 10 workers (30 reqs)",
        "-" * 112,
        f"{'Endpoint':<44} | {'C':>2} | {'N':>3} | {'Avg(ms)':>8} | {'Med(ms)':>8} | {'P95(ms)':>8} | {'P99(ms)':>8} | {'RPS':>6} | {'Err%':>5} | {'Status'}",
        "-" * 112,
    ]

    for r in all_rows:
        lines.append(
            f"{r['endpoint']:<44} | {r['workers']:>2} | {r['requests']:>3} | "
            f"{r['avg_ms']:>8.1f} | {r['median_ms']:>8.1f} | {r['p95_ms']:>8.1f} | "
            f"{r['p99_ms']:>8.1f} | {r['rps']:>6.2f} | {r['error_rate']:>4.1f}% | {r['statuses']}"
        )

    lines.extend([
        "=" * 112,
        "Phase 2 - Write Testing: NOT IMPLEMENTED / NOT EXECUTED.",
        "Reason: Write benchmarks (POST/PUT/PATCH/DELETE) require an isolated test database.",
        "=" * 112,
    ])
    return "\n".join(lines)


def main():
    local_server = None
    base_url = DEFAULT_BASE_URL
    target_mode = f"External server ({DEFAULT_BASE_URL})"

    if not is_server_reachable(base_url):
        local_server, base_url = start_local_server()
        target_mode = "In-process threaded WSGI test server (localhost ephemeral port)"

    try:
        print(f"Authenticating session on {target_mode}...")
        cookie_header = authenticate_session(base_url)
        issue_id = fetch_existing_issue_id(base_url, cookie_header)

        endpoints = [
            "/api/issues",
            "/api/issues?status=Open&project_id=PRJ-001",
            f"/api/issues/{issue_id}",
            "/api/analytics/overview",
            "/api/analytics/trends",
            "/api/analytics/modules",
        ]

        all_rows = []
        for idx, ep in enumerate(endpoints, 1):
            print(f"[{idx}/{len(endpoints)}] Benchmarking GET {ep} ...")
            rows = run_endpoint_benchmark(base_url, ep, cookie_header)
            all_rows.extend(rows)

        report_text = format_report(all_rows, issue_id, target_mode)
        print("\n" + report_text)

        with open(REPORT_PATH, "w", encoding="utf-8") as f:
            f.write(report_text + "\n")
        print(f"\nReport saved to {REPORT_PATH}")
    finally:
        if local_server is not None:
            local_server.shutdown()


if __name__ == "__main__":
    main()
