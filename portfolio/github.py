"""Live GitHub profile data (public repositories and contributions).

Everything shown comes from GitHub's public API at request time and is cached
in-process, so the page never invents numbers and never waits on GitHub for
long: a slow or rate-limited API falls back to the last good copy (kept for a
week) or hides the section.
"""

import json
import logging
import os
import urllib.request
from collections import Counter
from datetime import date

from django.core.cache import cache

logger = logging.getLogger(__name__)

GITHUB_USERNAME = "anandgombo"
REPOS_URL = f"https://api.github.com/users/{GITHUB_USERNAME}/repos?per_page=100&sort=pushed"
# Public mirror of GitHub's contribution calendar (GitHub's own endpoint needs a signed-in token).
CONTRIBUTIONS_URL = f"https://github-contributions-api.jogruber.de/v4/{GITHUB_USERNAME}?y=last"

REQUEST_TIMEOUT_SECONDS = 4
# Unauthenticated GitHub API allows 60 requests an hour per IP, so refresh hourly.
FRESH_SECONDS = 60 * 60
# Keep the last good payload this long so an outage or rate limit does not blank the page.
STALE_SECONDS = 60 * 60 * 24 * 7
RETRY_SECONDS = 5 * 60

FRESH_KEY = "github:dashboard"
STALE_KEY = "github:dashboard:last"


def _get_json(url, headers=None):
    request = urllib.request.Request(
        url, headers={"User-Agent": "gombotech-portfolio", "Accept": "application/json", **(headers or {})}
    )
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        return json.load(response)


def _repo_headers():
    # Optional: set GITHUB_TOKEN on the host for a 5000/hour limit instead of 60. Read-only public data.
    token = os.getenv("GITHUB_TOKEN", "").strip()
    return {"Authorization": f"Bearer {token}"} if token else {}


def _safe_homepage(value):
    # GitHub lets the repo owner type any string as the homepage; only link http(s).
    value = (value or "").strip()
    return value if value.startswith(("https://", "http://")) else ""


def _normalise_repo(raw):
    return {
        "name": raw.get("name", ""),
        "description": raw.get("description") or "",
        "html_url": raw.get("html_url", ""),
        "homepage": _safe_homepage(raw.get("homepage")),
        "language": raw.get("language") or "",
        "stars": raw.get("stargazers_count") or 0,
        "forks": raw.get("forks_count") or 0,
        "topics": list(raw.get("topics") or []),
        "pushed_at": (raw.get("pushed_at") or "")[:10],
    }


def _contribution_weeks(days):
    """Group daily contributions into Sunday-first weeks for a calendar heatmap."""
    parsed = []
    for day in days:
        try:
            parsed_day = date.fromisoformat(day["date"])
            parsed.append(
                {
                    "date": day["date"],
                    "count": int(day.get("count") or 0),
                    "level": min(max(int(day.get("level") or 0), 0), 4),
                    # Python counts Monday as 0; the calendar grid starts on Sunday.
                    "weekday": (parsed_day.weekday() + 1) % 7,
                    "month": parsed_day.month,
                }
            )
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
    if not parsed:
        return []
    weeks = []
    current = [None] * parsed[0]["weekday"]
    for item in parsed:
        if item["weekday"] == 0 and len(current) == 7:
            weeks.append(current)
            current = []
        current.append(item)
    current += [None] * (7 - len(current))
    weeks.append(current)
    return weeks


def _fetch_contributions():
    try:
        payload = _get_json(CONTRIBUTIONS_URL)
        days = payload.get("contributions") or []
        total = (payload.get("total") or {}).get("lastYear")
        if not days or total is None:
            return None
        return {"total": int(total), "weeks": _contribution_weeks(days)}
    except Exception as error:  # noqa: BLE001 - the graph is optional; the section still renders without it
        logger.warning("GitHub contributions unavailable: %s", error)
        return None


def _fetch_dashboard():
    try:
        payload = _get_json(REPOS_URL, _repo_headers())
        if not isinstance(payload, list):
            raise ValueError("unexpected GitHub repositories payload")
        repos = [
            _normalise_repo(raw) for raw in payload if isinstance(raw, dict) and not raw.get("fork")
        ]
    except Exception as error:  # noqa: BLE001 - any network/API failure means "no live data right now"
        logger.warning("GitHub repositories unavailable: %s", error)
        return None

    repos = [repo for repo in repos if repo["name"]]
    languages = Counter(repo["language"] for repo in repos if repo["language"])
    known = sum(languages.values()) or 1
    # Repos with a live demo first, then most recently pushed.
    repos.sort(key=lambda repo: repo["pushed_at"], reverse=True)
    repos.sort(key=lambda repo: bool(repo["homepage"]), reverse=True)
    return {
        "username": GITHUB_USERNAME,
        "profile_url": f"https://github.com/{GITHUB_USERNAME}",
        "repos": repos,
        "repo_count": len(repos),
        "total_stars": sum(repo["stars"] for repo in repos),
        "total_forks": sum(repo["forks"] for repo in repos),
        "languages": [name for name, _ in languages.most_common()],
        "language_counts": [
            {"name": name, "count": count, "percent": round(count * 100 / known)}
            for name, count in languages.most_common()
        ],
        "contributions": _fetch_contributions(),
    }


def get_github_dashboard():
    """Cached dashboard payload, or None when GitHub has never been reachable."""
    sentinel = cache.get(FRESH_KEY)
    if sentinel is not None:
        return sentinel or None

    fresh = _fetch_dashboard()
    if fresh:
        cache.set(FRESH_KEY, fresh, FRESH_SECONDS)
        cache.set(STALE_KEY, fresh, STALE_SECONDS)
        return fresh

    stale = cache.get(STALE_KEY)
    if stale:
        cache.set(FRESH_KEY, stale, RETRY_SECONDS)
        return stale

    cache.set(FRESH_KEY, "", RETRY_SECONDS)
    return None
