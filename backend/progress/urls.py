"""Маршруты прогресса (запись)."""
from django.urls import path

from .views import (
    ActivityListView,
    LessonCompleteView,
    PlacementSubmitView,
    ProfileDashboardView,
    ResetProgressView,
    SrsQueueView,
    SrsReviewView,
    TrainerAnswerView,
)

app_name = "progress"

urlpatterns = [
    path("tests/placement/submit/", PlacementSubmitView.as_view(), name="placement-submit"),
    path("lessons/<slug:slug>/complete/", LessonCompleteView.as_view(), name="lesson-complete"),
    path("trainer/answer/", TrainerAnswerView.as_view(), name="trainer-answer"),
    path("srs/queue/", SrsQueueView.as_view(), name="srs-queue"),
    path("srs/review/", SrsReviewView.as_view(), name="srs-review"),
    path("profile/", ProfileDashboardView.as_view(), name="profile"),
    path("profile/activity/", ActivityListView.as_view(), name="activity"),
    path("profile/reset/", ResetProgressView.as_view(), name="reset"),
]
