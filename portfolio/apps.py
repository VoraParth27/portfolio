from django.apps import AppConfig
from django.contrib.admin.apps import AdminConfig


class PortfolioConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "portfolio"
    verbose_name = "Portfolio"


class PortfolioAdminConfig(AdminConfig):
    """Makes Django use our custom admin site (dashboard + login protection)."""

    default_site = "portfolio.admin_site.PortfolioAdminSite"
