"""Automated tests: pages, contact form, spam protection, admin CRUD, uploads."""
import io
import shutil
import tempfile
import time

from django.contrib.auth import get_user_model
from django.core import signing
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import TOKEN_SALT
from .models import (
    Certification,
    Contact,
    Education,
    Profile,
    Project,
    Resume,
    Skill,
    SkillCategory,
)

TMP_MEDIA = tempfile.mkdtemp(prefix="pv_media_")
TMP_PRIVATE = tempfile.mkdtemp(prefix="pv_private_")
PDF_BYTES = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"


def fresh_token(age_seconds=10):
    """A valid form token that looks like it was issued `age_seconds` ago."""
    return signing.dumps(time.time() - age_seconds, salt=TOKEN_SALT)


def png_upload(name="pic.png"):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "purple").save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=TMP_MEDIA, PRIVATE_MEDIA_ROOT=TMP_PRIVATE)
class BaseTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)
        shutil.rmtree(TMP_PRIVATE, ignore_errors=True)

    def setUp(self):
        cache.clear()


# --------------------------------------------------------------------------
class ModelTests(BaseTestCase):
    def test_project_slug_is_unique_and_generated(self):
        a = Project.objects.create(title="My App", short_description="x", technologies="Python")
        b = Project.objects.create(title="My App!", short_description="x", technologies="Python")
        self.assertEqual(a.slug, "my-app")
        self.assertEqual(b.slug, "my-app-2")
        self.assertEqual(a.tech_list, ["Python"])

    def test_duplicate_skill_in_same_category_is_blocked(self):
        cat = SkillCategory.objects.create(name="Languages")
        Skill.objects.create(category=cat, name="Python")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Skill.objects.create(category=cat, name="Python")

    def test_duplicate_certification_blocked(self):
        Certification.objects.create(title="X")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Certification.objects.create(title="X")

    def test_only_one_profile_allowed(self):
        Profile.objects.create(name="A", title="t", intro="i")
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            Profile.objects.create(name="B", title="t", intro="i")

    def test_only_one_active_resume(self):
        r1 = Resume.objects.create(file=SimpleUploadedFile("a.pdf", PDF_BYTES))
        r2 = Resume.objects.create(file=SimpleUploadedFile("b.pdf", PDF_BYTES))
        r1.refresh_from_db()
        self.assertFalse(r1.is_active)
        self.assertEqual(Resume.current().pk, r2.pk)

    def test_deleting_resume_removes_file(self):
        r = Resume.objects.create(file=SimpleUploadedFile("a.pdf", PDF_BYTES))
        storage, name = r.file.storage, r.file.name
        self.assertTrue(storage.exists(name))
        r.delete()
        self.assertFalse(storage.exists(name))


# --------------------------------------------------------------------------
class SampleDataTests(BaseTestCase):
    def test_loads_resume_data(self):
        call_command("load_sample_data", stdout=io.StringIO())
        self.assertEqual(Profile.objects.count(), 1)
        self.assertEqual(Education.objects.count(), 4)
        self.assertEqual(Certification.objects.count(), 3)
        self.assertEqual(Project.objects.count(), 2)
        self.assertEqual(Skill.objects.count(), 19 + 2)  # 19 requested + .NET + VS Code from resume
        self.assertIsNotNone(Resume.current())

    def test_fills_only_blank_linkedin_and_photo_on_existing_profile(self):
        Profile.objects.create(name="Mine", title="T", intro="I", linkedin_url="")
        call_command("load_sample_data", stdout=io.StringIO())
        p = Profile.objects.get()
        self.assertEqual(p.name, "Mine")                       # untouched
        self.assertIn("linkedin.com/in/parth-vora", p.linkedin_url)  # blank filled
        self.assertTrue(p.avatar)                              # blank filled
        p.linkedin_url = "https://www.linkedin.com/in/custom/"
        p.save()
        call_command("load_sample_data", stdout=io.StringIO())
        self.assertEqual(Profile.objects.get().linkedin_url, "https://www.linkedin.com/in/custom/")

    def test_is_idempotent_and_never_overwrites(self):
        call_command("load_sample_data", stdout=io.StringIO())
        Profile.objects.update(name="Edited Name")
        Project.objects.filter(slug="diabetes-prediction-system").update(short_description="My own text")
        call_command("load_sample_data", stdout=io.StringIO())
        self.assertEqual(Profile.objects.get().name, "Edited Name")
        self.assertEqual(Project.objects.get(slug="diabetes-prediction-system").short_description, "My own text")
        self.assertEqual(Project.objects.count(), 2)
        self.assertEqual(Resume.objects.count(), 1)


