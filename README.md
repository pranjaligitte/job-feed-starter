# job-feed-starter

A lightweight Python backend service that cleans, deduplicates, and filters `data/jobs.json` (325 fictional job posts) for fresher-friendly roles, and exposes a JSON HTTP API (`GET /jobs`).

## Technologies Used

- **Python 3** (standard library: `json`, `re`, `urllib.parse`, `http.server`)
- **pytest** (test runner for unit and API tests)

## Prerequisites

- Python 3.10 or newer
- `pip` and `venv` (included with standard Python installations)

## Setup & Installation

1. Clone or open the project directory:
   ```bash
   cd job-feed-starter
   ```
2. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Install development dependencies (`pytest`; the application itself uses only the Python standard library):
   ```bash
   pip install pytest
   ```

## Run Tests

Run the entire test suite (both the original tests in `tests/test_feed.py` and the search/API tests in `tests/test_search_and_api.py`):

```bash
pytest -q
```

## Run the Backend API

Start the HTTP server (defaults to `127.0.0.1:8000`, configurable via `HOST` and `PORT` environment variables):

```bash
python3 -m jobfeed.api
```

### API Endpoint Examples

```bash
curl "http://127.0.0.1:8000/jobs"
curl "http://127.0.0.1:8000/jobs?city=Pune"
curl "http://127.0.0.1:8000/jobs?q=analyst"
curl "http://127.0.0.1:8000/jobs?city=Pune&q=analyst"
```

Query parameters:
- `city`: optional city filter (case-insensitive, supports aliases like `bangalore` -> `Bengaluru`, `gurgaon` -> `Gurugram`, `delhi` -> `New Delhi`, `navi mumbai` -> `Mumbai`)
- `q`: optional case-insensitive substring filter on job `title`
- `fresher_only`: optional boolean (`true`/`false`, defaults to `true`)

### Example JSON Response

Response for `GET /jobs?city=Pune&q=analyst` (`200 OK`, sorted newest first by `posted_on`):

```json
[
  {
    "id": "J156",
    "title": "Data Analyst",
    "company": "Acme Labs",
    "city": "Pune",
    "experience": "0-2 yrs",
    "posted_on": "2026-11-13",
    "url": "https://jobs.example.com/156"
  }
]
```
