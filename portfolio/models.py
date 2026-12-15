"""Database models for the portfolio (stored in SQLite via the Django ORM)."""
import os
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import (
    MaxLengthValidator,
    MaxValueValidator,
    MinLengthValidator,
    MinValueValidator,
)
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone
from django.utils.text import slugify

from .storage import private_storage
from .validators import validate_image_file, validate_resume_file


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def split_lines(text):
    """Turn a multi-line text field into a clean list (one item per line)."""
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def _random_filename(folder, filename):
    """Store uploads under a random name so user-supplied names are never trusted."""
    ext = os.path.splitext(filename)[1].lower()
    return f"{folder}/{uuid.uuid4().hex}{ext}"


def avatar_upload_path(instance, filename):
    return _random_filename("avatars", filename)


def project_upload_path(instance, filename):
    return _random_filename("projects", filename)


def resume_upload_path(instance, filename):
    return _random_filename("resumes", filename)


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# --------------------------------------------------------------------------
# Profile (only one row is allowed)
# --------------------------------------------------------------------------
class Profile(TimeStampedModel):
    name = models.CharField(max_length=100)
    title = models.CharField(
        max_length=150, help_text="Example: Full Stack Developer | AI/ML Enthusiast"
    )
    intro = models.TextField(
        help_text="Short introduction shown in the hero section on the home page."
    )
    avatar = models.ImageField(
        upload_to=avatar_upload_path, blank=True, validators=[validate_image_file],
        help_text="Square photo works best (JPG, PNG or WEBP, max 3 MB). "
                  "If empty, your initials are shown.",
    )

    # About section
    about_me = models.TextField(blank=True, help_text="Main 'About me' text. Blank line = new paragraph.")
    career_goals = models.TextField(blank=True)
    technical_interests = models.TextField(blank=True, help_text="One interest per line.")
    personal_intro = models.TextField(blank=True)
    soft_skills = models.TextField(blank=True, help_text="One per line.")
    languages = models.TextField(blank=True, help_text="Spoken languages, one per line.")

    # Contact details
    location = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    show_contact_details = models.BooleanField(
        default=False,
        help_text="Tick to show your email and phone on the public website. "
                  "Leave unticked to keep them private (visitors use the contact form).",
    )

    # Social links - a button is shown on the site only when a URL is filled in
    github_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True, verbose_name="Twitter / X URL")

    class Meta:
        verbose_name = "Profile"
        verbose_name_plural = "Profile"

    def __str__(self):
        return self.name

    def clean(self):
        # Only one profile may exist.
        if not self.pk and Profile.objects.exists():
            raise ValidationError("A profile already exists. Edit it instead of adding a new one.")

    def save(self, *args, **kwargs):
        if not self.pk and Profile.objects.exists():
            raise ValidationError("A profile already exists. Edit it instead of adding a new one.")
        super().save(*args, **kwargs)

    @property
    def initials(self):
        parts = [p for p in self.name.split() if p]
        return "".join(p[0] for p in parts[:2]).upper() or "?"

    @property
    def title_parts(self):
        """'Full Stack Developer | AI/ML Enthusiast' -> ['Full Stack Developer', 'AI/ML Enthusiast']"""
        return [p.strip() for p in self.title.split("|") if p.strip()]

    @property
    def about_paragraphs(self):
        return [p.strip() for p in (self.about_me or "").split("\n\n") if p.strip()]

    @property
    def interest_list(self):
        return split_lines(self.technical_interests)

    @property
    def soft_skill_list(self):
        return split_lines(self.soft_skills)

    @property
    def language_list(self):
        return split_lines(self.languages)

    @property
    def social_links(self):
        """(label, url, bootstrap-icon) for every social URL that is filled in."""
        candidates = [
            ("GitHub", self.github_url, "bi-github"),
            ("LinkedIn", self.linkedin_url, "bi-linkedin"),
            ("Twitter / X", self.twitter_url, "bi-twitter-x"),
        ]
        return [(label, url, icon) for label, url, icon in candidates if url]


# --------------------------------------------------------------------------
# Skills
# --------------------------------------------------------------------------
class SkillCategory(TimeStampedModel):
    name = models.CharField(max_length=80, unique=True)
    icon = models.CharField(
        max_length=50, blank=True, default="bi-code-slash",
        help_text="Bootstrap Icons class, e.g. bi-code-slash (see icons.getbootstrap.com).",
    )
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers appear first.")

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "Skill categories"

    def __str__(self):
        return self.name


class Skill(TimeStampedModel):
    category = models.ForeignKey(SkillCategory, on_delete=models.CASCADE, related_name="skills")
    name = models.CharField(max_length=60)
    proficiency = models.PositiveSmallIntegerField(
        default=70,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text="Your level from 1 to 100 (shown as the progress bar).",
    )
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["category__order", "order", "name"]
        constraints = [
            models.UniqueConstraint(fields=["category", "name"], name="unique_skill_per_category")
        ]

    def __str__(self):
        return f"{self.name} ({self.category})"


