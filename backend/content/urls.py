"""Маршруты публичного контента."""
from django.urls import path

from .views import (
    CurriculumView,
    GrammarDetailView,
    GrammarListView,
    KanaListView,
    KanjiDetailView,
    KanjiListView,
    LessonDetailView,
    LessonListView,
    PlacementAnswerView,
    PlacementPoolView,
    PlacementTestView,
    SpiritListView,
    TrainerRandomView,
    VocabListView,
)

app_name = "content"

urlpatterns = [
    path("spirits/", SpiritListView.as_view(), name="spirits"),
    path("curriculum/", CurriculumView.as_view(), name="curriculum"),
    path("lessons/", LessonListView.as_view(), name="lessons"),
    path("lessons/<slug:slug>/", LessonDetailView.as_view(), name="lesson-detail"),
    path("tests/placement/", PlacementTestView.as_view(), name="placement"),
    path("tests/placement/pool/", PlacementPoolView.as_view(), name="placement-pool"),
    path("tests/placement/answer/", PlacementAnswerView.as_view(), name="placement-answer"),
    path("trainer/random/", TrainerRandomView.as_view(), name="trainer-random"),
    path("kana/", KanaListView.as_view(), name="kana"),
    path("vocab/", VocabListView.as_view(), name="vocab"),
    path("kanji/", KanjiListView.as_view(), name="kanji"),
    path("kanji/<str:char>/", KanjiDetailView.as_view(), name="kanji-detail"),
    path("grammar/", GrammarListView.as_view(), name="grammar"),
    path("grammar/<slug:slug>/", GrammarDetailView.as_view(), name="grammar-detail"),
]
