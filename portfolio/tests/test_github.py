from unittest import mock

from django.core.cache import cache
from django.test import TestCase

from portfolio import github

SAMPLE_REPOS = [
    {
        "name": "old-repo",
        "description": "No homepage",
        "html_url": "https://github.com/anandgombo/old-repo",
        "homepage": "",
        "language": "Python",
        "stargazers_count": 2,
        "forks_count": 1,
        "topics": ["django"],
        "pushed_at": "2026-11-01T10:00:00Z",
    },
    {
        "name": "live-demo",
        "description": "Has a homepage",
        "html_url": "https://github.com/anandgombo/live-demo",
        "homepage": "https://example.onrender.com",
        "language": "JavaScript",
        "stargazers_count": 1,
        "forks_count": 0,
        "topics": [],
        "pushed_at": "2026-10-01T10:00:00Z",
    },
    {
        "name": "forked",
        "description": "A fork, should be hidden",
        "html_url": "https://github.com/someone/forked",
        "homepage": "",
        "language": "Python",
        "stargazers_count": 50,
        "forks_count": 5,
        "fork": True,
        "pushed_at": "2026-12-01T10:00:00Z",
    },
    {
        "name": "unsafe-homepage",
        "description": "Homepage with a script URL",
        "html_url": "https://github.com/anandgombo/unsafe-homepage",
        "homepage": "javascript:alert(1)",
        "language": None,
        "stargazers_count": 0,
        "forks_count": 0,
        "topics": [],
        "pushed_at": "2026-09-01T10:00:00Z",
    },
]

SAMPLE_DAYS = [
    {"date": "2026-01-04", "count": 1, "level": 1},  # Sunday
    {"date": "2026-01-05", "count": "3", "level": "2"},  # Monday, strings are coerced
    {"date": "not-a-date", "count": 1, "level": 1},  # skipped
]


def fake_get_json(url, headers=None):
    if url == github.REPOS_URL:
        return SAMPLE_REPOS
    if url == github.CONTRIBUTIONS_URL:
        return {"total": {"lastYear": 42}, "contributions": SAMPLE_DAYS}
    raise AssertionError(f"unexpected URL {url}")


class ContributionWeekTests(TestCase):
    def test_weeks_are_sunday_first_and_malformed_days_are_skipped(self):
        weeks = github._contribution_weeks(SAMPLE_DAYS)
        self.assertEqual(len(weeks), 1)
        week = weeks[0]
        self.assertEqual(len(week), 7)
        self.assertEqual(week[0]["count"], 1)
        self.assertEqual(week[1]["count"], 3)
        self.assertEqual(week[1]["level"], 2)
        self.assertEqual(week[2], None)

    def test_no_valid_days_returns_no_weeks(self):
        self.assertEqual(github._contribution_weeks([{"date": None}]), [])


class DashboardFetchTests(TestCase):
    def test_dashboard_uses_real_payload_shape(self):
        with mock.patch.object(github, "_get_json", side_effect=fake_get_json):
            data = github._fetch_dashboard()

        self.assertEqual(data["username"], "anandgombo")
        self.assertEqual(data["profile_url"], "https://github.com/anandgombo")
        # Forks are hidden.
        self.assertEqual(data["repo_count"], 3)
        self.assertEqual([repo["name"] for repo in data["repos"]], ["live-demo", "old-repo", "unsafe-homepage"])
        self.assertEqual(data["total_stars"], 3)
        self.assertEqual(data["total_forks"], 1)
        self.assertEqual(data["languages"], ["Python", "JavaScript"])
        self.assertEqual(
            data["language_counts"],
            [
                {"name": "Python", "count": 1, "percent": 50},
                {"name": "JavaScript", "count": 1, "percent": 50},
            ],
        )
        self.assertEqual(data["contributions"]["total"], 42)
        # Non-http homepages are never rendered as links.
        unsafe = [repo for repo in data["repos"] if repo["name"] == "unsafe-homepage"][0]
        self.assertEqual(unsafe["homepage"], "")

    def test_non_list_repository_payload_gives_no_data(self):
        with mock.patch.object(github, "_get_json", return_value={"message": "rate limited"}):
            self.assertIsNone(github._fetch_dashboard())

    def test_network_error_gives_no_data(self):
        with mock.patch.object(github, "_get_json", side_effect=OSError("down")):
            self.assertIsNone(github._fetch_dashboard())


class DashboardCacheTests(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_fresh_payload_is_cached(self):
        payload = {"repo_count": 1}
        with mock.patch.object(github, "_fetch_dashboard", return_value=payload) as fetch:
            self.assertEqual(github.get_github_dashboard(), payload)
            self.assertEqual(github.get_github_dashboard(), payload)
        self.assertEqual(fetch.call_count, 1)

    def test_stale_copy_is_served_when_refresh_fails(self):
        stale = {"repo_count": 7}
        cache.set(github.STALE_KEY, stale, github.STALE_SECONDS)
        with mock.patch.object(github, "_fetch_dashboard", return_value=None):
            self.assertEqual(github.get_github_dashboard(), stale)
        self.assertEqual(cache.get(github.FRESH_KEY), stale)

    def test_unreachable_github_returns_none_and_backs_off(self):
        with mock.patch.object(github, "_fetch_dashboard", return_value=None) as fetch:
            self.assertIsNone(github.get_github_dashboard())
            self.assertIsNone(github.get_github_dashboard())
        self.assertEqual(fetch.call_count, 1)


class GithubSectionTests(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_home_renders_live_dashboard(self):
        data = {
            "username": "anandgombo",
            "profile_url": "https://github.com/anandgombo",
            "repos": [
                {
                    "name": "live-demo",
                    "description": "Has a homepage",
                    "html_url": "https://github.com/anandgombo/live-demo",
                    "homepage": "https://example.onrender.com",
                    "language": "JavaScript",
                    "stars": 1,
                    "forks": 0,
                    "topics": [],
                    "pushed_at": "2026-10-01",
                }
            ],
            "repo_count": 1,
            "total_stars": 1,
            "total_forks": 0,
            "languages": ["JavaScript"],
            "language_counts": [{"name": "JavaScript", "count": 1, "percent": 100}],
            "contributions": {
                "total": 42,
                "weeks": github._contribution_weeks(SAMPLE_DAYS),
            },
        }
        with mock.patch("portfolio.views.get_github_dashboard", return_value=data):
            html = self.client.get("/").content.decode()
        self.assertIn('id="github"', html)
        self.assertIn("live-demo", html)
        self.assertIn("Contributions, last year", html)
        self.assertIn('data-gh-filter="JavaScript"', html)

    def test_home_shows_fallback_without_github_data(self):
        with mock.patch("portfolio.views.get_github_dashboard", return_value=None):
            html = self.client.get("/").content.decode()
        self.assertIn("Live GitHub data is unavailable right now.", html)
        self.assertIn('href="https://github.com/anandgombo"', html)

    def test_home_renders_dynamics_section(self):
        with mock.patch("portfolio.views.get_github_dashboard", return_value=None):
            html = self.client.get("/").content.decode()
        self.assertIn('id="dynamics"', html)
        self.assertIn("Dynamics 365 F&amp;O", html)
        self.assertIn("multi-site manufacturing case study", html)
