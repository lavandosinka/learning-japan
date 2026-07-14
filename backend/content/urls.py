"""Маршруты публичного контента."""
from django.urls import path

from .views import (
    LessonDetailView,
    LessonListView,
    PlacementTestView,
    SpiritListView,
    TrainerRandomView,
)

app_name = "content"

urlpatterns = [
    path("spirits/", SpiritListView.as_view(), name="spirits"),
    path("lessons/", LessonListView.as_view(), name="lessons"),
    path("lessons/<slug:slug>/", LessonDetailView.as_view(), name="lesson-detail"),
    path("tests/placement/", PlacementTestView.as_view(), name="placement"),
    path("trainer/random/", TrainerRandomView.as_view(), name="trainer-random"),
]
