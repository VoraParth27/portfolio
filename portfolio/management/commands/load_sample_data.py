"""
Fill the database with the details from Parth Vora's resume.

    python manage.py load_sample_data
    python manage.py load_sample_data --resume path/to/resume.pdf

SAFE TO RE-RUN: it only creates records that do not exist yet. It never updates,
overwrites or deletes anything you have already entered.
"""
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from portfolio.models import (
    Certification,
    Education,
    Profile,
    Project,
    Resume,
    Skill,
    SkillCategory,
)

PROFILE = dict(
    name="Parth Vora",
    title="Full Stack Developer | AI/ML Enthusiast",
    intro=(
        "Enthusiastic IT student with excellent knowledge of programming languages and modern "
        "development technologies. Skilled in designing and building reliable software solutions "
        "using C++, Python, and web technologies while maintaining clean and optimized code."
    ),
    about_me=(
        "I am an IT student who enjoys turning ideas into reliable, well-structured software. "
        "I work with C++, Python and modern web technologies, and I care about writing clean, "
        "optimized code.\n\n"
        "I am currently pursuing a Master of Science in Information and Technology at Charotar "
        "University of Science and Technology, Changa (July 2025 - May 2027), after completing my "
        "Bachelor of Science in Information and Technology at Silver Oak University, Ahmedabad "
        "with a CGPA of 8.50."
    ),
    career_goals=(
        "To grow as a full-stack developer and AI/ML practitioner by building reliable, clean and "
        "optimized software, and by continuing to learn new technologies."
    ),
    technical_interests=(
        "Full-stack web development (MERN stack)\n"
        "Machine Learning with Python\n"
        "Deep Learning & Neural Networks\n"
        "Blockchain and its applications\n"
        "REST APIs and database design"
    ),
    personal_intro=(
        "I communicate clearly, enjoy solving problems and work well in a team. "
        "I adapt quickly to new technologies."
    ),
    soft_skills=(
        "Strong communication skills\n"
        "Effective problem-solving ability\n"
        "Good teamwork and collaboration\n"
        "Quick adaptability to new technologies"
    ),
    languages="English\nHindi\nGujarati",
    location="Junagadh, Gujarat",
    email="Parthvora273@gmail.com",
    phone="+91 9537081240",
    show_contact_details=False,   # kept private; visitors use the contact form
    github_url="https://github.com/VoraParth27",
    linkedin_url="https://www.linkedin.com/in/parth-vora-861488327/",
)

# category -> (icon, order, [(skill, level)])
# NOTE: the skill names come from the resume. The percentage levels are only starting
# estimates for the progress bars - adjust them in the admin to match your real level.
SKILLS = {
    "Languages": ("bi-code-slash", 1, [
        ("Python", 85), ("C", 70), ("C++", 75), ("JavaScript", 75), (".NET", 50)]),
    "Web Technologies": ("bi-globe2", 2, [
        ("HTML", 90), ("CSS", 85), ("React.js", 75), ("Node.js", 75), ("Express.js", 75)]),
    "Databases": ("bi-database", 3, [("MongoDB", 75), ("MySQL", 75)]),
    "Frameworks & Libraries": ("bi-layers", 4, [("Django", 70), ("Bootstrap", 85), ("Flutter", 55)]),
    "Data Science & ML": ("bi-graph-up-arrow", 5, [
        ("Machine Learning", 70), ("Pandas", 75), ("NumPy", 75), ("Scikit-learn", 70)]),
    "Tools": ("bi-tools", 6, [("GitHub", 80), ("VS Code", 85)]),
}

EDUCATION = [
    dict(institution="Charotar University of Science and Technology, Changa",
         degree="Master of Science in Information and Technology",
         period="July 2025 – May 2027", score_label="CGPA (SEM-1)", score_value="7.28",
         is_current=True, order=1),
    dict(institution="Silver Oak University, Ahmedabad",
         degree="Bachelor of Science in Information and Technology",
         period="June 2022 – April 2025", score_label="CGPA", score_value="8.50", order=2),
    dict(institution="Sorath International School, Junagadh",
         degree="Higher Secondary School Certificate",
         period="April 2022", score_label="Percentage", score_value="45.75", order=3),
    dict(institution="Vishwagram Vidhyapith, Junagadh",
         degree="Secondary School Certificate",
         period="April 2020", score_label="Percentage", score_value="66.33", order=4),
]

CERTIFICATIONS = [
    dict(title="Blockchain And Its Application", issuer="NPTEL", order=1),
    dict(title="Machine Learning with Python", issuer="Coursera", order=2),
    dict(title="Introduction to Deep Learning & Neural Networks", issuer="", order=3),
]

