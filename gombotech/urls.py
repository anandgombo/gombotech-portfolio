from django.conf import settings
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.static import serve

from portfolio.sitemaps import PortfolioSitemap
from portfolio.views import robots_txt

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("portfolio.api_urls")),
    path("sitemap.xml", sitemap, {"sitemaps": {"pages": PortfolioSitemap}}, name="sitemap"),
    path("robots.txt", robots_txt, name="robots"),
    path("", include("portfolio.urls")),
]

if settings.SERVE_MEDIA:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