# --------------------------------------------------------------------------
class PublicPageTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        # Loaded per test (not once per class): deleting a record also deletes its file
        # from disk, which a database rollback cannot undo.
        call_command("load_sample_data", stdout=io.StringIO())

    def test_home_renders_database_content(self):
        r = self.client.get(reverse("portfolio:home"))
        self.assertEqual(r.status_code, 200)
        for text in ("Parth Vora", "Silver Oak University", "Food Delivery Application",
                     "Diabetes Prediction System", "Scikit-learn", "Machine Learning with Python",
                     "Download Resume"):
            self.assertContains(r, text)

    def test_contact_details_are_hidden_by_default(self):
        r = self.client.get(reverse("portfolio:home"))
        self.assertNotContains(r, "Parthvora273@gmail.com")
        self.assertNotContains(r, "9537081240")
        Profile.objects.update(show_contact_details=True)
        r = self.client.get(reverse("portfolio:home"))
        self.assertContains(r, "Parthvora273@gmail.com")

    def test_no_admin_link_on_public_site(self):
        r = self.client.get(reverse("portfolio:home"))
        self.assertNotContains(r, "/admin")

    def test_social_buttons_only_for_real_urls(self):
        r = self.client.get(reverse("portfolio:home"))
        self.assertContains(r, "https://github.com/VoraParth27")
        self.assertContains(r, "https://www.linkedin.com/in/parth-vora-861488327/")
        self.assertContains(r, "Connect on LinkedIn")
        self.assertNotContains(r, "twitter.com")
        Profile.objects.update(linkedin_url="")
        r = self.client.get(reverse("portfolio:home"))
        self.assertNotContains(r, "linkedin.com")
        self.assertNotContains(r, "Connect on LinkedIn")

    def test_profile_photo_is_shown_and_served(self):
        profile = Profile.objects.get()
        self.assertTrue(profile.avatar.name.startswith("avatars/"))
        r = self.client.get(reverse("portfolio:home"))
        self.assertContains(r, profile.avatar.url)
        # (/media/ URLs are only served by Django while DEBUG is on, so check the stored file)
        self.assertTrue(profile.avatar.storage.exists(profile.avatar.name))

    def test_hero_stats_and_roles_come_from_database(self):
        r = self.client.get(reverse("portfolio:home"))
        self.assertContains(r, 'data-roles="Full Stack Developer|AI/ML Enthusiast"')
        self.assertEqual({s["label"]: s["value"] for s in r.context["stats"]},
                         {"Projects": 2, "Technologies": 21, "Certifications": 3})

    def test_project_detail_and_404(self):
        r = self.client.get(reverse("portfolio:project_detail", args=["diabetes-prediction-system"]))
        self.assertContains(r, "Logistic Regression")
        self.assertEqual(self.client.get("/projects/nope/").status_code, 404)

    def test_unpublished_project_hidden(self):
        Project.objects.filter(slug="diabetes-prediction-system").update(is_published=False)
        self.assertNotContains(self.client.get(reverse("portfolio:home")), "Diabetes Prediction System")
        self.assertEqual(self.client.get("/projects/diabetes-prediction-system/").status_code, 404)

    def test_project_buttons_only_when_links_exist(self):
        r = self.client.get(reverse("portfolio:home"))
        self.assertNotContains(r, "Live Demo")
        Project.objects.filter(slug="food-delivery-mern-stack").update(live_url="https://example.com")
        self.assertContains(self.client.get(reverse("portfolio:home")), "Live Demo")

    def test_home_works_with_empty_database(self):
        Profile.objects.all().delete()
        self.assertEqual(self.client.get(reverse("portfolio:home")).status_code, 200)

    def test_resume_download(self):
        r = self.client.get(reverse("portfolio:resume_download"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("attachment", r["Content-Disposition"])
        self.assertTrue(b"".join(r.streaming_content).startswith(b"%PDF"))

    def test_resume_download_404_without_resume(self):
        Resume.objects.all().delete()
        self.assertEqual(self.client.get(reverse("portfolio:resume_download")).status_code, 404)
        self.assertNotContains(self.client.get(reverse("portfolio:home")), "Download Resume")


# --------------------------------------------------------------------------
class ContactFormTests(BaseTestCase):
    url = "/contact/send/"

    def payload(self, **over):
        data = {"name": "Asha Patel", "email": "asha@example.com", "subject": "Hello there",
                "message": "I would love to talk about a project.", "website": "", "ts": fresh_token()}
        data.update(over)
        return data

    def post_ajax(self, data):
        return self.client.post(self.url, data, headers={"X-Requested-With": "XMLHttpRequest"})

    def test_valid_submission_is_saved(self):
        r = self.post_ajax(self.payload())
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        msg = Contact.objects.get()
        self.assertEqual(msg.email, "asha@example.com")
        self.assertFalse(msg.is_read)

    def test_empty_submission_rejected(self):
        r = self.post_ajax(self.payload(name="", email="", subject="", message=""))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()["errors"]), {"name", "email", "subject", "message"})
        self.assertEqual(Contact.objects.count(), 0)

    def test_whitespace_only_rejected(self):
        r = self.post_ajax(self.payload(name="   ", message="          "))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Contact.objects.count(), 0)

    def test_invalid_email_rejected(self):
        r = self.post_ajax(self.payload(email="not-an-email"))
        self.assertIn("email", r.json()["errors"])

    def test_honeypot_fakes_success_but_saves_nothing(self):
        r = self.post_ajax(self.payload(website="http://spam.example"))
        self.assertTrue(r.json()["ok"])
        self.assertEqual(Contact.objects.count(), 0)

    def test_too_fast_submission_rejected(self):
        r = self.post_ajax(self.payload(ts=fresh_token(age_seconds=0)))
        self.assertEqual(r.status_code, 400)
        self.assertIn("ts", r.json()["errors"])

    def test_tampered_token_rejected(self):
        r = self.post_ajax(self.payload(ts="garbage"))
        self.assertEqual(r.status_code, 400)

    def test_too_many_links_rejected(self):
        spam = "http://a.com http://b.com http://c.com please visit"
        r = self.post_ajax(self.payload(message=spam))
        self.assertIn("message", r.json()["errors"])

    def test_duplicate_message_rejected(self):
        self.assertEqual(self.post_ajax(self.payload()).status_code, 200)
        self.assertEqual(self.post_ajax(self.payload()).status_code, 400)
        self.assertEqual(Contact.objects.count(), 1)

    def test_rate_limit_per_ip(self):
        for i in range(5):
            self.assertEqual(self.post_ajax(self.payload(message=f"Message number {i} is long enough")).status_code, 200)
        r = self.post_ajax(self.payload(message="One message too many, sorry"))
        self.assertEqual(r.status_code, 429)
        self.assertEqual(Contact.objects.count(), 5)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_csrf_is_enforced(self):
        from django.test import Client
        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post(self.url, self.payload()).status_code, 403)

    def test_non_js_success_redirects_with_message(self):
        r = self.client.post(self.url, self.payload(), follow=True)
        self.assertContains(r, "Your message has been sent")
        self.assertEqual(Contact.objects.count(), 1)

    def test_non_js_errors_rerender_page(self):
        r = self.client.post(self.url, self.payload(email="bad"))
        self.assertEqual(r.status_code, 400)
        self.assertContains(r, "Enter a valid email address", status_code=400)


