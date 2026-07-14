"""Публичные вьюхи контента (только чтение для студентов)."""
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, views
from rest_framework.response import Response

from .models import Lesson, Question, Spirit, Test
from .serializers import (
    LessonDetailSerializer,
    LessonListSerializer,
    PlacementTestSerializer,
    PublicQuestionSerializer,
    SpiritSerializer,
)

PUBLIC = [permissions.AllowAny]


class SpiritListView(generics.ListAPIView):
    """GET /api/spirits/ — справочник духов-уровней."""

    queryset = Spirit.objects.all()
    serializer_class = SpiritSerializer
    permission_classes = PUBLIC
    pagination_class = None


class LessonListView(generics.ListAPIView):
    """GET /api/lessons/ — опубликованные уроки."""

    serializer_class = LessonListSerializer
    permission_classes = PUBLIC
    pagination_class = None

    def get_queryset(self):
        return Lesson.objects.filter(is_published=True).prefetch_related("steps")


class LessonDetailView(generics.RetrieveAPIView):
    """GET /api/lessons/{slug}/ — урок со шагами."""

    serializer_class = LessonDetailSerializer
    permission_classes = PUBLIC
    lookup_field = "slug"

    def get_queryset(self):
        return Lesson.objects.filter(is_published=True).prefetch_related(
            "steps__question__options"
        )


class PlacementTestView(views.APIView):
    """GET /api/tests/placement/ — вводный тест без правильных ответов."""

    permission_classes = PUBLIC

    def get(self, request):
        test = get_object_or_404(
            Test.objects.prefetch_related("items__question__options"),
            slug="placement", is_active=True,
        )
        return Response(PlacementTestSerializer(test).data)


class TrainerRandomView(views.APIView):
    """GET /api/trainer/random/?count=10 — случайные задания тренажёра."""

    permission_classes = PUBLIC

    def get(self, request):
        try:
            count = int(request.query_params.get("count", 10))
        except (TypeError, ValueError):
            count = 10
        count = max(1, min(count, 30))
        qs = (
            Question.objects.filter(kind=Question.Kind.TRAINER, is_published=True)
            .prefetch_related("options")
            .order_by("?")[:count]
        )
        data = PublicQuestionSerializer(qs, many=True).data
        return Response({"count": len(data), "questions": data})
