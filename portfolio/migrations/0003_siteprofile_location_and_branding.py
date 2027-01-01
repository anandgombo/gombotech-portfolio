from django.db import migrations, models

# One-time content upgrade for the already-deployed profile (the seed command only creates a
# missing profile row, so existing installs need this to pick up the new branding).
BRANDING = {
    "headline": "Full-Stack Developer | AI Engineer | Microsoft Dynamics 365 Developer",
    "hero_description": (
        "I build full-stack web applications, AI-powered tools and ERP systems with "
        "Python, Django and Microsoft technologies — from Bengaluru, India."
    ),
    "about_text": (
        "I am Anand Jaiswal, a Full-Stack Developer and AI Engineer based in Bengaluru. "
        "I build with Python and Django, work with applied AI, and study Microsoft "
        "Dynamics 365 Finance & Operations.\n\n"
        "I am a BCA graduate and an MCA student (2025–2027). I have built and deployed "
        "real products — an ERP system, a developer collaboration platform, an AI resume "
        "analyzer and an AI support chatbot — and studied ERP business processes including "
        "Finance, Supply Chain, Procurement, Inventory and Manufacturing.\n\n"
        "My goal is to build scalable business applications and contribute to real-world "
        "enterprise technology projects."
    ),
    "location": "Bengaluru, Karnataka, India",
    "seo_title": "Anand Jaiswal — Full-Stack Developer & AI Engineer | GomboTech",
    "seo_description": (
        "Portfolio of Anand Jaiswal — Full-Stack Developer, AI Engineer and Microsoft "
        "Dynamics 365 developer in Bengaluru. Python, Django, ERP and AI projects."
    ),
    # 170+ badges as stated by Anand on his Microsoft Learn profile.
    "badge_count": 170,
    "badge_count_verified": True,
}


def apply_branding(apps, schema_editor):
    SiteProfile = apps.get_model("portfolio", "SiteProfile")
    SiteProfile.objects.filter(pk=1).update(**BRANDING)


class Migration(migrations.Migration):
    dependencies = [
        ("portfolio", "0002_project_demo_login_and_motifs"),
    ]

    operations = [
        migrations.AddField(
            model_name="siteprofile",
            name="location",
            field=models.CharField(default="Bengaluru, Karnataka, India", max_length=120),
        ),
        migrations.RunPython(apply_branding, migrations.RunPython.noop),
    ]
