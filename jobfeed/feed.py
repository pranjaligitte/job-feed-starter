"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "fbclid", "gclid", "ref"}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    if not city:
        return ""
    c = " ".join(str(city).split())
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    if not experience:
        return None
    e = str(experience).lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1


def _canonical_url(url):
    if not url:
        return ""
    parts = urlsplit(str(url).strip())
    kept = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
    ]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, urlencode(kept), ""))


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city)."""
    seen_keys, seen_urls, out = set(), set(), []
    for j in jobs:
        k = (
            (j.get("company") or "").strip().lower(),
            (j.get("title") or "").strip().lower(),
            (j.get("city") or "").strip().lower(),
        )
        u = _canonical_url(j.get("url"))
        if k in seen_keys or (u and u in seen_urls):
            continue
        seen_keys.add(k)
        if u:
            seen_urls.add(u)
        out.append(j)
    return out


def fresher_feed(jobs):
    return search(jobs, fresher_only=True)


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Clean, deduplicate, and filter job posts."""
    target_city = normalize_city(city).lower() if city is not None and str(city).strip() else None
    keyword = str(role_contains).strip().lower() if role_contains is not None and str(role_contains).strip() else None

    results = []
    for job in dedupe(jobs):
        if fresher_only and not is_fresher(job):
            continue
        cleaned_city = normalize_city(job.get("city"))
        if target_city is not None and cleaned_city.lower() != target_city:
            continue
        if keyword is not None and keyword not in str(job.get("title") or "").lower():
            continue
        item = dict(job, city=cleaned_city) if "city" in job else dict(job)
        results.append(item)
    return results
