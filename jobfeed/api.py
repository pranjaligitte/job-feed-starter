"""Minimal HTTP API exposing the job feed search endpoint."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from jobfeed.feed import load, search

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"


def _parse_bool(value):
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValueError("Invalid boolean value for fresher_only; expected true or false.")


def query_jobs(city=None, q=None, fresher_only=True, data_path=DEFAULT_DATA_PATH):
    """Load jobs, filter via feed.search, and sort newest first."""
    jobs = load(str(data_path))
    matched = search(jobs, city=city, role_contains=q, fresher_only=fresher_only)
    return sorted(matched, key=lambda job: job.get("posted_on") or "", reverse=True)


def _json_response(status_code, payload):
    body = json.dumps(payload, indent=2).encode("utf-8")
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Content-Length": str(len(body)),
    }
    return status_code, headers, body


def handle_request(method, target, data_path=DEFAULT_DATA_PATH):
    """Handle an HTTP request and return (status_code, headers, body_bytes)."""
    if method != "GET":
        return _json_response(405, {"error": "Method not allowed"})

    parsed = urlsplit(target)
    if parsed.path not in {"/jobs", "/jobs/"}:
        return _json_response(404, {"error": "Not found"})

    params = parse_qs(parsed.query, keep_blank_values=True)
    city = params.get("city", [None])[0]
    q = params.get("q", [None])[0]
    raw_fresher = params.get("fresher_only", [None])[0]

    try:
        fresher_only = _parse_bool(raw_fresher) if raw_fresher is not None and raw_fresher.strip() else True
        results = query_jobs(city=city, q=q, fresher_only=fresher_only, data_path=data_path)
    except ValueError as exc:
        return _json_response(400, {"error": str(exc)})
    except (OSError, json.JSONDecodeError):
        return _json_response(500, {"error": "Failed to load job data"})

    return _json_response(200, results)


def make_handler(data_path=DEFAULT_DATA_PATH):
    class JobFeedHandler(BaseHTTPRequestHandler):
        def _dispatch(self):
            status_code, headers, body = handle_request(self.command, self.path, data_path=data_path)
            self.send_response(status_code)
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        do_GET = _dispatch
        do_POST = _dispatch
        do_PUT = _dispatch
        do_PATCH = _dispatch
        do_DELETE = _dispatch

        def log_message(self, format, *args):
            if os.environ.get("JOBFEED_VERBOSE") == "1":
                super().log_message(format, *args)

    return JobFeedHandler


def create_server(host="127.0.0.1", port=8000, data_path=DEFAULT_DATA_PATH):
    return ThreadingHTTPServer((host, port), make_handler(data_path=data_path))


def main():
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    os.environ.setdefault("JOBFEED_VERBOSE", "1")
    server = create_server(host=host, port=port)
    print(f"Serving job feed API at http://{host}:{port}/jobs")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
