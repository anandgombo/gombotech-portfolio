from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="project",
            name="motif",
            field=models.CharField(
                choices=[
                    ("erp", "ERP flow"),
                    ("code", "Code workspace"),
                    ("cart", "Commerce"),
                    ("bank", "Banking"),
                    ("hotel", "Hospitality"),
                    ("college", "Campus"),
                    ("tasks", "Task checklist"),
                    ("chat", "Chat assistant"),
                    ("scan", "Resume scan"),
                    ("site", "Portfolio site"),
                ],
                default="code",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="project",
            name="demo_username",
            field=models.CharField(
                blank=True,
                help_text="Public demo account username shown on the card. Leave blank when the demo needs no login.",
                max_length=60,
            ),
        ),
        migrations.AddField(
            model_name="project",
            name="demo_password",
            field=models.CharField(
                blank=True,
                help_text="Password for the public demo account. It is shown on the site, so never use a real personal password here.",
                max_length=60,
            ),
        ),
    ]
