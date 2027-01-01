from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from portfolio.models import (
    Education,
    LearningItem,
    Project,
    ResumeDocument,
    SiteProfile,
    Skill,
    SkillCategory,
)
from portfolio.resume_builder import build_resume_pdf

SKILLS = [
    {
        "name": "Programming",
        "icon": "code",
        "description": "Core languages for application logic, data work and interactive interfaces.",
        "skills": [
            ("Python", "Primary language for backend development, automation and Django applications."),
            ("SQL", "Querying, shaping and maintaining relational data."),
            ("JavaScript", "Adding interaction and progressive enhancements to web interfaces."),
        ],
    },
    {
        "name": "Backend",
        "icon": "server",
        "description": "Server-side architecture and APIs for data-driven business applications.",
        "skills": [
            ("Django", "Building secure, database-backed web applications with reusable apps and templates."),
            ("Django REST Framework", "Designing REST APIs and serializers for modular application backends."),
        ],
    },
    {
        "name": "Frontend",
        "icon": "layout",
        "description": "Accessible, responsive interfaces that stay clear and fast.",
        "skills": [
            ("HTML5", "Semantic structure built for accessibility and search."),
            ("CSS3", "Responsive layouts, design systems and subtle motion."),
            ("Bootstrap 5", "Rapid, consistent responsive components with custom styling."),
        ],
    },
    {
        "name": "Database",
        "icon": "database",
        "description": "Relational modelling and reliable data storage for enterprise workflows.",
        "skills": [
            ("PostgreSQL", "Relational schema design and queries for Django applications."),
            ("MySQL", "Working with relational databases and SQL-backed applications."),
            ("SQL Server", "Relational data concepts relevant to Microsoft enterprise systems."),
        ],
    },
    {
        "name": "Microsoft ERP",
        "icon": "cloud",
        "description": "Business process foundations and Dynamics 365 Finance & Operations.",
        "skills": [
            ("Dynamics 365 Finance & Operations", "Studying core ERP architecture and end-to-end business processes."),
            ("Finance Fundamentals", "Understanding ledgers, accounting structures and financial workflows."),
            ("Supply Chain Management", "Learning planning, sourcing and fulfilment processes."),
            ("Procurement", "Exploring sourcing, purchase orders and vendor workflows."),
            ("Inventory Management", "Learning stock, warehouse and item movement concepts."),
            ("Lifecycle Services", "Understanding deployment, environment and ALM fundamentals."),
            ("X++ Fundamentals", "Building foundational knowledge of Dynamics 365 development."),
        ],
    },
    {
        "name": "Tools",
        "icon": "tools",
        "description": "A practical workflow for version control, API testing and development.",
        "skills": [
            ("Git", "Tracking changes and working confidently with branches."),
            ("GitHub", "Collaborating through repositories, issues and pull requests."),
            ("Visual Studio", "Working with Microsoft development and debugging tools."),
            ("Postman", "Testing and documenting HTTP APIs."),
            ("VS Code", "Day-to-day editing, debugging and terminal workflow."),
        ],
    },
]

