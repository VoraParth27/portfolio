"""Root URL configuration."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # The admin address comes from DJANGO_ADMIN_URL; it is never linked publicly.
    path(settings.ADMIN_URL, admin.site.urls),
    path("", include("portfolio.urls")),
]

# Serve uploaded public images only while developing.
# In production, let your web server (nginx/Apache) serve /media/.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
