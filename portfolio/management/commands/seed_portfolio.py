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

# Project details not supplied by Anand are deliberately narrow starting points.
# Every seeded project is marked In Development and all fields remain editable in admin.
PROJECTS = [
    {
        "title": "LEMON ERP",
        "slug": "lemon-erp",
        "tagline": "An ERP system inspired by the business processes behind Microsoft Dynamics 365 F&O.",
        "description": (
            "LEMON ERP is an enterprise resource planning project that brings core business "
            "operations into one Django-powered system. It is designed around connected modules "
            "so data can move from procurement through inventory, sales, warehouse and "
            "manufacturing into finance."
        ),
        "technologies": "Python, Django, PostgreSQL, Django REST Framework, Bootstrap",
        "highlights": "Finance\nProcurement\nInventory\nSales\nWarehouse\nManufacturing",
        "status": Project.Status.IN_DEVELOPMENT,
        "motif": Project.Motif.ERP,
        "is_featured": True,
        "order": 1,
    },
    {
        "title": "LEMON CODE",
        "slug": "lemon-code",
        "tagline": "A shared workspace for developers to manage projects, tasks and reusable code.",
        "description": (
            "LEMON CODE is a developer collaboration and project management platform. It brings "
            "project planning, tasks, team collaboration and code snippets into a single focused "
            "workspace, with GitHub integration as part of the product direction."
        ),
        "technologies": "Python, Django, Django REST Framework, PostgreSQL, JavaScript",
        "highlights": "Project management\nTask tracking\nTeam collaboration\nCode snippets\nGitHub integration",
        "status": Project.Status.IN_DEVELOPMENT,
        "motif": Project.Motif.CODE,
        "is_featured": True,
        "order": 2,
    },
    {
        "title": "E-Commerce Platform",
        "slug": "e-commerce-platform",
        "tagline": "A full-stack storefront and order-management exploration.",
        "description": (
            "A full-stack e-commerce web application in development, focused on bringing product "
            "discovery, cart and order workflows into one responsive experience."
        ),
        "technologies": "Python, Django, PostgreSQL, JavaScript",
        "highlights": "Product catalogue\nShopping cart\nOrder workflow\nResponsive storefront",
        "status": Project.Status.IN_DEVELOPMENT,
        "motif": Project.Motif.CART,
        "is_featured": False,
        "order": 3,
    },
    {
        "title": "Bank Management System",
        "slug": "bank-management-system",
        "tagline": "A Python and Django application for structured banking workflows.",
        "description": (
            "A Python/Django banking application in development, focused on structured customer, "
            "account and transaction workflows."
        ),
        "technologies": "Python, Django, PostgreSQL",
        "highlights": "Customer records\nAccount management\nTransaction workflow\nSecure access",
        "status": Project.Status.IN_DEVELOPMENT,
        "motif": Project.Motif.BANK,
        "is_featured": False,
        "order": 4,
    },
    {
        "title": "Hotel Management System",
        "slug": "hotel-management-system",
        "tagline": "A reservation and hotel operations system for connected front-desk work.",
        "description": (
            "A reservation and hotel operations system in development, organising room "
            "availability, bookings and day-to-day front-desk workflows."
        ),
        "technologies": "Python, Django, PostgreSQL",
        "highlights": "Room inventory\nReservations\nGuest records\nOperations dashboard",
        "status": Project.Status.IN_DEVELOPMENT,
        "motif": Project.Motif.HOTEL,
        "is_featured": False,
        "order": 5,
    },
    {
        "title": "College Management System",
        "slug": "college-management-system",
        "tagline": "A student and academic management platform for everyday college workflows.",
        "description": (
            "A student and academic management platform in development, bringing academic "
            "records and everyday college workflows together."
        ),
        "technologies": "Python, Django, PostgreSQL",
        "highlights": "Student records\nAcademic management\nCourse and class workflows\nAdministration dashboard",
        "status": Project.Status.IN_DEVELOPMENT,
        "motif": Project.Motif.COLLEGE,
        "is_featured": False,
        "order": 6,
    },
]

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
    help = "Create starter portfolio content without overwriting existing admin edits."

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
            _, made = Project.objects.get_or_create(slug=project_data["slug"], defaults=project_data)
            created["projects"] += int(made)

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
        self.stdout.write(self.style.SUCCESS(f"Seed complete ({summary}). Existing content preserved."))
