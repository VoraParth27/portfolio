"""Variables available in every public template."""
from django.conf import settings
from django.utils import timezone

from .models import Certification, Experience, Profile, Resume


def site_context(request):
    # Admin pages don't need any of this.
    if request.path.startswith("/" + settings.ADMIN_URL):
        return {}

    # Before the profile is created, fall back to the basics so the site still renders.
    profile = Profile.objects.first() or Profile(
        name="Parth Vora",
        title="Full Stack Developer | AI/ML Enthusiast",
        intro="",
    )
    return {
        "profile": profile,
        "has_resume": Resume.current() is not None,
        "has_certifications": Certification.objects.exists(),
        "has_experience": Experience.objects.exists(),
        "current_year": timezone.localdate().year,
    }
