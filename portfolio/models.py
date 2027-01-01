from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone

MAX_PDF_BYTES = 5 * 1024 * 1024


def validate_pdf_size(value):
    if value.size > MAX_PDF_BYTES:
        raise ValidationError("PDF files must be 5 MB or smaller.")


class SiteProfile(models.Model):
    full_name = models.CharField(max_length=120, default="Anand Jaiswal")
    brand_name = models.CharField(max_length=80, default="GomboTech")
    hero_kicker = models.CharField(max_length=80, default="Hello, I'm")
    headline = models.CharField(
        max_length=220,
        default="Full-Stack Developer | AI Engineer | Microsoft Dynamics 365 Developer",
    )
    hero_description = models.TextField(
        default=(
            "I build full-stack web applications, AI-powered tools and ERP systems with "
            "Python, Django and Microsoft technologies — from Bengaluru, India."
        )
    )
    about_text = models.TextField(
        default=(
            "I am Anand Jaiswal, a Full-Stack Developer and AI Engineer based in Bengaluru. "
            "I build with Python and Django, work with applied AI, and study Microsoft "
            "Dynamics 365 Finance & Operations.\n\n"
            "I am a BCA graduate and an MCA student (2025–2027). I have built and deployed "
            "real products — an ERP system, a developer collaboration platform, an AI resume "
            "analyzer and an AI support chatbot — and studied ERP business processes including "
            "Finance, Supply Chain, Procurement, Inventory and Manufacturing.\n\n"
            "My goal is to build scalable business applications and contribute to real-world "
            "enterprise technology projects."
        )
    )
    email = models.EmailField(default="anandjais7530@gmail.com")
    location = models.CharField(max_length=120, default="Bengaluru, Karnataka, India")
    github_url = models.URLField(default="https://github.com/anandgombo")
    linkedin_url = models.URLField(default="https://www.linkedin.com/in/anand-jaiswal-a79aa6338/")
    microsoft_learn_url = models.URLField(
        default="https://learn.microsoft.com/en-us/users/anandjaiswal-7283/"
    )
    badge_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Only displayed when 'Badge count verified' is checked.",
    )
    badge_count_verified = models.BooleanField(
        default=False,
        help_text="Check only after confirming the badge total on the Microsoft Learn profile.",
    )
    seo_title = models.CharField(
        max_length=70,
        default="Anand Jaiswal — Full-Stack Developer & AI Engineer | GomboTech",
    )
    seo_description = models.CharField(
        max_length=180,
        default=(
            "Portfolio of Anand Jaiswal — Full-Stack Developer, AI Engineer and Microsoft "
            "Dynamics 365 developer in Bengaluru. Python, Django, ERP and AI projects."
        ),
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "site profile"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def public_badge_count(self):
        if self.badge_count_verified and self.badge_count:
            return self.badge_count
        return None

    @property
    def first_name(self):
        return self.full_name.split()[0] if self.full_name.split() else ""

    @property
    def last_name(self):
        parts = self.full_name.split()
        return " ".join(parts[1:]) if len(parts) > 1 else ""

    def __str__(self):
        return f"{self.full_name} — {self.brand_name}"


class SkillCategory(models.Model):
    ICON_CHOICES = [
        ("code", "Code"),
        ("server", "Server"),
        ("layout", "Layout"),
        ("database", "Database"),
        ("cloud", "Cloud / ERP"),
        ("tools", "Tools"),
    ]
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=220)
    icon = models.CharField(max_length=20, choices=ICON_CHOICES, default="code")
    order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "skill categories"

    def __str__(self):
        return self.name


