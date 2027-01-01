import hashlib
import logging
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMessage

from .models import ContactMessage

logger = logging.getLogger(__name__)


def get_client_ip(request) -> str:
    if settings.TRUST_X_FORWARDED_FOR:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def rate_limit_key(request) -> str:
    fingerprint = f"{get_client_ip(request)}:{settings.SECRET_KEY}"
    digest = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:32]
    return f"contact-rate:{digest}"


def is_rate_limited(request) -> bool:
    return cache.get(rate_limit_key(request), 0) >= settings.CONTACT_RATE_LIMIT


def record_submission(request) -> None:
    key = rate_limit_key(request)
    cache.set(key, cache.get(key, 0) + 1, settings.CONTACT_RATE_WINDOW)


def submit_contact_message(form) -> ContactMessage:
    contact = ContactMessage.objects.create(
        name=form.cleaned_data["name"],
        email=form.cleaned_data["email"],
        subject=form.cleaned_data["subject"],
        message=form.cleaned_data["message"],
    )
    if settings.CONTACT_EMAIL_ENABLED and settings.CONTACT_RECIPIENT_EMAIL:
        try:
            EmailMessage(
                subject=f"[GomboTech] {contact.subject}",
                body=(
                    f"New portfolio message\n\nFrom: {contact.name} <{contact.email}>\n"
                    f"Subject: {contact.subject}\n\n{contact.message}"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[settings.CONTACT_RECIPIENT_EMAIL],
                reply_to=[contact.email],
            ).send(fail_silently=False)
            contact.email_status = ContactMessage.EmailStatus.SENT
        except Exception:
            logger.exception("Contact email delivery failed for message %s", contact.pk)
            contact.email_status = ContactMessage.EmailStatus.FAILED
        contact.save(update_fields=["email_status"])
    return contact


# Free Render web services sleep after a quiet spell and Render's edge answers 502/503/504
# while the instance boots, so the portfolio asks the demo itself before linking the visitor.
LIVE_STATUS_CACHE_SECONDS = 10
LIVE_PROBE_TIMEOUT_SECONDS = 8
WAKING_STATUS_CODES = {502, 503, 504}


def is_probeable_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url or "")
    return parsed.scheme == "https" and (parsed.hostname or "").endswith(".onrender.com")


def is_same_host(url: str, host: str) -> bool:
    return urllib.parse.urlparse(url or "").hostname == (host or "").split(":")[0].lower()


def probe_live_url(url: str) -> dict:
    """Any HTTP answer other than a gateway error means the instance is awake."""
    request = urllib.request.Request(
        url, headers={"User-Agent": "gombotech-portfolio-status/1.0", "Accept": "text/html,*/*"}
    )
    try:
        with urllib.request.urlopen(request, timeout=LIVE_PROBE_TIMEOUT_SECONDS) as response:
            status_code = response.status
    except urllib.error.HTTPError as exc:
        status_code = exc.code
    except Exception:
        return {"state": "down", "status_code": 0}
    if status_code in WAKING_STATUS_CODES:
        return {"state": "waking", "status_code": status_code}
    if status_code >= 500:
        return {"state": "down", "status_code": status_code}
    return {"state": "ready", "status_code": status_code}


def live_status(slug: str, url: str) -> dict:
    key = f"live-status:{slug}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    result = probe_live_url(url)
    cache.set(key, result, LIVE_STATUS_CACHE_SECONDS)
    return result
