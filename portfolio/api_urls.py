from rest_framework.routers import DefaultRouter

from django.urls import path

from .api import (
    EducationViewSet,
    LearningItemViewSet,
    ProfileView,
    ProjectViewSet,
    SkillCategoryViewSet,
)

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")
router.register("skills", SkillCategoryViewSet, basename="skill-category")
router.register("learning", LearningItemViewSet, basename="learning")
router.register("education", EducationViewSet, basename="education")

urlpatterns = [
    path("profile/", ProfileView.as_view(), name="profile"),
] + router.urls
