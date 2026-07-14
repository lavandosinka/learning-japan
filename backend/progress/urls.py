"""Маршруты прогресса (запись)."""
from django.urls import path

from .views import (
    ActivityListView,
    LessonCompleteView,
    PlacementSubmitView,
    ProfileDashboardView,
    ResetProgressView,
    TrainerAnswerView,
)

app_name = "progress"

urlpatterns = [
    path("tests/placement/submit/", PlacementSubmitView.as_view(), name="placement-submit"),
    path("lessons/<slug:slug>/complete/", LessonCompleteView.as_view(), name="lesson-complete"),
    path("trainer/answer/", TrainerAnswerView.as_view(), name="trainer-answer"),
    path("profile/", ProfileDashboardView.as_view(), name="profile"),
    path("profile/activity/", ActivityListView.as_view(), name="activity"),
    path("profile/reset/", ResetProgressView.as_view(), name="reset"),
]
