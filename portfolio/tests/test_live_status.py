"""Tests for the live-demo readiness probe behind the project dialog's wake-up note."""

from unittest import mock
from urllib.error import HTTPError, URLError

from django.core.cache import cache
from django.test import TestCase, override_settings

from portfolio.models import Project
from portfolio.services import is_probeable_url, live_status, probe_live_url

LIVE_URL = "https://chatbot-z3rd.onrender.com"


class FakeResponse:
    def __init__(self, status=200):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def make_project(**overrides):
    defaults = dict(
        title="AI Customer Support Chatbot",
        slug="chatbot",
        tagline="Support bot",
        description="Answers support questions.",
        technologies="Python, Django",
        highlights="FAQ matching",
        status=Project.Status.LIVE,
        live_url=LIVE_URL,
        is_published=True,
    )
    defaults.update(overrides)
    return Project.objects.create(**defaults)


class ProbeUrlTests(TestCase):
    def test_probeable_urls_are_https_on_render(self):
        self.assertTrue(is_probeable_url(LIVE_URL))
        self.assertTrue(is_probeable_url("https://gombotech-portfolio.onrender.com"))
        self.assertFalse(is_probeable_url("http://chatbot-z3rd.onrender.com"))
        self.assertFalse(is_probeable_url("https://onrender.com.example.net"))
        self.assertFalse(is_probeable_url("https://example.com"))
        self.assertFalse(is_probeable_url(""))
        self.assertFalse(is_probeable_url(None))

    def test_any_non_gateway_answer_means_awake(self):
        for status in (200, 301, 302, 403, 404):
            with mock.patch("portfolio.services.urllib.request.urlopen", return_value=FakeResponse(status)):
                self.assertEqual(probe_live_url(LIVE_URL), {"state": "ready", "status_code": status})

    def test_gateway_errors_mean_waking(self):
        for status in (502, 503, 504):
            with mock.patch(
                "portfolio.services.urllib.request.urlopen",
                side_effect=HTTPError(LIVE_URL, status, "gateway", None, None),
            ):
                self.assertEqual(probe_live_url(LIVE_URL), {"state": "waking", "status_code": status})

    def test_other_server_errors_mean_down(self):
        with mock.patch(
            "portfolio.services.urllib.request.urlopen",
            side_effect=HTTPError(LIVE_URL, 500, "boom", None, None),
        ):
            self.assertEqual(probe_live_url(LIVE_URL), {"state": "down", "status_code": 500})

    def test_network_failure_means_down(self):
        with mock.patch("portfolio.services.urllib.request.urlopen", side_effect=URLError("dns")):
            self.assertEqual(probe_live_url(LIVE_URL), {"state": "down", "status_code": 0})
        with mock.patch("portfolio.services.urllib.request.urlopen", side_effect=TimeoutError("slow")):
            self.assertEqual(probe_live_url(LIVE_URL), {"state": "down", "status_code": 0})

    def test_live_status_caches_the_probe_result(self):
        cache.clear()
        result = {"state": "waking", "status_code": 502}
        with mock.patch("portfolio.services.probe_live_url", return_value=result) as probe:
            self.assertEqual(live_status("chatbot", LIVE_URL), result)
            self.assertEqual(live_status("chatbot", LIVE_URL), result)
        probe.assert_called_once_with(LIVE_URL)


class ProjectStatusEndpointTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_reports_the_probe_state(self):
        make_project()
        with mock.patch("portfolio.api.live_status", return_value={"state": "waking", "status_code": 502}) as probe:
            response = self.client.get("/api/v1/projects/chatbot/status/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"slug": "chatbot", "state": "waking", "status_code": 502})
        probe.assert_called_once_with("chatbot", LIVE_URL)

    def test_non_render_url_is_not_probed(self):
        make_project(live_url="https://example.com")
        with mock.patch("portfolio.api.live_status") as probe:
            response = self.client.get("/api/v1/projects/chatbot/status/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"slug": "chatbot", "state": "unknown"})
        probe.assert_not_called()

    @override_settings(ALLOWED_HOSTS=["testserver", "gombotech-portfolio.onrender.com"])
    def test_service_does_not_probe_itself(self):
        make_project(slug="gombotech-portfolio", live_url="https://gombotech-portfolio.onrender.com")
        with mock.patch("portfolio.api.live_status") as probe:
            response = self.client.get(
                "/api/v1/projects/gombotech-portfolio/status/",
                HTTP_HOST="gombotech-portfolio.onrender.com",
            )
        self.assertEqual(response.json(), {"slug": "gombotech-portfolio", "state": "unknown"})
        probe.assert_not_called()

    def test_project_without_live_url_is_unknown(self):
        make_project(live_url="")
        with mock.patch("portfolio.api.live_status") as probe:
            response = self.client.get("/api/v1/projects/chatbot/status/")
        self.assertEqual(response.json(), {"slug": "chatbot", "state": "unknown"})
        probe.assert_not_called()

    def test_unpublished_or_missing_project_is_404(self):
        make_project(is_published=False)
        self.assertEqual(self.client.get("/api/v1/projects/chatbot/status/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/projects/unknown/status/").status_code, 404)

    def test_endpoint_is_read_only(self):
        make_project()
        self.assertEqual(self.client.post("/api/v1/projects/chatbot/status/", {}).status_code, 405)


class WakeNoteDisplayTests(TestCase):
    def test_dialog_has_wake_note_for_projects_with_a_live_url(self):
        make_project()
        html = self.client.get("/").content.decode()
        self.assertIn('data-live-wake="chatbot"', html)

    def test_dialog_has_no_wake_note_without_a_live_url(self):
        make_project(live_url="")
        html = self.client.get("/").content.decode()
        self.assertNotIn("data-live-wake", html)


class WakeRedirectPageTests(TestCase):
    """Clicking "Live" goes through a waiting page that opens the demo once its server answers."""

    def test_wake_page_waits_then_opens_the_live_site(self):
        make_project()
        response = self.client.get("/wake/chatbot/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('data-live-url="https://chatbot-z3rd.onrender.com"', html)
        self.assertIn('data-slug="chatbot"', html)
        self.assertIn("/api/v1/projects/", html)
        self.assertIn('content="noindex, nofollow"', html)
        self.assertIn("no-store", response["Cache-Control"])

    def test_wake_page_needs_a_live_url(self):
        make_project(live_url="")
        self.assertEqual(self.client.get("/wake/chatbot/").status_code, 404)

    def test_wake_page_is_404_for_unpublished_or_unknown_projects(self):
        make_project(is_published=False)
        self.assertEqual(self.client.get("/wake/chatbot/").status_code, 404)
        self.assertEqual(self.client.get("/wake/unknown/").status_code, 404)

    def test_both_live_links_route_through_the_wake_page(self):
        make_project()
        html = self.client.get("/").content.decode()
        self.assertEqual(html.count('data-live-go="/wake/chatbot/"'), 2)
        # The plain link is still there for visitors without JavaScript.
        self.assertIn('href="https://chatbot-z3rd.onrender.com"', html)

    def test_no_wake_links_without_a_live_url(self):
        make_project(live_url="")
        html = self.client.get("/").content.decode()
        self.assertNotIn("data-live-go", html)