# --------------------------------------------------------------------------
class AdminTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_sample_data", stdout=io.StringIO())
        User = get_user_model()
        cls.admin = User.objects.create_superuser("owner", "o@example.com", "S3cure-Test-Pass!")
        cls.staff_noperm = User.objects.create_user("staffer", password="S3cure-Test-Pass!", is_staff=True)

    def login(self):
        self.client.force_login(self.admin)

    def test_anonymous_redirected_to_login(self):
        for name in ("admin:index", "admin:portfolio_project_changelist", "admin:portfolio_contact_changelist"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302)
            self.assertIn("/login/", r["Location"])

    def test_staff_without_permission_denied(self):
        self.client.force_login(self.staff_noperm)
        self.assertEqual(self.client.get(reverse("admin:portfolio_project_changelist")).status_code, 403)

    def test_login_and_logout(self):
        r = self.client.post(reverse("admin:login"), {"username": "owner", "password": "S3cure-Test-Pass!", "next": "/admin/"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)
        self.client.post(reverse("admin:logout"))
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)

    def test_login_lockout_after_repeated_failures(self):
        for _ in range(5):
            self.client.post(reverse("admin:login"), {"username": "owner", "password": "wrong", "next": "/admin/"})
        r = self.client.post(reverse("admin:login"), {"username": "owner", "password": "S3cure-Test-Pass!", "next": "/admin/"})
        self.assertEqual(r.status_code, 429)

    def test_dashboard_statistics(self):
        Contact.objects.create(name="A B", email="a@b.com", subject="Sub", message="Long enough message")
        Contact.objects.create(name="C D", email="c@d.com", subject="Sub2", message="Long enough message", is_read=True)
        self.login()
        r = self.client.get(reverse("admin:index"))
        self.assertEqual(r.status_code, 200)
        stats = {s["label"]: s["value"] for s in r.context["stats"]}
        self.assertEqual(stats["Contact messages"], 2)
        self.assertEqual(stats["Unread messages"], 1)
        self.assertEqual(stats["Projects"], 2)
        self.assertEqual(stats["Certifications"], 3)
        self.assertEqual(stats["Skills"], Skill.objects.count())
        self.assertContains(r, "Recent contact messages")

    # ---- CRUD ----
    def test_project_crud_with_image_upload(self):
        self.login()
        add = reverse("admin:portfolio_project_add")
        r = self.client.post(add, {
            "title": "Portfolio v2", "slug": "portfolio-v2", "is_published": "on", "order": 5,
            "short_description": "Short", "description": "Long", "highlights": "One\nTwo",
            "technologies": "Django, SQLite", "github_url": "https://github.com/x/y", "live_url": "",
            "image": png_upload(),
        })
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["adminform"].form.errors)
        project = Project.objects.get(slug="portfolio-v2")
        self.assertTrue(project.image.name.startswith("projects/"))
        self.assertTrue(project.image.storage.exists(project.image.name))
        self.assertContains(self.client.get("/"), "Portfolio v2")

        change = reverse("admin:portfolio_project_change", args=[project.pk])
        r = self.client.post(change, {
            "title": "Portfolio v3", "slug": "portfolio-v2", "is_published": "on", "order": 5,
            "short_description": "Short", "description": "Long", "highlights": "",
            "technologies": "Django", "github_url": "", "live_url": "",
        })
        self.assertEqual(r.status_code, 302)
        project.refresh_from_db()
        self.assertEqual(project.title, "Portfolio v3")

        stored = (project.image.storage, project.image.name)
        r = self.client.post(reverse("admin:portfolio_project_delete", args=[project.pk]), {"post": "yes"})
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Project.objects.filter(pk=project.pk).exists())
        self.assertFalse(stored[0].exists(stored[1]))

    def test_skill_education_certification_crud(self):
        self.login()
        cat = SkillCategory.objects.first()
        r = self.client.post(reverse("admin:portfolio_skill_add"),
                             {"category": cat.pk, "name": "Rust", "proficiency": 40, "order": 9})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Skill.objects.filter(name="Rust").exists())

        r = self.client.post(reverse("admin:portfolio_skill_add"),
                             {"category": cat.pk, "name": "Rust", "proficiency": 40, "order": 9})
        self.assertEqual(r.status_code, 200)  # duplicate -> form error, not a crash

        r = self.client.post(reverse("admin:portfolio_skill_add"),
                             {"category": cat.pk, "name": "Go", "proficiency": 400, "order": 1})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Skill.objects.filter(name="Go").exists())

        r = self.client.post(reverse("admin:portfolio_education_add"), {
            "institution": "New Uni", "degree": "PhD", "period": "2030", "score_label": "", "score_value": "", "order": 0})
        self.assertEqual(r.status_code, 302)
        edu = Education.objects.get(institution="New Uni")
        self.client.post(reverse("admin:portfolio_education_delete", args=[edu.pk]), {"post": "yes"})
        self.assertFalse(Education.objects.filter(institution="New Uni").exists())

        r = self.client.post(reverse("admin:portfolio_certification_add"),
                             {"title": "AWS Basics", "issuer": "AWS", "credential_url": "", "order": 0})
        self.assertEqual(r.status_code, 302)
        cert = Certification.objects.get(title="AWS Basics")
        self.client.post(reverse("admin:portfolio_certification_change", args=[cert.pk]),
                         {"title": "AWS Cloud Basics", "issuer": "AWS", "credential_url": "", "order": 0})
        cert.refresh_from_db()
        self.assertEqual(cert.title, "AWS Cloud Basics")

    def test_profile_edit_and_single_profile(self):
        self.login()
        # The changelist jumps straight to the single profile's edit page.
        r = self.client.get(reverse("admin:portfolio_profile_changelist"))
        self.assertEqual(r.status_code, 302)
        profile = Profile.objects.get()
        data = {f: getattr(profile, f) for f in (
            "name", "title", "intro", "about_me", "career_goals", "technical_interests", "personal_intro",
            "soft_skills", "languages", "location", "email", "phone", "github_url", "linkedin_url", "twitter_url")}
        data["title"] = "Senior Full Stack Developer"
        r = self.client.post(reverse("admin:portfolio_profile_change", args=[profile.pk]), data)
        self.assertEqual(r.status_code, 302)
        profile.refresh_from_db()
        self.assertEqual(profile.title, "Senior Full Stack Developer")
        self.assertEqual(self.client.get(reverse("admin:portfolio_profile_add")).status_code, 403)

    def test_avatar_upload_validation(self):
        self.login()
        profile = Profile.objects.get()
        data = {f: getattr(profile, f) for f in (
            "name", "title", "intro", "about_me", "career_goals", "technical_interests", "personal_intro",
            "soft_skills", "languages", "location", "email", "phone", "github_url", "linkedin_url", "twitter_url")}
        url = reverse("admin:portfolio_profile_change", args=[profile.pk])
        bad = SimpleUploadedFile("evil.png", b"<?php echo 1; ?>", content_type="image/png")
        r = self.client.post(url, {**data, "avatar": bad})
        self.assertEqual(r.status_code, 200)  # rejected: not a real image
        r = self.client.post(url, {**data, "avatar": png_upload("me.png")})
        self.assertEqual(r.status_code, 302)
        profile.refresh_from_db()
        self.assertTrue(profile.avatar.name.startswith("avatars/"))
        self.assertContains(self.client.get("/"), profile.avatar.url)

    # ---- Contact management ----
    def make_messages(self):
        self.m1 = Contact.objects.create(name="Alice", email="alice@x.com", subject="Job offer", message="We would like to hire you")
        self.m2 = Contact.objects.create(name="Bob", email="bob@x.com", subject="Question", message="How did you build this site?", is_read=True)

    def test_view_message_marks_it_read(self):
        self.make_messages()
        self.login()
        r = self.client.get(reverse("admin:portfolio_contact_change", args=[self.m1.pk]))
        self.assertContains(r, "We would like to hire you")
        self.m1.refresh_from_db()
        self.assertTrue(self.m1.is_read)

    def test_mark_read_unread_actions(self):
        self.make_messages()
        self.login()
        url = reverse("admin:portfolio_contact_changelist")
        self.client.post(url, {"action": "mark_as_read", "_selected_action": [self.m1.pk]})
        self.m1.refresh_from_db()
        self.assertTrue(self.m1.is_read)
        self.client.post(url, {"action": "mark_as_unread", "_selected_action": [self.m1.pk, self.m2.pk]})
        self.assertEqual(Contact.objects.filter(is_read=False).count(), 2)

    def test_search_and_filters(self):
        self.make_messages()
        self.login()
        url = reverse("admin:portfolio_contact_changelist")
        r = self.client.get(url, {"q": "hire"})
        self.assertEqual([m.pk for m in r.context["cl"].result_list], [self.m1.pk])
        r = self.client.get(url, {"is_read__exact": "0"})
        self.assertEqual([m.pk for m in r.context["cl"].result_list], [self.m1.pk])
        r = self.client.get(url, {"is_read__exact": "1"})
        self.assertEqual([m.pk for m in r.context["cl"].result_list], [self.m2.pk])
        r = self.client.get(url, {"created_at__gte": "2000-01-01 00:00:00+00:00", "created_at__lt": "2000-02-01 00:00:00+00:00"})
        self.assertEqual(len(r.context["cl"].result_list), 0)
        r = self.client.get(url, {"created_at__gte": "2000-01-01 00:00:00+00:00"})
        self.assertEqual(len(r.context["cl"].result_list), 2)

    def test_delete_message_and_no_manual_add(self):
        self.make_messages()
        self.login()
        r = self.client.post(reverse("admin:portfolio_contact_delete", args=[self.m1.pk]), {"post": "yes"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Contact.objects.count(), 1)
        self.assertEqual(self.client.get(reverse("admin:portfolio_contact_add")).status_code, 403)

    # ---- Resume management ----
    def test_resume_upload_replace_and_download(self):
        self.login()
        old = Resume.current()
        r = self.client.post(reverse("admin:portfolio_resume_add"), {
            "title": "New CV", "is_active": "on", "file": SimpleUploadedFile("cv.pdf", PDF_BYTES + b"NEW")})
        self.assertEqual(r.status_code, 302)
        new = Resume.current()
        self.assertNotEqual(new.pk, old.pk)
        old.refresh_from_db()
        self.assertFalse(old.is_active)
        # Public download serves the NEW file
        public = self.client.get(reverse("portfolio:resume_download"))
        self.assertTrue(b"".join(public.streaming_content).endswith(b"NEW"))
        # Admin download works for staff, not for anonymous visitors
        admin_dl = reverse("admin:portfolio_resume_download", args=[new.pk])
        self.assertEqual(self.client.get(admin_dl).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(admin_dl).status_code, 302)

    def test_resume_upload_validation(self):
        self.login()
        add = reverse("admin:portfolio_resume_add")
        count = Resume.objects.count()
        # wrong extension
        r = self.client.post(add, {"title": "x", "is_active": "on", "file": SimpleUploadedFile("cv.exe", b"MZ....")})
        self.assertEqual(r.status_code, 200)
        # right extension, wrong content
        r = self.client.post(add, {"title": "x", "is_active": "on", "file": SimpleUploadedFile("cv.pdf", b"not a pdf at all")})
        self.assertEqual(r.status_code, 200)
        # too large
        big = SimpleUploadedFile("big.pdf", b"%PDF-" + b"0" * (5 * 1024 * 1024 + 10))
        r = self.client.post(add, {"title": "x", "is_active": "on", "file": big})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Resume.objects.count(), count)

    def test_resume_not_publicly_reachable_via_media_url(self):
        resume = Resume.current()
        self.assertEqual(self.client.get("/media/" + resume.file.name).status_code, 404)
