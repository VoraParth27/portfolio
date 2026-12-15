"""Private file storage for the resume.

Files saved here live in PRIVATE_MEDIA_ROOT, which has no public URL. The only
way to get the file is the download view, so the resume cannot be fetched by
guessing a /media/... path.
"""
import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PrivateStorage(FileSystemStorage):
    @property
    def base_location(self):
        return str(settings.PRIVATE_MEDIA_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        # Intentionally no public URL.
        return ""


def private_storage():
    """Callable used by FileField(storage=...) so migrations stay portable."""
    return PrivateStorage()
