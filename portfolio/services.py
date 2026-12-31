import hashlib
import logging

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
