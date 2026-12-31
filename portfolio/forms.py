import time

from django import forms
from django.conf import settings
from django.core import signing
from django.core.exceptions import ValidationError
from django.utils.html import strip_tags

CONTACT_SALT = "gombotech.contact.timing"
CONTACT_TOKEN_MAX_AGE = 2 * 60 * 60


def make_contact_token() -> str:
    return signing.TimestampSigner(salt=CONTACT_SALT).sign("contact-form")


class ContactForm(forms.Form):
    name = forms.CharField(
        max_length=80,
        min_length=2,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "name",
                "placeholder": "Your name",
                "class": "field-input",
            }
        ),
    )
    email = forms.EmailField(
        max_length=254,
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "inputmode": "email",
                "placeholder": "you@example.com",
                "class": "field-input",
            }
        ),
    )
    subject = forms.CharField(
        max_length=120,
        min_length=3,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "off",
                "placeholder": "Role, project or collaboration",
                "class": "field-input",
            }
        ),
    )
    message = forms.CharField(
        min_length=20,
        max_length=4000,
        widget=forms.Textarea(
            attrs={
                "rows": 5,
                "placeholder": "Tell me a little about the opportunity or idea…",
                "class": "field-input field-textarea",
            }
        ),
    )
    website = forms.CharField(required=False, widget=forms.HiddenInput())
    form_token = forms.CharField(required=False, widget=forms.HiddenInput())

    def clean_name(self):
        value = strip_tags(self.cleaned_data["name"]).strip()
        if len(value) < 2:
            raise ValidationError("Please enter your name.")
        return value

    def clean_subject(self):
        return strip_tags(self.cleaned_data["subject"]).strip()

    def clean_message(self):
        value = self.cleaned_data["message"].strip()
        if len(value) < 20:
            raise ValidationError("Please add a little more detail (at least 20 characters).")
        if value.lower().count("http://") + value.lower().count("https://") > 3:
            raise ValidationError("Please reduce the number of links in your message.")
        return value

    def clean_form_token(self):
        token = self.cleaned_data.get("form_token", "")
        signer = signing.TimestampSigner(salt=CONTACT_SALT)
        try:
            signer.unsign(token, max_age=CONTACT_TOKEN_MAX_AGE)
            # The signed timestamp is the base62-encoded middle part of
            # "payload:timestamp:signature" (see Django's TimestampSigner).
            issued_at = signing.b62_decode(token.rsplit(":", 2)[1])
        except (signing.BadSignature, ValueError):
            raise ValidationError("Your session expired. Please refresh the page and try again.")
        if time.time() - issued_at < settings.CONTACT_MIN_SECONDS:
            raise ValidationError("Please take a moment to review your message, then send it again.")
        return token

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("website"):
            raise ValidationError("Unable to send this message.")
        return cleaned
