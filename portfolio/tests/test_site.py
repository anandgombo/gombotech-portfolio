"""Tests for the public site: rendering, SEO, resume delivery, security headers and admin."""

import shutil
import tempfile

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from portfolio.models import (
    Education,
    LearningItem,
    Project,
    ResumeDocument,
    SiteProfile,
    Skill,
    SkillCategory,
)

PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


def make_resume(is_active=True):
    resume = ResumeDocument(title="Test resume", is_active=is_active)
    resume.file.save(
        "Anand_Jaiswal_Resume.pdf", SimpleUploadedFile("Anand_Jaiswal_Resume.pdf", PDF_BYTES)
    )
    resume.save()
    return resume


class TempMediaMixin:
    @classmethod
    def setUpClass(cls):
        cls._media_dir = tempfile.mkdtemp(prefix="gombotech-test-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_dir)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media_dir, ignore_errors=True)


class HomePageTests(TestCase):
    def test_home_renders_all_sections_and_identity(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        for text in (
            "Anand Jaiswal",
            "GomboTech",
            "Hello, I&#x27;m",
            "View My Projects",
            "Contact Me",
            "Python Django Developer",
            "Microsoft Dynamics 365",
        ):
            self.assertIn(text, html)

    def test_home_has_structured_data_and_social_links(self):
        html = self.client.get("/").content.decode()
        self.assertIn('application/ld+json', html)
        self.assertIn('"@type": "Person"', html)
        self.assertIn("https://github.com/anandgombo", html)
        self.assertIn("https://www.linkedin.com/in/anand-jaiswal-a79aa6338/", html)
        self.assertIn("https://learn.microsoft.com/en-us/users/anandjaiswal-7283/", html)

    def test_published_content_appears_and_drafts_do_not(self):
        Project.objects.create(
            title="Visible Project",
            slug="visible-project",
            tagline="A published tagline",
            description="Visible description",
            technologies="Python, Django",
            highlights="Feature one",
            is_published=True,
        )
        Project.objects.create(
            title="Hidden Project",
            slug="hidden-project",
            tagline="Unpublished tagline XYZ",
            description="Hidden description",
            technologies="Python",
            highlights="Feature",
            is_published=False,
        )
        category = SkillCategory.objects.create(name="Backend", description="Server side", order=1)
        Skill.objects.create(category=category, name="Django", proficiency_note="Building apps")
        LearningItem.objects.create(title="Azure & AI", description="Learning cloud basics")
        Education.objects.create(degree="MCA", period_label="2025 – 2027")

        html = self.client.get("/").content.decode()
        self.assertIn("Visible Project", html)
        self.assertIn("A published tagline", html)
        self.assertNotIn("Unpublished tagline XYZ", html)
        self.assertIn("Building apps", html)
        self.assertIn("Learning cloud basics", html)
        self.assertIn("2025 – 2027", html)

    def test_badge_count_only_shown_when_verified(self):
        profile = SiteProfile.load()
        profile.badge_count = 170
        profile.badge_count_verified = False
        profile.save()
        html = self.client.get("/").content.decode()
        self.assertNotIn("170+", html)

        profile.badge_count_verified = True
        profile.save()
        html = self.client.get("/").content.decode()
        self.assertIn("170", html)

    def test_security_headers_present(self):
        response = self.client.get("/")
        self.assertIn("default-src 'self'", response["Content-Security-Policy"])
        self.assertIn("frame-ancestors 'none'", response["Content-Security-Policy"])
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Referrer-Policy"], "strict-origin-when-cross-origin")
        self.assertIn("camera=()", response["Permissions-Policy"])

    def test_json_ld_escapes_script_breakout(self):
        profile = SiteProfile.load()
        profile.headline = "Developer</script><script>alert(1)</script>"
        profile.save()
        html = self.client.get("/").content.decode()
        self.assertNotIn("</script><script>alert(1)", html)
        self.assertIn("\\u003c/script>", html)

    @override_settings(DEBUG=False, SECURE_SSL_REDIRECT=False)
    def test_custom_404_page_is_served(self):
        response = self.client.get("/definitely-not-a-page/")
        self.assertEqual(response.status_code, 404)
        html = response.content.decode()
        self.assertIn("GomboTech", html)
        self.assertIn("404", html)


class ResumeTests(TempMediaMixin, TestCase):
    def test_resume_missing_returns_404(self):
        self.assertEqual(self.client.get(reverse("portfolio:resume_preview")).status_code, 404)
        self.assertEqual(self.client.get(reverse("portfolio:resume_download")).status_code, 404)

    def test_preview_is_inline_pdf_framed_only_by_same_origin(self):
        make_resume()
        response = self.client.get(reverse("portfolio:resume_preview"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(response["X-Frame-Options"], "SAMEORIGIN")
        self.assertEqual(response["Content-Security-Policy"], "frame-ancestors 'self'")
        self.assertIn("public", response["Cache-Control"])
        self.assertEqual(b"".join(response.streaming_content), PDF_BYTES)

    def test_download_is_attachment_with_stable_filename(self):
        make_resume()
        response = self.client.get(reverse("portfolio:resume_download"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn("Anand_Jaiswal_Resume.pdf", response["Content-Disposition"])
        self.assertEqual(b"".join(response.streaming_content), PDF_BYTES)

    def test_resume_file_is_restored_when_missing_from_disk(self):
        resume = make_resume()
        resume.file.storage.delete(resume.file.name)
        response = self.client.get(reverse("portfolio:resume_download"))
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content)
        self.assertTrue(body.startswith(b"%PDF"))
        resume.refresh_from_db()
        self.assertTrue(resume.file.storage.exists(resume.file.name))

    def test_only_one_resume_is_active(self):
        first = make_resume()
        second = make_resume()
        self.assertEqual(
            list(ResumeDocument.objects.filter(is_active=True).values_list("pk", flat=True)),
            [second.pk],
        )
        first.refresh_from_db()
        self.assertFalse(first.is_active)

    def test_inactive_resume_is_not_served(self):
        make_resume(is_active=False)
        self.assertEqual(self.client.get(reverse("portfolio:resume_download")).status_code, 404)


class SeoAndInfraTests(TestCase):
    def test_robots_txt_points_to_sitemap(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain; charset=utf-8")
        body = response.content.decode()
        self.assertIn("User-agent: *", body)
        self.assertIn("Disallow: /admin/", body)
        self.assertIn(f"Sitemap: {settings.SITE_URL}/sitemap.xml", body)

    def test_sitemap_lists_home_and_resume(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        # The sitemap framework builds absolute URLs from the request host.
        self.assertIn("<loc>http://testserver/</loc>", body)
        self.assertIn("<loc>http://testserver/resume/</loc>", body)

    def test_healthz(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_home_rejects_post(self):
        self.assertEqual(self.client.post("/").status_code, 405)


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.contrib.auth import get_user_model

        cls.admin_user = get_user_model().objects.create_superuser(
            username="testadmin", email="admin@example.com", password="test-only-password-123"
        )

    def test_admin_pages_load(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        for model in (
            "siteprofile", "skillcategory", "project",
            "learningitem", "education", "resumedocument", "contactmessage",
        ):
            with self.subTest(model=model):
                self.assertEqual(self.client.get(f"/admin/portfolio/{model}/").status_code, 200)
        # Skills are edited inline on the skill category page.
        for model in ("project", "skillcategory", "education", "resumedocument"):
            with self.subTest(model=f"{model}/add"):
                self.assertEqual(self.client.get(f"/admin/portfolio/{model}/add/").status_code, 200)
        self.assertEqual(self.client.get("/admin/portfolio/siteprofile/1/change/").status_code, 200)
