"""Admin configuration: manage every part of the portfolio without touching code."""
from django import forms
from django.contrib import admin, messages
from django.db import models
from django.http import FileResponse, Http404
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils.html import format_html

from .models import (
    Certification,
    Contact,
    Education,
    Experience,
    Profile,
    Project,
    Resume,
    Skill,
    SkillCategory,
)


# --------------------------------------------------------------------------
# Profile (single record)
# --------------------------------------------------------------------------
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "title", "updated_at")
    fieldsets = (
        ("Basic information", {"fields": ("name", "title", "intro", "avatar")}),
        ("About section", {"fields": ("about_me", "career_goals", "technical_interests",
                                      "personal_intro", "soft_skills", "languages")}),
        ("Contact details", {"fields": ("location", "email", "phone", "show_contact_details")}),
        ("Social links", {"fields": ("github_url", "linkedin_url", "twitter_url"),
                          "description": "A button appears on the site only for links you fill in."}),
    )

    def has_add_permission(self, request):
        return not Profile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # With a single profile, go straight to its edit page.
        profile = Profile.objects.first()
        if profile and self.has_change_permission(request, profile):
            return redirect(reverse("admin:portfolio_profile_change", args=[profile.pk]))
        return super().changelist_view(request, extra_context)


# --------------------------------------------------------------------------
# Skills
# --------------------------------------------------------------------------
class SkillInline(admin.TabularInline):
    model = Skill
    extra = 1
    fields = ("name", "proficiency", "order")


@admin.register(SkillCategory)
class SkillCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "order", "skill_count")
    list_editable = ("order",)
    search_fields = ("name",)
    inlines = [SkillInline]

    @admin.display(description="Skills")
    def skill_count(self, obj):
        return obj.skills.count()


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "proficiency", "order")
    list_editable = ("proficiency", "order")
    list_filter = ("category",)
    search_fields = ("name", "category__name")


# --------------------------------------------------------------------------
# Education, experience, certifications
# --------------------------------------------------------------------------
@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("institution", "degree", "period", "score_label", "score_value", "is_current", "order")
    list_editable = ("order",)
    list_filter = ("is_current",)
    search_fields = ("institution", "degree")


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ("role", "company", "period", "order")
    list_editable = ("order",)
    search_fields = ("role", "company")


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ("title", "issuer", "issue_date", "order")
    list_editable = ("order",)
    list_filter = ("issuer",)
    search_fields = ("title", "issuer")


# --------------------------------------------------------------------------
# Projects
# --------------------------------------------------------------------------
@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("thumbnail", "title", "technologies", "is_published", "order", "updated_at")
    list_display_links = ("thumbnail", "title")
    list_editable = ("is_published", "order")
    list_filter = ("is_published",)
    search_fields = ("title", "short_description", "technologies")
    prepopulated_fields = {"slug": ("title",)}
    fieldsets = (
        (None, {"fields": ("title", "slug", "is_published", "order")}),
        ("Content", {"fields": ("short_description", "description", "highlights", "technologies", "image")}),
        ("Links", {"fields": ("github_url", "live_url"),
                   "description": "Buttons appear on the site only for links you fill in."}),
    )

    @admin.display(description="Image")
    def thumbnail(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width:56px;height:40px;object-fit:cover;border-radius:6px">',
                               obj.image.url)
        return "—"


# --------------------------------------------------------------------------
# Contact messages
# --------------------------------------------------------------------------
@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "is_read", "created_at")
    list_filter = ("is_read", ("created_at", admin.DateFieldListFilter))
    search_fields = ("name", "email", "subject", "message")
    date_hierarchy = "created_at"
    actions = ["mark_as_read", "mark_as_unread"]
    readonly_fields = ("name", "email", "subject", "message", "ip_address", "created_at", "updated_at")
    fields = ("name", "email", "subject", "message", "created_at", "ip_address", "is_read")

    def has_add_permission(self, request):
        return False  # messages only arrive through the public contact form

    def change_view(self, request, object_id, form_url="", extra_context=None):
        # Opening a message marks it as read.
        if request.method == "GET":
            obj = self.get_object(request, object_id)
            if obj is not None and not obj.is_read and self.has_view_or_change_permission(request, obj):
                Contact.objects.filter(pk=obj.pk).update(is_read=True)
        return super().change_view(request, object_id, form_url, extra_context)

    @admin.action(description="Mark selected messages as read")
    def mark_as_read(self, request, queryset):
        count = queryset.update(is_read=True)
        self.message_user(request, f"{count} message(s) marked as read.", messages.SUCCESS)

    @admin.action(description="Mark selected messages as unread")
    def mark_as_unread(self, request, queryset):
        count = queryset.update(is_read=False)
        self.message_user(request, f"{count} message(s) marked as unread.", messages.SUCCESS)


# --------------------------------------------------------------------------
# Resume
# --------------------------------------------------------------------------
@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "file_name", "created_at", "download_link")
    list_filter = ("is_active",)
    # A plain file input: the resume has no public URL, so no "current file" link.
    formfield_overrides = {models.FileField: {"widget": forms.FileInput}}

    @admin.display(description="File")
    def file_name(self, obj):
        return obj.file.name.split("/")[-1] if obj.file else "—"

    @admin.display(description="Download")
    def download_link(self, obj):
        if not obj.file:
            return "—"
        url = reverse("admin:portfolio_resume_download", args=[obj.pk])
        return format_html('<a href="{}">Download</a>', url)

    def get_urls(self):
        custom = [
            path("<int:pk>/download/", self.admin_site.admin_view(self.download_view),
                 name="portfolio_resume_download"),
        ]
        return custom + super().get_urls()

    def download_view(self, request, pk):
        resume = self.get_object(request, str(pk))
        if resume is None or not resume.file:
            raise Http404("Resume not found.")
        try:
            return FileResponse(resume.file.open("rb"), as_attachment=True, filename=resume.download_name)
        except (FileNotFoundError, OSError):
            raise Http404("The resume file is missing on disk.")
