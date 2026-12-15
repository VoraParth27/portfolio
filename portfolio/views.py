"""Public views: home page, project details, contact form, resume download."""
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import ContactForm
from .models import (
    Certification,
    Contact,
    Education,
    Experience,
    Project,
    Resume,
    Skill,
    SkillCategory,
)

SUCCESS_TEXT = "Thank you! Your message has been sent. I'll get back to you soon."


def _is_ajax(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _client_ip(request):
    return request.META.get("REMOTE_ADDR") or None


def _home_context(form):
    categories = SkillCategory.objects.prefetch_related("skills")
    projects = Project.objects.filter(is_published=True)
    certifications = Certification.objects.all()
    # Real numbers from the database (nothing invented).
    stats = [
        {"value": projects.count(), "label": "Projects", "icon": "bi-kanban"},
        {"value": Skill.objects.count(), "label": "Technologies", "icon": "bi-stack"},
        {"value": certifications.count(), "label": "Certifications", "icon": "bi-patch-check"},
    ]
    return {
        "categories": categories,
        "education_list": Education.objects.all(),
        "projects": projects,
        "certifications": certifications,
        "experiences": Experience.objects.all(),
        "stats": [s for s in stats if s["value"]],
        "form": form,
    }


@require_GET
def home(request):
    return render(request, "portfolio/home.html", _home_context(ContactForm()))


@require_GET
def project_detail(request, slug):
    project = get_object_or_404(Project, slug=slug, is_published=True)
    others = Project.objects.filter(is_published=True).exclude(pk=project.pk)[:3]
    return render(request, "portfolio/project_detail.html", {"project": project, "other_projects": others})


@require_POST
def contact_submit(request):
    """Handles the contact form for both JavaScript (AJAX) and plain submissions."""
    ajax = _is_ajax(request)

    def success():
        if ajax:
            return JsonResponse({"ok": True, "message": SUCCESS_TEXT})
        messages.success(request, SUCCESS_TEXT)
        return redirect("/#contact")

    def failure(message, errors=None, form=None, status=400):
        if ajax:
            return JsonResponse({"ok": False, "message": message, "errors": errors or {}}, status=status)
        messages.error(request, message)
        return render(request, "portfolio/home.html", _home_context(form or ContactForm()), status=status)

    # Spam check 1 - honeypot. Pretend it worked so bots learn nothing.
    if request.POST.get("website", "").strip():
        return success()

    # Spam check 2 - limit messages per IP address.
    ip = _client_ip(request)
    if ip:
        since = timezone.now() - timedelta(hours=1)
        if Contact.objects.filter(ip_address=ip, created_at__gte=since).count() >= settings.CONTACT_MAX_PER_HOUR:
            return failure("You have sent several messages recently. Please try again later.", status=429)

    form = ContactForm(request.POST)
    if form.is_valid():
        contact = form.save(commit=False)
        contact.ip_address = ip
        contact.save()
        return success()

    errors = {field: [str(e) for e in errs] for field, errs in form.errors.items()}
    return failure("Please fix the highlighted fields and try again.", errors=errors, form=form)


@require_GET
def resume_download(request):
    """Serve the active resume from private storage."""
    resume = Resume.current()
    if resume is None:
        raise Http404("No resume has been uploaded yet.")
    try:
        return FileResponse(resume.file.open("rb"), as_attachment=True, filename=resume.download_name)
    except (FileNotFoundError, OSError):
        raise Http404("The resume file is missing.")