class Skill(models.Model):
    category = models.ForeignKey(SkillCategory, on_delete=models.CASCADE, related_name="skills")
    name = models.CharField(max_length=100)
    proficiency_note = models.CharField(
        max_length=180,
        help_text="Describe how the skill is used; avoid percentages or unverified levels.",
    )
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class Project(models.Model):
    class Status(models.TextChoices):
        IN_DEVELOPMENT = "in_development", "In Development"
        COMPLETED = "completed", "Completed"
        LIVE = "live", "Live"
        CONCEPT = "concept", "Concept"

    class Motif(models.TextChoices):
        ERP = "erp", "ERP flow"
        CODE = "code", "Code workspace"
        CART = "cart", "Commerce"
        BANK = "bank", "Banking"
        HOTEL = "hotel", "Hospitality"
        COLLEGE = "college", "Campus"
        TASKS = "tasks", "Task checklist"
        CHAT = "chat", "Chat assistant"
        SCAN = "scan", "Resume scan"
        SITE = "site", "Portfolio site"

    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    tagline = models.CharField(max_length=180)
    description = models.TextField()
    technologies = models.CharField(
        max_length=300,
        help_text="Comma-separated, for example: Python, Django, PostgreSQL.",
    )
    highlights = models.TextField(
        help_text="One module or feature per line. These appear on the card and in the detail view."
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_DEVELOPMENT)
    motif = models.CharField(max_length=20, choices=Motif.choices, default=Motif.CODE)
    year = models.CharField(max_length=20, blank=True, help_text="Optional, for example: 2026.")
    repo_url = models.URLField(blank=True, help_text="Leave blank if no public repository exists yet.")
    live_url = models.URLField(blank=True, help_text="Leave blank if the project is not deployed.")
    screenshot = models.ImageField(
        upload_to="projects/",
        blank=True,
        help_text="Optional real screenshot. A branded motif is shown when empty.",
    )
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)
    demo_username = models.CharField(
        max_length=60,
        blank=True,
        help_text="Public demo account username shown on the card. Leave blank when the demo needs no login.",
    )
    demo_password = models.CharField(
        max_length=60,
        blank=True,
        help_text="Password for the public demo account. It is shown on the site, so never use a real personal password here.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return self.title

    @property
    def technology_list(self):
        return [item.strip() for item in self.technologies.split(",") if item.strip()]

    @property
    def highlight_list(self):
        return [line.strip() for line in self.highlights.splitlines() if line.strip()]

    @property
    def has_links(self):
        return bool(self.repo_url or self.live_url)

    @property
    def screenshot_src(self):
        """Uploaded screenshot first, else a bundled static screenshot, else empty (motif is drawn)."""
        if self.screenshot:
            return self.screenshot.url
        path = f"img/projects/{self.slug}.jpg"
        if finders.find(path):
            return static(path)
        return ""

    @property
    def has_demo_login(self):
        return bool(self.demo_username and self.demo_password)


class LearningItem(models.Model):
    class Status(models.TextChoices):
        LEARNING = "learning", "Learning focus"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        VERIFIED = "verified", "Verified credential"

    title = models.CharField(max_length=120)
    description = models.CharField(max_length=260)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.LEARNING)
    credential_url = models.URLField(
        blank=True,
        help_text="Link to a genuine credential only. Leave blank for learning-focus cards.",
    )
    badge_image = models.ImageField(
        upload_to="learning/",
        blank=True,
        help_text="Upload only a badge or certificate you have genuinely earned.",
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return self.title


class Education(models.Model):
    degree = models.CharField(max_length=160)
    institution = models.CharField(max_length=200, blank=True)
    period_label = models.CharField(
        max_length=60,
        blank=True,
        help_text="For example: 2025 – 2027. Leave blank to use the status label.",
    )
    status_label = models.CharField(max_length=60, default="Completed")
    description = models.CharField(max_length=260, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "-pk"]
        verbose_name_plural = "education"

    def __str__(self):
        return self.degree

    @property
    def display_period(self):
        return self.period_label or self.status_label


class ResumeDocument(models.Model):
    title = models.CharField(max_length=120, default="Anand Jaiswal — Resume")
    file = models.FileField(
        upload_to="resumes/",
        validators=[FileExtensionValidator(["pdf"]), validate_pdf_size],
    )
    version_label = models.CharField(max_length=40, blank=True, help_text="Optional, for example: v1.0.")
    updated_on = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_active", "-updated_on", "-pk"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.is_active:
            ResumeDocument.objects.exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    @property
    def preview_url(self):
        return reverse("portfolio:resume_preview")

    @property
    def download_url(self):
        return reverse("portfolio:resume_download")


class ContactMessage(models.Model):
    class EmailStatus(models.TextChoices):
        SENT = "sent", "Sent"
        NOT_CONFIGURED = "not_configured", "Saved — email delivery not configured"
        FAILED = "failed", "Saved — email delivery failed"

    name = models.CharField(max_length=80)
    email = models.EmailField()
    subject = models.CharField(max_length=120)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    email_status = models.CharField(
        max_length=20, choices=EmailStatus.choices, default=EmailStatus.NOT_CONFIGURED
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name}: {self.subject}"
