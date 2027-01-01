from django.shortcuts import get_object_or_404
from rest_framework import serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Education, LearningItem, Project, SkillCategory, SiteProfile
from .services import is_probeable_url, is_same_host, live_status


class SiteProfileSerializer(serializers.ModelSerializer):
    badge_count = serializers.IntegerField(source="public_badge_count", read_only=True)

    class Meta:
        model = SiteProfile
        fields = [
            "full_name", "brand_name", "headline", "hero_description", "about_text",
            "email", "location", "github_url", "linkedin_url", "microsoft_learn_url", "badge_count",
        ]


class SkillCategorySerializer(serializers.ModelSerializer):
    skills = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")

    class Meta:
        model = SkillCategory
        fields = ["name", "description", "icon", "skills"]


class ProjectSerializer(serializers.ModelSerializer):
    technology_list = serializers.ListField(read_only=True)
    highlight_list = serializers.ListField(read_only=True)
    has_links = serializers.BooleanField(read_only=True)
    has_demo_login = serializers.BooleanField(read_only=True)

    class Meta:
        model = Project
        fields = [
            "title", "slug", "tagline", "description", "technology_list", "highlight_list",
            "status", "motif", "year", "repo_url", "live_url", "screenshot", "is_featured",
            "demo_username", "demo_password", "has_demo_login", "has_links", "updated_at",
        ]


class LearningItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearningItem
        fields = ["title", "description", "status", "credential_url", "badge_image"]


class EducationSerializer(serializers.ModelSerializer):
    display_period = serializers.CharField(read_only=True)

    class Meta:
        model = Education
        fields = ["degree", "institution", "display_period", "description"]


class ProfileView(APIView):
    def get(self, request):
        return Response(SiteProfileSerializer(SiteProfile.load()).data)


class SkillCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SkillCategory.objects.filter(is_published=True).prefetch_related("skills")
    serializer_class = SkillCategorySerializer
    lookup_field = "slug"


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Project.objects.filter(is_published=True)
    serializer_class = ProjectSerializer
    lookup_field = "slug"


class ProjectStatusView(APIView):
    """Readiness of a project's live site, polled by the page to show "starting" instead of a gateway error."""

    def get(self, request, slug):
        project = get_object_or_404(Project, slug=slug, is_published=True)
        # A service cannot usefully probe itself (and a single worker would only block on it).
        if not is_probeable_url(project.live_url) or is_same_host(project.live_url, request.get_host()):
            return Response({"slug": project.slug, "state": "unknown"})
        return Response({"slug": project.slug, **live_status(project.slug, project.live_url)})


class LearningItemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LearningItem.objects.filter(is_published=True)
    serializer_class = LearningItemSerializer


class EducationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Education.objects.filter(is_published=True)
    serializer_class = EducationSerializer
