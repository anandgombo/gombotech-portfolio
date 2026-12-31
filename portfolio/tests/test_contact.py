"""Tests for the contact form: validation, spam protection, rate limiting and delivery."""

import time
from unittest import mock

# Capture the real clock before any test patches time.time (the forms module
# shares the global time module object, so a patched clock calling time.time
# would recurse into itself).
_real_time = time.time

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings

from portfolio.forms import make_contact_token
from portfolio.models import ContactMessage

VALID = {
    "name": "Priya Sharma",
    "email": "priya@example.com",
    "subject": "Django developer role",
    "message": "Hello Anand, we would like to talk about a Django developer opening on our team.",
    "website": "",
}


def fresh_token():
    return make_contact_token()


def aged_now():
    """A clock far enough past token issue to pass the minimum fill time."""
    return _real_time() + 120


class ContactFormTests(TestCase):
    url = "/contact/"

    def setUp(self):
        cache.clear()

    def post(self, ajax=True, aged=True, **overrides):
        data = dict(VALID, form_token=fresh_token())
        data.update(overrides)
        extra = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"} if ajax else {}
        if aged:
            with mock.patch("portfolio.forms.time.time", side_effect=aged_now):
                return self.client.post(self.url, data, **extra)
        return self.client.post(self.url, data, **extra)

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_valid_submission_is_stored(self):
        response = self.post()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        message = ContactMessage.objects.get()
        self.assertEqual(message.email, "priya@example.com")
        self.assertEqual(message.subject, "Django developer role")
        self.assertEqual(message.email_status, ContactMessage.EmailStatus.NOT_CONFIGURED)
        self.assertEqual(len(mail.outbox), 0)

    def test_valid_submission_returns_new_form_token(self):
        token = self.post().json()["form_token"]
        self.assertTrue(token)
        self.assertNotEqual(token, fresh_token())

    def test_too_fast_submission_is_rejected(self):
        response = self.post(aged=False)
        self.assertEqual(response.status_code, 400)
        errors = response.json()["errors"]
        self.assertIn("form_token", errors)
        self.assertFalse(ContactMessage.objects.exists())

    def test_missing_or_tampered_token_is_rejected(self):
        for token in ("", "not-a-token", fresh_token()[:-3] + "abc"):
            with self.subTest(token=token):
                response = self.post(form_token=token)
                self.assertEqual(response.status_code, 400)
                self.assertIn("form_token", response.json()["errors"])
        self.assertFalse(ContactMessage.objects.exists())

    def test_expired_token_is_rejected(self):
        token = fresh_token()
        with mock.patch("portfolio.forms.time.time", side_effect=lambda: _real_time() + 3 * 60 * 60):
            response = self.post(form_token=token, aged=False)
        self.assertEqual(response.status_code, 400)
        self.assertIn("form_token", response.json()["errors"])

    def test_invalid_email_is_rejected(self):
        response = self.post(email="not-an-email")
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json()["errors"])

    def test_short_message_is_rejected(self):
        response = self.post(message="too short")
        self.assertEqual(response.status_code, 400)
        self.assertIn("message", response.json()["errors"])

    def test_message_with_too_many_links_is_rejected(self):
        response = self.post(message="Check https://a.example https://b.example https://c.example https://d.example for details.")
        self.assertEqual(response.status_code, 400)
        self.assertIn("message", response.json()["errors"])

    def test_html_in_name_is_stripped(self):
        self.post(name="<b>Priya</b> Sharma")
        self.assertEqual(ContactMessage.objects.get().name, "Priya Sharma")

    def test_honeypot_returns_success_without_storing(self):
        response = self.post(website="http://spam.example")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertFalse(ContactMessage.objects.exists())

    def test_oversized_message_is_rejected(self):
        response = self.post(message="a" * 4001)
        self.assertEqual(response.status_code, 400)
        self.assertIn("message", response.json()["errors"])

    def test_non_ajax_submission_redirects_with_anchor(self):
        response = self.post(ajax=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/#contact")
        self.assertTrue(ContactMessage.objects.exists())

    def test_non_ajax_invalid_submission_rerenders_page(self):
        response = self.post(ajax=False, email="bad")
        self.assertEqual(response.status_code, 400)
        html = response.content.decode()
        self.assertIn("Enter a valid email address.", html)
        self.assertIn('id="contact-form"', html)


@override_settings(CONTACT_RATE_LIMIT=2, CONTACT_RATE_WINDOW=600)
class ContactRateLimitTests(TestCase):
    url = "/contact/"

    def setUp(self):
        cache.clear()

    def submit(self):
        data = dict(VALID, form_token=fresh_token())
        with mock.patch("portfolio.forms.time.time", side_effect=aged_now):
            return self.client.post(self.url, data, HTTP_X_REQUESTED_WITH="XMLHttpRequest")

    def test_limit_returns_429_and_blocks_storage(self):
        self.assertEqual(self.submit().status_code, 200)
        self.assertEqual(self.submit().status_code, 200)
        response = self.submit()
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response["Retry-After"], "600")
        self.assertFalse(response.json()["ok"])
        self.assertEqual(ContactMessage.objects.count(), 2)

    def test_rejected_and_honeypot_posts_do_not_consume_quota(self):
        for _ in range(3):
            data = dict(VALID, form_token=fresh_token(), website="bot")
            self.client.post(self.url, data, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
            data = dict(VALID, form_token=fresh_token(), email="bad")
            self.client.post(self.url, data, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(self.submit().status_code, 200)

    def test_different_clients_have_separate_quotas(self):
        self.submit()
        self.submit()
        response = self.submit()
        self.assertEqual(response.status_code, 429)
        with mock.patch("portfolio.services.get_client_ip", return_value="203.0.113.9"):
            data = dict(VALID, form_token=fresh_token())
            with mock.patch("portfolio.forms.time.time", side_effect=aged_now):
                other = self.client.post(self.url, data, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(other.status_code, 200)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CONTACT_EMAIL_ENABLED=True,
    CONTACT_RECIPIENT_EMAIL="owner@example.com",
    DEFAULT_FROM_EMAIL="GomboTech Portfolio <noreply@example.com>",
)
class ContactEmailDeliveryTests(TestCase):
    url = "/contact/"

    def setUp(self):
        cache.clear()

    def post(self):
        data = dict(VALID, form_token=fresh_token())
        with mock.patch("portfolio.forms.time.time", side_effect=aged_now):
            return self.client.post(self.url, data, HTTP_X_REQUESTED_WITH="XMLHttpRequest")

    def test_email_is_sent_and_status_recorded(self):
        response = self.post()
        self.assertEqual(response.status_code, 200)
        message = ContactMessage.objects.get()
        self.assertEqual(message.email_status, ContactMessage.EmailStatus.SENT)
        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        self.assertIn("[GomboTech]", sent.subject)
        self.assertEqual(sent.to, ["owner@example.com"])
        self.assertEqual(sent.reply_to, ["priya@example.com"])
        self.assertIn("priya@example.com", sent.body)

    def test_email_failure_keeps_message_and_marks_failed(self):
        with mock.patch("portfolio.services.EmailMessage.send", side_effect=OSError("smtp down")):
            response = self.post()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        message = ContactMessage.objects.get()
        self.assertEqual(message.email_status, ContactMessage.EmailStatus.FAILED)
