from datetime import datetime, time
from datetime import timezone as dt_timezone

from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import timezone

from .models import ResumeDocument, SiteProfile


class PortfolioSitemap(Sitemap):
    changefreq = "monthly"

    def items(self):
        return ["portfolio:home", "portfolio:resume_preview"]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return 1.0 if item == "portfolio:home" else 0.5

    def lastmod(self, item):
        if item == "portfolio:home":
            return SiteProfile.load().updated_at
        resume = ResumeDocument.objects.filter(is_active=True).first()
        if resume:
            return datetime.combine(resume.updated_on, time.min, tzinfo=dt_timezone.utc)
        return timezone.now()
