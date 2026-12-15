"""Validators for uploaded files (extension, size and real content type)."""
import os

from django.core.exceptions import ValidationError

MAX_IMAGE_MB = 3
MAX_RESUME_MB = 5
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
RESUME_EXTENSIONS = {".pdf", ".doc", ".docx"}

# "Magic bytes" that every genuine file of that type starts with.
RESUME_SIGNATURES = {
    ".pdf": (b"%PDF-",),
    ".docx": (b"PK\x03\x04",),
    ".doc": (b"\xd0\xcf\x11\xe0",),
}


def _is_already_saved(file):
    """Files already stored in the database were validated when uploaded."""
    return getattr(file, "_committed", False)


def validate_image_file(file):
    if _is_already_saved(file):
        return
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in IMAGE_EXTENSIONS:
        raise ValidationError("Only JPG, PNG or WEBP images are allowed.")
    if file.size > MAX_IMAGE_MB * 1024 * 1024:
        raise ValidationError(f"Image is too large. Maximum size is {MAX_IMAGE_MB} MB.")


def validate_resume_file(file):
    if _is_already_saved(file):
        return
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in RESUME_EXTENSIONS:
        raise ValidationError("Only PDF, DOC or DOCX files are allowed.")
    if file.size > MAX_RESUME_MB * 1024 * 1024:
        raise ValidationError(f"Resume is too large. Maximum size is {MAX_RESUME_MB} MB.")
    # Check the real content, not just the file name.
    try:
        file.seek(0)
        head = file.read(8)
        file.seek(0)
    except (OSError, ValueError):
        raise ValidationError("The uploaded file could not be read.")
    if not any(head.startswith(sig) for sig in RESUME_SIGNATURES[ext]):
        raise ValidationError("The file content does not match its extension.")