PROJECTS = [
    dict(
        title="Food Delivery Application – MERN Stack",
        slug="food-delivery-mern-stack",
        short_description=(
            "Full-stack online food ordering application with Google Login, JWT authentication, "
            "Stripe payments and an admin dashboard."
        ),
        description=(
            "A full-stack online food ordering application built with the MERN stack. "
            "Customers can sign in securely and pay online, while administrators manage users, "
            "menu items and orders from a dedicated dashboard."
        ),
        highlights=(
            "Developed a full-stack online food ordering application using the MERN stack.\n"
            "Implemented secure authentication with Google Login and JWT.\n"
            "Integrated Stripe payment gateway for online payments.\n"
            "Built admin dashboard for managing users, menu items, and orders.\n"
            "Designed responsive user interface using React.js and Tailwind CSS.\n"
            "Developed REST APIs and managed database operations using Node.js, Express.js, and MongoDB."
        ),
        technologies="React.js, Node.js, Express.js, MongoDB, Tailwind CSS, JWT, Stripe",
        order=1,
    ),
    dict(
        title="Diabetes Prediction System – Machine Learning",
        slug="diabetes-prediction-system",
        short_description=(
            "Machine Learning system that predicts diabetes risk from patient health parameters "
            "using Logistic Regression and Random Forest."
        ),
        description=(
            "A Machine Learning-based Diabetes Prediction System built with Python. It predicts "
            "diabetes risk from patient health parameters and presents the result in a simple "
            "user interface."
        ),
        highlights=(
            "Developed a Machine Learning-based Diabetes Prediction System using Python.\n"
            "Implemented data preprocessing and feature selection techniques.\n"
            "Trained and tested ML models such as Logistic Regression and Random Forest.\n"
            "Predicted diabetes risk based on patient health parameters.\n"
            "Used Pandas, NumPy, and Scikit-learn for data analysis and model development.\n"
            "Designed a simple user interface for prediction results."
        ),
        technologies="Python, Pandas, NumPy, Scikit-learn, Logistic Regression, Random Forest",
        order=2,
    ),
]


class Command(BaseCommand):
    help = "Create the portfolio content from the resume (never overwrites existing data)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--resume",
            help="Path to your resume file (PDF/DOC/DOCX). Defaults to sample_data/Parth_Vora_Resume.pdf.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        created = {"profile": 0, "categories": 0, "skills": 0, "education": 0,
                   "certifications": 0, "projects": 0, "resume": 0, "avatar": 0}

        # Profile (only if none exists)
        if not Profile.objects.exists():
            Profile.objects.create(**PROFILE)
            created["profile"] += 1

        # Fill in ONLY the blanks of an existing profile (LinkedIn link and photo);
        # anything you already entered is kept as it is.
        profile = Profile.objects.first()
        if not profile.linkedin_url:
            profile.linkedin_url = PROFILE["linkedin_url"]
            profile.save(update_fields=["linkedin_url", "updated_at"])
        photo = Path(settings.BASE_DIR) / "sample_data" / "profile.jpg"
        if not profile.avatar and photo.is_file():
            with photo.open("rb") as handle:
                profile.avatar.save(photo.name, File(handle), save=False)
            profile.save(update_fields=["avatar", "updated_at"])
            created["avatar"] += 1

        # Skills
        for cat_name, (icon, order, skills) in SKILLS.items():
            category, was_new = SkillCategory.objects.get_or_create(
                name=cat_name, defaults={"icon": icon, "order": order})
            created["categories"] += was_new
            for position, (skill_name, level) in enumerate(skills, start=1):
                _, was_new = Skill.objects.get_or_create(
                    category=category, name=skill_name,
                    defaults={"proficiency": level, "order": position})
                created["skills"] += was_new

        # Education
        for item in EDUCATION:
            _, was_new = Education.objects.get_or_create(
                institution=item["institution"], degree=item["degree"],
                defaults={k: v for k, v in item.items() if k not in ("institution", "degree")})
            created["education"] += was_new

        # Certifications
        for item in CERTIFICATIONS:
            _, was_new = Certification.objects.get_or_create(
                title=item["title"], defaults={k: v for k, v in item.items() if k != "title"})
            created["certifications"] += was_new

        # Projects
        for item in PROJECTS:
            if Project.objects.filter(slug=item["slug"]).exists():
                continue
            _, was_new = Project.objects.get_or_create(
                title=item["title"], defaults={k: v for k, v in item.items() if k != "title"})
            created["projects"] += was_new

        # Resume (only if none has been uploaded yet)
        if not Resume.objects.exists():
            path = Path(options["resume"]) if options.get("resume") else \
                Path(settings.BASE_DIR) / "sample_data" / "Parth_Vora_Resume.pdf"
            if path.is_file():
                with path.open("rb") as handle:
                    resume = Resume(title="Parth Vora - Resume", is_active=True)
                    resume.file.save(path.name, File(handle), save=False)
                    resume.full_clean()
                    resume.save()
                created["resume"] += 1
            elif options.get("resume"):
                self.stderr.write(self.style.WARNING(f"Resume file not found: {path}"))

        self.stdout.write(self.style.SUCCESS("Sample data loaded. Newly created records:"))
        for name, count in created.items():
            self.stdout.write(f"  {name}: {int(count)}")
        self.stdout.write("Existing records were left untouched.")
