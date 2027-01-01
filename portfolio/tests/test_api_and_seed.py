"""Tests for the REST API, models and the idempotent seed command."""

from django.core.management import call_command
from django.test import TestCase

from portfolio.models import (
    Education,
    LearningItem,
    Project,
    ResumeDocument,
    SiteProfile,
    Skill,
    SkillCategory,
)
from portfolio.tests.test_site import TempMediaMixin


class ModelTests(TestCase):
    def test_site_profile_is_a_singleton(self):
        first = SiteProfile.load()
        second = SiteProfile.load()
        self.assertEqual(first.pk, 1)
        self.assertEqual(second.pk, 1)
        other = SiteProfile(full_name="Someone Else")
        other.save()
        self.assertEqual(SiteProfile.objects.count(), 1)
        self.assertEqual(SiteProfile.load().full_name, "Someone Else")

    def test_badge_count_is_hidden_until_verified(self):
        profile = SiteProfile.load()
        profile.badge_count = 170
        self.assertIsNone(profile.public_badge_count)
        profile.badge_count_verified = True
        self.assertEqual(profile.public_badge_count, 170)
        profile.badge_count = None
        self.assertIsNone(profile.public_badge_count)

    def test_name_parts(self):
        profile = SiteProfile(full_name="Anand Jaiswal")
        self.assertEqual(profile.first_name, "Anand")
        self.assertEqual(profile.last_name, "Jaiswal")

    def test_project_helpers(self):
        project = Project(
            title="LEMON ERP",
            technologies="Python, Django, , PostgreSQL",
            highlights="Finance\n\nProcurement\nInventory",
        )
        self.assertEqual(project.technology_list, ["Python", "Django", "PostgreSQL"])
        self.assertEqual(project.highlight_list, ["Finance", "Procurement", "Inventory"])
        self.assertFalse(project.has_links)
        project.repo_url = "https://github.com/anandgombo/lemon-erp"
        self.assertTrue(project.has_links)

    def test_education_display_period(self):
        self.assertEqual(Education(period_label="2025 – 2027", status_label="In progress").display_period, "2025 – 2027")
        self.assertEqual(Education(period_label="", status_label="Completed").display_period, "Completed")


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.profile = SiteProfile.load()
        cls.profile.badge_count = 170
        cls.profile.save()
        cls.project = Project.objects.create(
            title="LEMON ERP",
            slug="lemon-erp",
            tagline="ERP system",
            description="Enterprise resource planning.",
            technologies="Python, Django, PostgreSQL",
            highlights="Finance\nInventory",
            status=Project.Status.IN_DEVELOPMENT,
            is_featured=True,
            is_published=True,
        )
        Project.objects.create(
            title="Draft Project",
            slug="draft-project",
            tagline="Hidden",
            description="Should not be listed.",
            technologies="Python",
            highlights="x",
            is_published=False,
        )
        category = SkillCategory.objects.create(name="Backend", description="Server side", order=1)
        Skill.objects.create(category=category, name="Django", proficiency_note="Apps")
        Skill.objects.create(category=category, name="DRF", proficiency_note="APIs")
        SkillCategory.objects.create(name="Hidden category", description="Draft", is_published=False)
        LearningItem.objects.create(title="D365 Finance", description="ERP basics", order=1)
        LearningItem.objects.create(title="Hidden item", description="Draft", is_published=False)
        Education.objects.create(degree="MCA", period_label="2025 – 2027", order=1)
        Education.objects.create(degree="Hidden degree", is_published=False)

    def results(self, response):
        data = response.json()
        return data.get("results", data) if isinstance(data, dict) else data

    def test_profile_endpoint_hides_unverified_badge_count(self):
        data = self.client.get("/api/v1/profile/").json()
        self.assertEqual(data["full_name"], "Anand Jaiswal")
        self.assertEqual(data["brand_name"], "GomboTech")
        self.assertIsNone(data["badge_count"])
        self.profile.badge_count_verified = True
        self.profile.save()
        data = self.client.get("/api/v1/profile/").json()
        self.assertEqual(data["badge_count"], 170)

    def test_projects_list_includes_only_published(self):
        response = self.client.get("/api/v1/projects/")
        self.assertEqual(response.status_code, 200)
        titles = [item["title"] for item in self.results(response)]
        self.assertEqual(titles, ["LEMON ERP"])

    def test_project_detail_and_helpers(self):
        response = self.client.get("/api/v1/projects/lemon-erp/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["technology_list"], ["Python", "Django", "PostgreSQL"])
        self.assertEqual(data["highlight_list"], ["Finance", "Inventory"])
        self.assertEqual(data["status"], "in_development")
        self.assertEqual(data["repo_url"], "")
        self.assertEqual(data["live_url"], "")
        self.assertFalse(data["has_links"])
        self.assertFalse(data["has_demo_login"])
        self.assertEqual(self.client.get("/api/v1/projects/draft-project/").status_code, 404)

    def test_project_detail_exposes_demo_login_when_set(self):
        self.project.demo_username = "admin"
        self.project.demo_password = "LemonERP@2026"
        self.project.save()
        data = self.client.get("/api/v1/projects/lemon-erp/").json()
        self.assertTrue(data["has_demo_login"])
        self.assertEqual(data["demo_username"], "admin")
        self.assertEqual(data["demo_password"], "LemonERP@2026")

    def test_skills_grouped_by_published_category(self):
        response = self.client.get("/api/v1/skills/")
        self.assertEqual(response.status_code, 200)
        data = self.results(response)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["name"], "Backend")
        self.assertEqual(data[0]["skills"], ["DRF", "Django"])

    def test_learning_and_education_lists(self):
        learning = self.results(self.client.get("/api/v1/learning/"))
        self.assertEqual([item["title"] for item in learning], ["D365 Finance"])
        education = self.results(self.client.get("/api/v1/education/"))
        self.assertEqual([item["degree"] for item in education], ["MCA"])
        self.assertEqual(education[0]["display_period"], "2025 – 2027")

    def test_api_is_read_only(self):
        self.assertEqual(self.client.post("/api/v1/projects/", {}).status_code, 405)
        self.assertEqual(self.client.delete("/api/v1/projects/lemon-erp/").status_code, 405)

    def test_numeric_lookup_is_not_exposed_for_slug_routes(self):
        self.assertEqual(self.client.get("/api/v1/projects/1/").status_code, 404)


