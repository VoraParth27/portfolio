"""Contact form with validation and basic spam protection."""
import re
import time
from datetime import timedelta

from django import forms
from django.conf import settings
from django.core import signing
from django.utils import timezone

from .models import Contact

TOKEN_SALT = "portfolio.contact-form"
TOKEN_MAX_AGE = 60 * 60 * 2  # a rendered form stays valid for 2 hours


def make_form_token():
    """Signed timestamp placed in the form when it is rendered."""
    return signing.dumps(time.time(), salt=TOKEN_SALT)


class ContactForm(forms.ModelForm):
    # Honeypot: hidden from humans. Bots that fill every field reveal themselves.
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "tabindex": "-1", "autocomplete": "off", "aria-hidden": "true",
    }))
    # Signed render-time token: lets us reject forms submitted impossibly fast.
    ts = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Contact
        fields = ["name", "email", "subject", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Your name", "autocomplete": "name", "maxlength": 100}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com", "autocomplete": "email"}),
            "subject": forms.TextInput(attrs={"placeholder": "What is this about?", "maxlength": 150}),
            "message": forms.Textarea(attrs={"placeholder": "Write your message...", "rows": 6, "maxlength": 3000}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            self.initial["ts"] = make_form_token()

    # ---- field-level validation ------------------------------------------
    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        if len(re.findall(r"[^\W\d_]", name)) < 2:
            raise forms.ValidationError("Please enter your real name.")
        return name

    def clean_subject(self):
        return " ".join(self.cleaned_data["subject"].split())

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 10:
            raise forms.ValidationError("Your message is too short (at least 10 characters).")
        if len(re.findall(r"https?://|www\.", message, flags=re.I)) > 2:
            raise forms.ValidationError("Please include at most two links in your message.")
        return message

    def clean_ts(self):
        token = self.cleaned_data.get("ts", "")
        try:
            started = signing.loads(token, salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE)
        except signing.BadSignature:
            raise forms.ValidationError("This form has expired. Please refresh the page and try again.")
        if time.time() - float(started) < getattr(settings, "CONTACT_MIN_SECONDS", 3):
            raise forms.ValidationError("That was very fast! Please take a moment and try again.")
        return token

    # ---- whole-form validation -------------------------------------------
    def clean(self):
        cleaned = super().clean()
        email, message = cleaned.get("email"), cleaned.get("message")
        if email and message:
            recent = timezone.now() - timedelta(minutes=10)
            if Contact.objects.filter(email__iexact=email, message=message, created_at__gte=recent).exists():
                raise forms.ValidationError("This message was already received. Thank you!")
        return cleaned
