"""Tests for the project filter helper and the filter bar in the projects section."""

from django.test import TestCase

from portfolio.models import Project
from portfolio.views import build_project_filters


def make_project(slug, technologies="Python, Django", status=Project.Status.IN_DEVELOPMENT, **extra):
    return Project.objects.create(
        title=extra.pop("title", "Project " + slug),
        slug=slug,
        tagline="Tagline",
        description="Description",
        technologies=technologies,
        highlights="Module one\nModule two",
        status=status,
        **extra,
    )


class BuildProjectFiltersTests(TestCase):
    def test_lists_each_status_and_technology_once_in_project_order(self):
        make_project("alpha", technologies="Python, Django")
        make_project("beta", technologies="Django, PostgreSQL", status=Project.Status.LIVE)
        make_project("gamma", technologies="python, Django REST Framework")

        filters = build_project_filters(Project.objects.order_by("slug"))

        self.assertEqual(
            filters["statuses"],
            [
                {"value": "in_development", "label": "In Development"},
                {"value": "live", "label": "Live"},
            ],
        )
        self.assertEqual(
            [item["slug"] for item in filters["technologies"]],
            ["python", "django", "postgresql", "django-rest-framework"],
        )

    def test_empty_queryset_gives_no_filters(self):
        self.assertEqual(build_project_filters(Project.objects.none()), {"statuses": [], "technologies": []})


class ProjectFilterBarTests(TestCase):
    def setUp(self):
        make_project("erp", title="ERP Suite", technologies="Python, Django")
        make_project(
            "shop", title="Shop Front", technologies="Python, Flask", status=Project.Status.LIVE
        )
        make_project(
            "secret", title="Hidden Draft", technologies="Cobol", status=Project.Status.CONCEPT, is_published=False
        )

    def get_home(self):
        return self.client.get("/").content.decode()

    def test_filter_bar_is_rendered_hidden_for_no_js_safety(self):
        html = self.get_home()
        self.assertIn('data-project-filters hidden>', html)
        self.assertIn("ERP Suite", html)
        self.assertIn("Shop Front", html)

    def test_chips_only_list_published_statuses_and_technologies(self):
        html = self.get_home()
        self.assertIn('data-filter-status="in_development"', html)
        self.assertIn('data-filter-status="live"', html)
        self.assertIn('data-filter-tech="django"', html)
        self.assertIn('data-filter-tech="flask"', html)
        self.assertIn('data-filter-tech="python"', html)
        self.assertNotIn('data-filter-status="concept"', html)
        self.assertNotIn("cobol", html.lower())
        self.assertNotIn("Hidden Draft", html)

    def test_cards_carry_status_and_technology_attributes(self):
        html = self.get_home()
        self.assertIn('data-project-status="in_development" data-project-tech="python|django"', html)
        self.assertIn('data-project-status="live" data-project-tech="python|flask"', html)

    def test_all_chip_is_pressed_by_default(self):
        html = self.get_home()
        self.assertIn('class="filter-chip is-active" data-filter-status="all" aria-pressed="true"', html)
        self.assertIn('class="filter-chip" data-filter-tech="all" aria-pressed="true"', html)

    def test_status_group_hidden_when_every_project_shares_one_status(self):
        Project.objects.filter(slug="shop").update(status=Project.Status.IN_DEVELOPMENT)
        html = self.get_home()
        self.assertNotIn('aria-label="Filter projects by status"', html)
        self.assertIn('aria-label="Filter projects by technology"', html)
        self.assertNotIn("data-filter-status=", html)

    def test_filter_bar_absent_without_projects(self):
        Project.objects.all().delete()
        html = self.get_home()
        self.assertNotIn("data-project-filters", html)
        self.assertIn("Projects are on their way.", html)
