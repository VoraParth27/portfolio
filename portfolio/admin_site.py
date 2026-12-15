"""Customised admin site: dashboard statistics + brute-force login protection."""
from django.conf import settings
from django.contrib import admin
from django.core.cache import cache
from django.http import HttpResponse


def _client_ip(request):
    return request.META.get("REMOTE_ADDR", "unknown")


class PortfolioAdminSite(admin.AdminSite):
    site_header = "Parth Vora · Portfolio Admin"
    site_title = "Portfolio Admin"
    index_title = "Dashboard"

    # ---- Dashboard ---------------------------------------------------------
    def index(self, request, extra_context=None):
        # Imported here so the admin site can load before models are ready.
        from django.contrib.admin.models import LogEntry

        from .models import Certification, Contact, Project, Skill

        extra_context = extra_context or {}
        extra_context.update({
            "stats": [
                {"label": "Contact messages", "value": Contact.objects.count(),
                 "icon": "✉", "url": "admin:portfolio_contact_changelist"},
                {"label": "Unread messages", "value": Contact.objects.filter(is_read=False).count(),
                 "icon": "●", "url": "admin:portfolio_contact_changelist", "query": "?is_read__exact=0",
                 "highlight": True},
                {"label": "Projects", "value": Project.objects.count(),
                 "icon": "▣", "url": "admin:portfolio_project_changelist"},
                {"label": "Skills", "value": Skill.objects.count(),
                 "icon": "★", "url": "admin:portfolio_skill_changelist"},
                {"label": "Certifications", "value": Certification.objects.count(),
                 "icon": "✔", "url": "admin:portfolio_certification_changelist"},
            ],
            "recent_messages": Contact.objects.order_by("-created_at")[:5],
            "recent_activity": LogEntry.objects.select_related("user", "content_type")[:8],
        })
        return super().index(request, extra_context=extra_context)

    # ---- Login protection --------------------------------------------------
    def login(self, request, extra_context=None):
        """Temporarily block an IP address after too many failed logins."""
        key = f"admin-login-failures:{_client_ip(request)}"
        limit = settings.ADMIN_MAX_LOGIN_FAILURES

        if request.method == "POST" and cache.get(key, 0) >= limit:
            return HttpResponse(
                "Too many failed login attempts. Please try again in a few minutes.",
                status=429,
            )

        response = super().login(request, extra_context)

        if request.method == "POST":
            if response.status_code == 302:        # successful login
                cache.delete(key)
            else:                                   # form re-rendered with errors
                try:
                    cache.add(key, 0, settings.ADMIN_LOCKOUT_SECONDS)
                    cache.incr(key)
                except ValueError:
                    cache.set(key, 1, settings.ADMIN_LOCKOUT_SECONDS)
        return response
