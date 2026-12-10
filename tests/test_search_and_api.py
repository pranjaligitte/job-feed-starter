import json
from pathlib import Path
from jobfeed.api import handle_request
from jobfeed.feed import is_fresher, load, search


def test_search_no_filters_fresher_enabled_and_disabled():
    jobs = load()
    fresher_results = search(jobs)
    all_results = search(jobs, fresher_only=False)
    assert len(fresher_results) > 0
    assert len(all_results) > len(fresher_results)
    assert all(is_fresher(j) for j in fresher_results)


def test_search_preserves_original_data_and_order():
    jobs = [
        {"company": "Acme", "title": "Data Analyst", "city": "bangalore", "experience": "0-2 yrs"},
        {"company": "Beta", "title": "Senior Analyst", "city": "Bangalore", "experience": "5+ years"},
        {"company": "Gamma", "title": "Backend Intern", "city": "pune", "experience": "Internship"},
    ]
    original = [dict(j) for j in jobs]
    result = search(jobs)
    assert [j["company"] for j in result] == ["Acme", "Gamma"]
    assert result[0]["city"] == "Bengaluru"
    assert result[1]["city"] == "Pune"
    assert jobs == original


def test_search_city_only_and_role_only_filters():
    jobs = load()
    pune_jobs = search(jobs, city="pune")
    assert len(pune_jobs) > 0
    assert all(j["city"] == "Pune" and is_fresher(j) for j in pune_jobs)

    analyst_jobs = search(jobs, role_contains="ANALYST")
    assert len(analyst_jobs) > 0
    assert all("analyst" in j["title"].lower() and is_fresher(j) for j in analyst_jobs)


def test_search_combined_filters_and_city_aliases():
    jobs = load()
    pune_analysts = search(jobs, city="Pune", role_contains="analyst")
    assert len(pune_analysts) >= 1
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() and is_fresher(j) for j in pune_analysts)

    bengaluru_fresher = search(jobs, city="bangalore", fresher_only=True)
    bengaluru_all = search(jobs, city="Bengaluru", fresher_only=False)
    assert len(bengaluru_all) > len(bengaluru_fresher)
    assert all(j["city"] == "Bengaluru" for j in bengaluru_all)


def test_search_no_matching_results():
    jobs = load()
    assert search(jobs, city="Atlantis") == []
    assert search(jobs, role_contains="nonexistent-role-xyz") == []
    assert search([]) == []


def test_search_handles_missing_fields_and_blank_filters():
    jobs = [
        {"title": "Backend Intern", "experience": "Internship"},
        {"company": "Acme", "city": "Pune"},
    ]
    result = search(jobs, city="  ", role_contains="")
    assert len(result) == 1
    assert result[0]["title"] == "Backend Intern"


def test_api_jobs_endpoints_and_sorting():
    for target in ["/jobs", "/jobs?city=Pune", "/jobs?q=analyst", "/jobs?city=Pune&q=analyst"]:
        status, headers, body = handle_request("GET", target)
        assert status == 200
        assert "application/json" in headers["Content-Type"]
        data = json.loads(body.decode("utf-8"))
        dates = [item["posted_on"] for item in data]
        assert dates == sorted(dates, reverse=True)

    _, _, pune_body = handle_request("GET", "/jobs?city=Pune")
    pune_data = json.loads(pune_body.decode("utf-8"))
    assert len(pune_data) > 0
    assert all(j["city"] == "Pune" and is_fresher(j) for j in pune_data)

    _, _, analyst_body = handle_request("GET", "/jobs?q=analyst")
    analyst_data = json.loads(analyst_body.decode("utf-8"))
    assert len(analyst_data) > 0
    assert all("analyst" in j["title"].lower() and is_fresher(j) for j in analyst_data)

    _, _, pune_analyst_body = handle_request("GET", "/jobs?city=Pune&q=analyst")
    pune_analysts = json.loads(pune_analyst_body.decode("utf-8"))
    assert len(pune_analysts) >= 1
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() and is_fresher(j) for j in pune_analysts)

    status_empty, _, empty_body = handle_request("GET", "/jobs?city=Atlantis")
    assert status_empty == 200
    assert json.loads(empty_body.decode("utf-8")) == []


def test_api_error_responses():
    status_404, _, _ = handle_request("GET", "/unknown")
    assert status_404 == 404

    status_405, _, _ = handle_request("POST", "/jobs")
    assert status_405 == 405

    status_400, _, _ = handle_request("GET", "/jobs?fresher_only=maybe")
    assert status_400 == 400

    status_500, _, _ = handle_request("GET", "/jobs", data_path=Path("data/does_not_exist.json"))
    assert status_500 == 500