# Project content is synced from code on every seed run, so a deploy always shows
# the current live deployments together with their public demo logins.
# Demo accounts are throwaway logins created by each project's own seed data.
PROJECTS = [
    {
        "title": "LEMON CODE",
        "slug": "lemon-code",
        "tagline": "A shared workspace for developers to plan projects, track tasks and collaborate in one place.",
        "description": (
            "LEMON CODE is a developer collaboration and project-management SaaS. Boards, "
            "sprints, team roles, GitHub OAuth sign-in, an AI assistant and email flows live "
            "in one workspace, with account signup and login out of the box."
        ),
        "technologies": "Python, Django, Django REST Framework, PostgreSQL, Celery, Redis, JavaScript",
        "highlights": (
            "Kanban boards and sprints\n"
            "Task tracking and assignment\n"
            "GitHub OAuth sign-in\n"
            "AI assistant\n"
            "Team roles and permissions\n"
            "Email notifications"
        ),
        "status": Project.Status.LIVE,
        "motif": Project.Motif.CODE,
        "is_featured": True,
        "order": 1,
        "repo_url": "https://github.com/anandgombo/lemon-code",
        "live_url": "https://lemon-code.onrender.com",
        "demo_username": "admin",
        "demo_password": "Lemon-Demo-KMSJPEAf",
    },
    {
        "title": "LEMON ERP",
        "slug": "lemon-erp",
        "tagline": "An ERP system inspired by the business processes behind Microsoft Dynamics 365 F&O.",
        "description": (
            "LEMON ERP is an enterprise resource planning system that connects procurement, "
            "inventory, warehouse, sales, manufacturing and finance in one Django-powered "
            "product, so documents flow from one module into the next."
        ),
        "technologies": "Python, Django, Django REST Framework, PostgreSQL, Bootstrap 5, Chart.js",
        "highlights": (
            "Finance and posted journals\n"
            "Procurement and purchase orders\n"
            "Inventory transfers and warehouse reservations\n"
            "Sales orders and invoicing\n"
            "Manufacturing: BOM and production orders\n"
            "Approval workflow"
        ),
        "status": Project.Status.LIVE,
        "motif": Project.Motif.ERP,
        "is_featured": True,
        "order": 2,
        "repo_url": "https://github.com/anandgombo/lemon-erp",
        "live_url": "https://lemon-erp-v2.onrender.com",
        "demo_username": "admin",
        "demo_password": "LemonERP@2026",
    },
    {
        "title": "TodoFlow",
        "slug": "todoflow",
        "tagline": "A Django TODO app with per-user task lists, filters and a live dashboard.",
        "description": (
            "TodoFlow is a TODO application with registration and login, per-user task CRUD "
            "and a dashboard that totals pending and completed work. The hosted demo runs on "
            "SQLite; PostgreSQL-ready settings are included in the project."
        ),
        "technologies": "Python, Django, SQLite, PostgreSQL, Bootstrap 5, WhiteNoise",
        "highlights": (
            "User registration and login\n"
            "Per-user task lists\n"
            "Create, edit, complete and delete tasks\n"
            "Dashboard totals and filters\n"
            "Django admin"
        ),
        "status": Project.Status.LIVE,
        "motif": Project.Motif.TASKS,
        "is_featured": False,
        "order": 3,
        "repo_url": "https://github.com/anandgombo/deployeemnet",
        "live_url": "https://todoflow-3gy8.onrender.com",
        "demo_username": "demo",
        "demo_password": "TodoFlow@2026",
    },
    {
        "title": "AI Resume Analyzer",
        "slug": "ai-resume-analyzer",
        "tagline": "Upload a PDF or DOCX resume and get detected skills with a weighted 0-100 score.",
        "description": (
            "AI Resume Analyzer reads a resume, extracts its text, detects skills and returns "
            "a weighted 0-100 score. A Django front end calls a FastAPI analysis service that "
            "does the extraction and scoring."
        ),
        "technologies": "Python, Django, FastAPI, pdfminer.six, python-docx",
        "highlights": (
            "PDF and DOCX upload\n"
            "Text extraction\n"
            "Skill detection\n"
            "Weighted 0-100 score\n"
            "FastAPI analysis service"
        ),
        "status": Project.Status.LIVE,
        "motif": Project.Motif.SCAN,
        "is_featured": False,
        "order": 4,
        "repo_url": "https://github.com/anandgombo/AI-Resume-Analyzer",
        "live_url": "https://resume-analyzer-x8wz.onrender.com",
        "demo_username": "",
        "demo_password": "",
    },
    {
        "title": "AI Customer Support Chatbot",
        "slug": "ai-customer-support-chatbot",
        "tagline": "A support chatbot that answers from a FAQ knowledge base and falls back to an LLM.",
        "description": (
            "A customer-support chatbot: questions are matched against a FAQ knowledge base "
            "with sentence-transformer embeddings and scored by confidence, so common questions "
            "get an answer right away and anything else falls back to a language model. A "
            "Django front end talks to a FastAPI service."
        ),
        "technologies": "Python, Django REST Framework, FastAPI, sentence-transformers, OpenAI",
        "highlights": (
            "FAQ knowledge base\n"
            "Semantic similarity matching\n"
            "Confidence score per answer\n"
            "LLM fallback\n"
            "Live chat interface"
        ),
        "status": Project.Status.LIVE,
        "motif": Project.Motif.CHAT,
        "is_featured": False,
        "order": 5,
        "repo_url": "https://github.com/anandgombo/AI-Customer-Support-Chatbot-project",
        "live_url": "https://chatbot-z3rd.onrender.com",
        "demo_username": "",
        "demo_password": "",
    },
    {
        "title": "GomboTech Portfolio",
        "slug": "gombotech-portfolio",
        "tagline": "This site: a Django portfolio with a read-only REST API and admin-managed content.",
        "description": (
            "The portfolio you are reading now. Profile, skills, projects, learning items and "
            "the resume PDF are managed in Django admin, exposed through a read-only REST API "
            "and rendered server-side with an accessible, responsive design."
        ),
        "technologies": "Python, Django, Django REST Framework, PostgreSQL, WhiteNoise",
        "highlights": (
            "Admin-managed content\n"
            "Read-only REST API\n"
            "Resume PDF download\n"
            "SEO metadata\n"
            "Accessible responsive design"
        ),
        "status": Project.Status.LIVE,
        "motif": Project.Motif.SITE,
        "is_featured": False,
        "order": 6,
        "repo_url": "https://github.com/anandgombo/gombotech-portfolio",
        "live_url": "https://gombotech-portfolio.onrender.com",
        "demo_username": "",
        "demo_password": "",
    },
]

# Starter placeholder projects that were seeded before the live deployments existed.
LEGACY_PROJECT_SLUGS = (
    "e-commerce-platform",
    "bank-management-system",
    "hotel-management-system",
    "college-management-system",
)

