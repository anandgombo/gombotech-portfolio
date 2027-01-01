from django.contrib import admin, messages
from django.utils.html import format_html

from .models import (
    ContactMessage,
    Education,
    LearningItem,
    Project,
    ResumeDocument,
    SiteProfile,
    Skill,
    SkillCategory,
)


class SingletonAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SiteProfile)
class SiteProfileAdmin(SingletonAdmin):
    fieldsets = (
        ("Identity", {"fields": ("full_name", "brand_name", "hero_kicker", "headline", "hero_description")}),
        ("About", {"fields": ("about_text",)}),
        ("Contact and social links", {"fields": ("email", "location", "github_url", "linkedin_url", "microsoft_learn_url")}),
        (
            "Microsoft Learn badge count",
            {
                "fields": ("badge_count", "badge_count_verified"),
                "description": "The number is hidden on the public site until you confirm it is accurate.",
            },
        ),
        ("Search appearance", {"fields": ("seo_title", "seo_description", "updated_at")}),
    )
    readonly_fields = ("updated_at",)


class SkillInline(admin.TabularInline):
    model = Skill
    extra = 0
    fields = ("name", "proficiency_note", "order")


@admin.register(SkillCategory)
class SkillCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "skill_count", "order", "is_published")
    list_editable = ("order", "is_published")
    list_filter = ("is_published", "icon")
    search_fields = ("name", "skills__name")
    inlines = [SkillInline]

    @admin.display(description="Skills")
    def skill_count(self, obj):
        return obj.skills.count()


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        "title", "status", "motif", "is_featured", "is_published", "order", "updated_at",
    )
    list_editable = ("status", "is_featured", "is_published", "order")
    list_filter = ("status", "motif", "is_featured", "is_published")
    search_fields = ("title", "tagline", "technologies", "description")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("screenshot_preview", "updated_at")
    fieldsets = (
        ("Project", {"fields": ("title", "slug", "tagline", "description", "year")}),
        ("Card details", {"fields": ("technologies", "highlights", "status", "motif", "screenshot", "screenshot_preview")}),
        (
            "Links",
            {
                "fields": ("repo_url", "live_url"),
                "description": "Leave any link blank when it is not public. In Development projects should not show fake links.",
            },
        ),
        ("Visibility", {"fields": ("is_featured", "is_published", "order", "updated_at")}),
    )

    @admin.display(description="Screenshot preview")
    def screenshot_preview(self, obj):
        if obj.screenshot:
            return format_html('<img src="{}" alt="Project screenshot preview" style="max-width: 360px; border-radius: 8px;">', obj.screenshot.url)
        return "No screenshot uploaded — a branded motif is used on the site."


@admin.register(LearningItem)
class LearningItemAdmin(SingletonAdmin):
    list_display = ("title", "status", "credential_url", "badge_preview", "order", "is_published")
    list_editable = ("status", "order", "is_published")
    list_filter = ("status", "is_published")
    search_fields = ("title", "description")
    readonly_fields = ("badge_preview",)
    fieldsets = (
        ("Learning / credential", {"fields": ("title", "description", "status")}),
        ("Proof", {"fields": ("credential_url", "badge_image", "badge_preview")}),
        ("Visibility", {"fields": ("order", "is_published")}),
    )

    def has_add_permission(self, request):
        return True

    def has_delete_permission(self, request, obj=None):
        return True

    @admin.display(description="Badge preview")
    def badge_preview(self, obj):
        if obj and obj.badge_image:
            return format_html('<img src="{}" alt="Badge preview" style="max-width: 160px; border-radius: 8px;">', obj.badge_image.url)
        return "No badge uploaded."


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("degree", "institution", "display_period", "order", "is_published")
    list_editable = ("order", "is_published")
    list_filter = ("is_published",)
    search_fields = ("degree", "institution", "description")


@admin.register(ResumeDocument)
class ResumeDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "version_label", "updated_on", "is_active", "uploaded_at")
    list_filter = ("is_active",)
    readonly_fields = ("uploaded_at", "resume_links")
    fieldsets = (
        ("Resume PDF", {"fields": ("title", "file", "version_label", "updated_on", "is_active")}),
        ("On the website", {"fields": ("uploaded_at", "resume_links")}),
    )
    actions = ["make_active"]

    @admin.display(description="Public links")
    def resume_links(self, obj):
        if not obj or not obj.pk:
            return "Save the resume to see its public links."
        return format_html('<a href="{}" target="_blank" rel="noopener">Preview</a> · <a href="{}">Download</a>', obj.preview_url, obj.download_url)

    @admin.action(description="Make selected resume active")
    def make_active(self, request, queryset):
        resume = queryset.first()
        if not resume:
            return
        resume.is_active = True
        resume.save()
        self.message_user(request, f"“{resume.title}” is now the active resume.", messages.SUCCESS)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "created_at", "email_status", "is_read")
    list_editable = ("is_read",)
    list_filter = ("is_read", "email_status", "created_at")
    search_fields = ("name", "email", "subject", "message")
    readonly_fields = ("name", "email", "subject", "message", "created_at", "email_status")
    fields = ("name", "email", "subject", "message", "email_status", "created_at", "is_read")
    actions = ["mark_read", "mark_unread"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Mark selected messages as read")
    def mark_read(self, request, queryset):
        queryset.update(is_read=True)

    @admin.action(description="Mark selected messages as unread")
    def mark_unread(self, request, queryset):
        queryset.update(is_read=False)


admin.site.site_header = "GomboTech Studio"
admin.site.site_title = "GomboTech Studio"
admin.site.index_title = "Portfolio content"
