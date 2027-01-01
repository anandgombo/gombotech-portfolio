import json
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.contrib import messages
from django.db import connection
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.cache import patch_cache_control
from django.utils.safestring import mark_safe
from django.utils.text import slugify
from django.views.decorators.http import require_GET, require_POST

from .forms import ContactForm, make_contact_token
from .github import get_github_dashboard
from .models import (
    Education,
    LearningItem,
    Project,
    ResumeDocument,
    SkillCategory,
    SiteProfile,
)
from .services import (
    is_rate_limited,
    record_submission,
    submit_contact_message,
)

SUCCESS_MESSAGE = "Thanks — your message has been received."
RESUME_BASELINE = Path(__file__).resolve().parent / "documents" / "Anand_Jaiswal_Resume.pdf"


def build_person_schema(profile, site_url):
    data = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": profile.full_name,
        "alternateName": profile.brand_name,
        "url": f"{site_url}/",
        "email": f"mailto:{profile.email}",
        "jobTitle": profile.headline,
        "description": profile.hero_description,
        "sameAs": [
            url
            for url in (profile.github_url, profile.linkedin_url, profile.microsoft_learn_url)
            if url
        ],
        "knowsAbout": [
            "Python",
            "Django",
            "Django REST Framework",
            "PostgreSQL",
            "Microsoft Dynamics 365 Finance & Operations",
            "Enterprise Resource Planning",
        ],
        "alumniOf": [
            {"@type": "CollegeOrUniversity", "name": item.institution or item.degree}
            for item in Education.objects.filter(is_published=True)
        ],
    }
    # Escape "<" so admin-entered text can never close the JSON-LD script tag.
    return mark_safe(json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


def build_project_filters(projects):
    """Statuses and technologies that actually appear among published projects."""
    statuses = {}
    technologies = {}
    for project in projects:
        statuses.setdefault(project.status, project.get_status_display())
        for tech in project.technology_list:
            slug = slugify(tech)
            if slug:
                technologies.setdefault(slug, tech)
    return {
        "statuses": [{"value": value, "label": label} for value, label in statuses.items()],
        "technologies": [{"slug": slug, "label": label} for slug, label in technologies.items()],
    }


def home_context(form=None):
    profile = SiteProfile.load()
    projects = Project.objects.filter(is_published=True)
    return {
        "person_schema": build_person_schema(profile, settings.SITE_URL.rstrip("/")),
        "skill_categories": SkillCategory.objects.filter(is_published=True).prefetch_related(
            "skills"
        ),
        "projects": projects,
        "project_filters": build_project_filters(projects),
        "learning_items": LearningItem.objects.filter(is_published=True),
        "educations": Education.objects.filter(is_published=True),
        "resume": ResumeDocument.objects.filter(is_active=True).first(),
        "github": get_github_dashboard(),
        "contact_form": form or ContactForm(),
        "contact_form_token": make_contact_token(),
    }


@require_GET
def home(request):
    return render(request, "portfolio/home.html", home_context())


def _wants_json(request):
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


@require_POST
def contact_submit(request):
    wants_json = _wants_json(request)

    # Honeypot: accept silently so automated senders learn nothing.
    if request.POST.get("website"):
        if wants_json:
            return JsonResponse({"ok": True, "message": SUCCESS_MESSAGE, "form_token": make_contact_token()})
        return redirect(reverse("portfolio:home") + "#contact")

    if is_rate_limited(request):
        if wants_json:
            return JsonResponse(
                {"ok": False, "message": "Too many messages. Please try again in a few minutes."},
                status=429,
                headers={"Retry-After": str(settings.CONTACT_RATE_WINDOW)},
            )
        context = home_context(ContactForm(request.POST))
        context["rate_limited"] = True
        return render(request, "portfolio/home.html", context, status=429)

    form = ContactForm(request.POST)
    if form.is_valid():
        submit_contact_message(form)
        record_submission(request)
        if wants_json:
            return JsonResponse(
                {"ok": True, "message": SUCCESS_MESSAGE, "form_token": make_contact_token()}
            )
        messages.success(request, SUCCESS_MESSAGE)
        return redirect(reverse("portfolio:home") + "#contact")

    if wants_json:
        errors = {field: [error["message"] for error in items] for field, items in form.errors.get_json_data().items()}
        return JsonResponse({"ok": False, "errors": errors}, status=400)

    return render(request, "portfolio/home.html", home_context(form), status=400)


def _active_resume():
    resume = ResumeDocument.objects.filter(is_active=True).first()
    if not resume or not resume.file:
        raise Http404("Resume is not available yet.")
    if not resume.file.storage.exists(resume.file.name):
        # Free hosts wipe local media on redeploy/sleep; restore the committed baseline PDF.
        if not RESUME_BASELINE.exists():
            raise Http404("Resume is not available yet.")
        resume.file.save("Anand_Jaiswal_Resume.pdf", ContentFile(RESUME_BASELINE.read_bytes()), save=True)
    return resume


@require_GET
def resume_preview(request):
    resume = _active_resume()
    response = FileResponse(resume.file.open("rb"), content_type="application/pdf", as_attachment=False, filename="Anand_Jaiswal_Resume.pdf")
    # The PDF is framed only by this same-origin portfolio page.
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
    patch_cache_control(response, public=True, max_age=3600)
    return response


@require_GET
def resume_download(request):
    resume = _active_resume()
    response = FileResponse(resume.file.open("rb"), content_type="application/pdf", as_attachment=True, filename="Anand_Jaiswal_Resume.pdf")
    patch_cache_control(response, public=True, max_age=3600)
    return response


@require_GET
def healthz(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "unhealthy"}, status=503)
    return JsonResponse({"status": "ok"})


@require_GET
def robots_txt(request):
    sitemap_url = f"{settings.SITE_URL}{reverse('sitemap')}"
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /api/",
        "",
        f"Sitemap: {sitemap_url}",
        "",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


@require_GET
def project_wake(request, slug):
    """Waiting page between clicking "Live" and the free-hosted demo answering."""
    project = get_object_or_404(Project, slug=slug, is_published=True)
    if not project.live_url:
        raise Http404("This project has no live site.")
    response = render(request, "portfolio/wake.html", {"project": project})
    patch_cache_control(response, no_store=True)
    return response
