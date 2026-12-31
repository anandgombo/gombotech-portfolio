from django.conf import settings
from django.utils import timezone

from .models import SiteProfile


def portfolio_context(request):
    return {
        "site_profile": SiteProfile.load(),
        "site_url": settings.SITE_URL,
        "current_year": timezone.now().year,
    }