LEARNING_ITEMS = [
    ("Dynamics 365 Finance & Operations", "Building a practical understanding of ERP processes, finance structures and configured business flows."),
    ("Dynamics 365 Supply Chain Management", "Exploring procurement, inventory, planning and fulfilment across the supply chain."),
    ("Microsoft Power Platform", "Learning how low-code apps, automation and analytics connect with business data."),
    ("Azure & AI", "Developing cloud and AI fundamentals to complement enterprise application work."),
]

EDUCATION = [
    {
        "degree": "Master of Computer Applications (MCA)",
        "institution": "SAGE University / Sanjeev Agarwal Global Educational University",
        "period_label": "2025 – 2027",
        "status_label": "In progress",
        "description": "Building advanced foundations in software development, systems and enterprise applications.",
        "order": 1,
    },
    {
        "degree": "Bachelor of Computer Applications (BCA)",
        "institution": "",
        "period_label": "",
        "status_label": "Completed",
        "description": "Undergraduate foundation in computer applications and programming.",
        "order": 2,
    },
]


class Command(BaseCommand):
    help = (
        "Create starter portfolio content. Projects are synced from code; "
        "all other existing admin edits are preserved."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--refresh-resume",
            action="store_true",
            help="Replace the active resume with a freshly generated baseline PDF.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        created = {"profile": 0, "skills": 0, "projects": 0, "learning": 0, "education": 0, "resume": 0}

        _, made = SiteProfile.objects.get_or_create(
            pk=1,
            defaults={
                "full_name": "Anand Jaiswal",
                "brand_name": "GomboTech",
                "hero_kicker": "Hello, I'm",
                "headline": "Python Django Developer | Microsoft Dynamics 365 F&O | ERP Developer",
                "hero_description": "I build business applications, enterprise solutions and practical software projects using Python, Django and Microsoft technologies.",
                "about_text": (
                    "I am a BCA graduate and MCA student passionate about Python development, "
                    "enterprise resource planning and Microsoft Dynamics 365 Finance & Operations.\n\n"
                    "I have developed practical software projects and studied ERP business processes "
                    "including Finance, Supply Chain Management, Procurement, Inventory and Manufacturing.\n\n"
                    "My goal is to build scalable business applications and contribute to real-world "
                    "enterprise technology projects."
                ),
                "email": "anandjais7530@gmail.com",
                "github_url": "https://github.com/anandgombo",
                "linkedin_url": "https://www.linkedin.com/in/anand-jaiswal-a79aa6338/",
                "microsoft_learn_url": "https://learn.microsoft.com/en-us/users/anandjaiswal-7283/",
                "badge_count": 170,
                "badge_count_verified": False,
            },
        )
        created["profile"] += int(made)

        for category_index, category_data in enumerate(SKILLS, start=1):
            category, made = SkillCategory.objects.get_or_create(
                name=category_data["name"],
                defaults={
                    "description": category_data["description"],
                    "icon": category_data["icon"],
                    "order": category_index,
                },
            )
            created["skills"] += int(made)
            for skill_index, (name, note) in enumerate(category_data["skills"], start=1):
                _, made = Skill.objects.get_or_create(
                    category=category,
                    name=name,
                    defaults={"proficiency_note": note, "order": skill_index},
                )
                created["skills"] += int(made)

        for project_data in PROJECTS:
            _, made = Project.objects.update_or_create(
                slug=project_data["slug"], defaults=project_data
            )
            created["projects"] += int(made)
        Project.objects.filter(slug__in=LEGACY_PROJECT_SLUGS).update(is_published=False)

        for index, (title, description) in enumerate(LEARNING_ITEMS, start=1):
            _, made = LearningItem.objects.get_or_create(
                title=title,
                defaults={
                    "description": description,
                    "status": LearningItem.Status.LEARNING,
                    "order": index,
                },
            )
            created["learning"] += int(made)

        for education_data in EDUCATION:
            _, made = Education.objects.get_or_create(
                degree=education_data["degree"], defaults=education_data
            )
            created["education"] += int(made)

        has_active = ResumeDocument.objects.filter(is_active=True).exists()
        if not has_active or options["refresh_resume"]:
            baseline = Path(__file__).resolve().parents[2] / "documents" / "Anand_Jaiswal_Resume.pdf"
            pdf = baseline.read_bytes() if baseline.exists() else build_resume_pdf()
            resume = ResumeDocument(
                title="Anand Jaiswal — Resume",
                version_label="Baseline",
                updated_on=timezone.localdate(),
                is_active=True,
            )
            resume.file.save("Anand_Jaiswal_Resume.pdf", ContentFile(pdf), save=False)
            resume.save()
            created["resume"] += 1

        summary = ", ".join(f"{key}: {value}" for key, value in created.items())
        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete ({summary}). Projects synced from code; other existing content preserved."
            )
        )