# --------------------------------------------------------------------------
# Education, experience, certifications
# --------------------------------------------------------------------------
class Education(TimeStampedModel):
    institution = models.CharField(max_length=200)
    degree = models.CharField(max_length=200)
    period = models.CharField(
        max_length=60, help_text="Text exactly as you want it shown, e.g. 'June 2022 – April 2025'."
    )
    score_label = models.CharField(max_length=40, blank=True, help_text="Example: CGPA, Percentage")
    score_value = models.CharField(max_length=20, blank=True, help_text="Example: 8.50")
    is_current = models.BooleanField(default=False, help_text="Shows a 'Pursuing' badge.")
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers appear first (newest first).")

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name_plural = "Education"
        constraints = [
            models.UniqueConstraint(fields=["institution", "degree"], name="unique_education")
        ]

    def __str__(self):
        return f"{self.degree} - {self.institution}"


class Experience(TimeStampedModel):
    """Optional. The section only appears on the site when you add an entry."""

    role = models.CharField(max_length=150)
    company = models.CharField(max_length=150)
    period = models.CharField(max_length=60, help_text="Example: 'Jan 2025 – Mar 2025'")
    description = models.TextField(blank=True, help_text="One achievement per line.")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["role", "company"], name="unique_experience")
        ]

    def __str__(self):
        return f"{self.role} at {self.company}"

    @property
    def points(self):
        return split_lines(self.description)


class Certification(TimeStampedModel):
    title = models.CharField(max_length=200, unique=True)
    issuer = models.CharField(max_length=150, blank=True, help_text="Example: Coursera, NPTEL")
    issue_date = models.DateField(null=True, blank=True)
    credential_url = models.URLField(blank=True, help_text="Link to verify the certificate (optional).")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return self.title


# --------------------------------------------------------------------------
# Projects
# --------------------------------------------------------------------------
class Project(TimeStampedModel):
    title = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=170, unique=True, blank=True,
                            help_text="Used in the project's web address. Auto-filled from the title.")
    short_description = models.CharField(max_length=300, help_text="Shown on the project card.")
    description = models.TextField(blank=True, help_text="Longer description for the details page.")
    highlights = models.TextField(blank=True, help_text="Key features / achievements, one per line.")
    technologies = models.CharField(max_length=300, help_text="Comma-separated, e.g. React.js, Node.js, MongoDB")
    image = models.ImageField(upload_to=project_upload_path, blank=True,
                              validators=[validate_image_file],
                              help_text="JPG, PNG or WEBP, max 3 MB. A coloured placeholder is used if empty.")
    github_url = models.URLField(blank=True)
    live_url = models.URLField(blank=True, verbose_name="Live demo URL")
    is_published = models.BooleanField(default=True, help_text="Untick to hide the project from the site.")
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers appear first.")

    class Meta:
        ordering = ["order", "-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title) or "project"
            slug, n = base, 2
            while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def tech_list(self):
        return [t.strip() for t in self.technologies.split(",") if t.strip()]

    @property
    def highlight_list(self):
        return split_lines(self.highlights)


# --------------------------------------------------------------------------
# Contact messages
# --------------------------------------------------------------------------
class Contact(TimeStampedModel):
    name = models.CharField(max_length=100, validators=[MinLengthValidator(2)])
    email = models.EmailField(blank=True)
    # phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=150, validators=[MinLengthValidator(3)])
    message = models.TextField(validators=[MinLengthValidator(10), MaxLengthValidator(3000)])
    is_read = models.BooleanField(default=False, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Contact message"
        verbose_name_plural = "Contact messages"

    def __str__(self):
        return f"{self.subject} - {self.name}"


# --------------------------------------------------------------------------
# Resume (stored privately, served only through the download view)
# --------------------------------------------------------------------------
class Resume(TimeStampedModel):
    title = models.CharField(max_length=100, default="Resume")
    file = models.FileField(
        upload_to=resume_upload_path, storage=private_storage,
        validators=[validate_resume_file],
        help_text="PDF (recommended), DOC or DOCX, max 5 MB.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="The active resume is the one visitors download. "
                  "Activating one automatically deactivates the others.",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({'active' if self.is_active else 'inactive'})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_active:
            Resume.objects.exclude(pk=self.pk).filter(is_active=True).update(
                is_active=False, updated_at=timezone.now()
            )

    @classmethod
    def current(cls):
        return cls.objects.filter(is_active=True).exclude(file="").order_by("-updated_at").first()

    @property
    def download_name(self):
        ext = os.path.splitext(self.file.name)[1].lower() or ".pdf"
        return f"Parth_Vora_Resume{ext}"


# --------------------------------------------------------------------------
# Remove uploaded files from disk when their record is deleted
# --------------------------------------------------------------------------
@receiver(post_delete, sender=Resume)
@receiver(post_delete, sender=Project)
@receiver(post_delete, sender=Profile)
def delete_files_with_record(sender, instance, **kwargs):
    for field_name in ("file", "image", "avatar"):
        field = getattr(instance, field_name, None)
        if field and field.name:
            try:
                field.storage.delete(field.name)
            except OSError:
                pass