class SeedCommandTests(TempMediaMixin, TestCase):
    def test_seed_creates_expected_content_and_is_idempotent(self):
        call_command("seed_portfolio", verbosity=0)
        counts = (
            SiteProfile.objects.count(),
            SkillCategory.objects.count(),
            Skill.objects.count(),
            Project.objects.count(),
            LearningItem.objects.count(),
            Education.objects.count(),
            ResumeDocument.objects.count(),
        )
        self.assertEqual(counts, (1, 6, 23, 15, 4, 2, 1))

        call_command("seed_portfolio", verbosity=0)
        self.assertEqual(
            counts,
            (
                SiteProfile.objects.count(),
                SkillCategory.objects.count(),
                Skill.objects.count(),
                Project.objects.count(),
                LearningItem.objects.count(),
                Education.objects.count(),
                ResumeDocument.objects.count(),
            ),
        )

    def test_seed_does_not_overwrite_admin_edits(self):
        call_command("seed_portfolio", verbosity=0)
        profile = SiteProfile.load()
        profile.headline = "Edited in admin"
        profile.save()
        call_command("seed_portfolio", verbosity=0)
        profile.refresh_from_db()
        self.assertEqual(profile.headline, "Edited in admin")

    def test_seed_syncs_projects_from_code(self):
        call_command("seed_portfolio", verbosity=0)
        project = Project.objects.get(slug="lemon-erp")
        project.tagline = "Stale copy"
        project.live_url = "https://old.example.com"
        project.save()
        call_command("seed_portfolio", verbosity=0)
        project.refresh_from_db()
        self.assertEqual(project.live_url, "https://lemon-erp-v2.onrender.com")
        self.assertNotEqual(project.tagline, "Stale copy")

    def test_seed_keeps_admin_projects_untouched(self):
        call_command("seed_portfolio", verbosity=0)
        Project.objects.create(
            title="Admin Project",
            slug="admin-only-project",
            tagline="Added in admin",
            description="Added in admin",
            technologies="Python",
            highlights="Cart",
        )
        call_command("seed_portfolio", verbosity=0)
        self.assertTrue(Project.objects.get(slug="admin-only-project").is_published)

    def test_seeded_projects_are_live_and_link_to_real_deployments(self):
        call_command("seed_portfolio", verbosity=0)
        live = Project.objects.filter(status=Project.Status.LIVE)
        self.assertEqual(live.count(), 15)
        self.assertFalse(Project.objects.filter(status=Project.Status.IN_DEVELOPMENT).exists())
        for project in live:
            self.assertTrue(project.is_published)
            self.assertTrue(project.repo_url.startswith("https://github.com/anandgombo/"))
            self.assertTrue(project.live_url.startswith("https://"))
            self.assertTrue(project.live_url.endswith(".onrender.com"))
            self.assertEqual(project.has_demo_login, bool(project.demo_username))
        # The nine deployed demo apps each ship a public demo login and their own repository.
        slugs = set(live.values_list("slug", flat=True))
        for slug in (
            "gombo-ai",
            "ai-job-search-automation",
            "e-commerce-platform",
            "erp-management-system",
            "supermarket-management-system",
            "bank-management-system",
            "hotel-management-system",
            "college-management-system",
            "exam-seating-management-system",
        ):
            self.assertIn(slug, slugs)
            project = live.get(slug=slug)
            self.assertEqual(project.repo_url, f"https://github.com/anandgombo/{slug}")
            self.assertEqual(project.demo_username, "demo")

    def test_seeded_badge_count_is_shown_as_verified(self):
        call_command("seed_portfolio", verbosity=0)
        profile = SiteProfile.load()
        self.assertTrue(profile.badge_count_verified)
        self.assertEqual(profile.public_badge_count, 170)
        self.assertEqual(profile.location, "Bengaluru, Karnataka, India")

    def test_seeded_resume_is_a_real_pdf(self):
        call_command("seed_portfolio", verbosity=0)
        resume = ResumeDocument.objects.get(is_active=True)
        with resume.file.open("rb") as handle:
            self.assertEqual(handle.read(5), b"%PDF-")


class ProjectDemoLoginDisplayTests(TestCase):
    def test_demo_credentials_are_shown_for_projects_with_a_demo_account(self):
        Project.objects.create(
            title="LEMON ERP",
            slug="lemon-erp",
            tagline="ERP",
            description="ERP",
            technologies="Python",
            highlights="Finance",
            status=Project.Status.LIVE,
            live_url="https://lemon-erp-v2.onrender.com",
            demo_username="admin",
            demo_password="LemonERP@2026",
        )
        html = self.client.get("/").content.decode()
        self.assertIn("Demo login", html)
        self.assertIn("LemonERP@2026", html)
        self.assertEqual(html.count("<code>admin</code>"), 2)

    def test_open_demo_says_no_sign_in_needed(self):
        Project.objects.create(
            title="AI Customer Support Chatbot",
            slug="ai-customer-support-chatbot",
            tagline="Chat",
            description="Chat",
            technologies="Python",
            highlights="FAQ",
            status=Project.Status.LIVE,
            live_url="https://chatbot-z3rd.onrender.com",
        )
        html = self.client.get("/").content.decode()
        self.assertIn("No sign-in needed", html)
        self.assertNotIn("Demo login", html)
