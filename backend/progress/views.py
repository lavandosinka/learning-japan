"""Вьюхи прогресса: приём ответов, завершение уроков, дашборд кабинета."""
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status, views
from rest_framework.response import Response

from accounts.models import KANA_TOTAL
from accounts.serializers import SpiritMiniSerializer
from content.models import Achievement, Lesson, Question, Test
from content.serializers import AchievementSerializer

from . import services
from .models import ActivityLog, LessonProgress
from .serializers import (
    ActivityLogSerializer,
    LessonCompleteSerializer,
    PlacementSubmitSerializer,
    TrainerAnswerSerializer,
)

AUTH = [permissions.IsAuthenticated]


def _profile(request):
    return request.user.profile


class PlacementSubmitView(views.APIView):
    """POST /api/tests/placement/submit/ — расчёт результата теста."""

    permission_classes = AUTH

    def post(self, request):
        ser = PlacementSubmitSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        test = get_object_or_404(Test, slug="placement", is_active=True)
        result = services.apply_placement(_profile(request), test, ser.validated_data["answers"])
        spirit = result["spirit"]
        return Response({
            "score": result["score"],
            "total": result["total"],
            "xp_awarded": result["xp_awarded"],
            "spirit": {
                **SpiritMiniSerializer(spirit).data,
                "motto": spirit.motto, "advice": spirit.advice,
            } if spirit else None,
            "skills": result["skills"],
            "new_achievements": AchievementSerializer(result["new_achievements"], many=True).data,
        })


class LessonCompleteView(views.APIView):
    """POST /api/lessons/{slug}/complete/ — завершение урока."""

    permission_classes = AUTH

    def post(self, request, slug):
        lesson = get_object_or_404(Lesson, slug=slug, is_published=True)
        ser = LessonCompleteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        result = services.complete_lesson(
            _profile(request), lesson, ser.validated_data["mistakes"]
        )
        result["new_achievements"] = AchievementSerializer(
            result["new_achievements"], many=True).data
        return Response(result)


class TrainerAnswerView(views.APIView):
    """POST /api/trainer/answer/ — проверка ответа тренажёра."""

    permission_classes = AUTH

    def post(self, request):
        ser = TrainerAnswerSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        question = get_object_or_404(
            Question, pk=ser.validated_data["question_id"], is_published=True
        )
        result = services.answer_trainer(
            _profile(request), question, ser.validated_data["option_id"]
        )
        result["new_achievements"] = AchievementSerializer(
            result["new_achievements"], many=True).data
        return Response(result)


class ProfileDashboardView(views.APIView):
    """GET /api/profile/ — агрегаты для графиков кабинета."""

    permission_classes = AUTH

    def get(self, request):
        p = _profile(request)
        completed = p.lesson_progress.filter(
            status=LessonProgress.Status.COMPLETED
        ).count()
        # Достижения: каталог + отметка «получено».
        earned = dict(p.achievements.values_list("achievement__code", "earned_at"))
        achievements = []
        for a in Achievement.objects.filter(is_active=True):
            achievements.append({
                **AchievementSerializer(a).data,
                "earned": a.code in earned,
                "earned_at": earned.get(a.code),
            })
        return Response({
            "xp": p.xp,
            "streak": p.streak,
            "kana_learned": p.kana_learned,
            "kana_total": KANA_TOTAL,
            "placement_completed": p.placement_completed,
            "spirit": SpiritMiniSerializer(p.spirit).data if p.spirit else None,
            "skills": p.skills,
            "weekly": services.weekly_activity(p),
            "lessons": {"completed": completed, "total": Lesson.objects.filter(
                is_published=True).count()},
            "overall_percent": p.overall_percent,
            "achievements": achievements,
            "achievements_earned": len(earned),
            "achievements_total": Achievement.objects.filter(is_active=True).count(),
        })


class ActivityListView(generics.ListAPIView):
    """GET /api/profile/activity/ — лента активности (пагинация)."""

    serializer_class = ActivityLogSerializer
    permission_classes = AUTH

    def get_queryset(self):
        return ActivityLog.objects.filter(profile=_profile(self.request))


class ResetProgressView(views.APIView):
    """POST /api/profile/reset/ — сброс прогресса."""

    permission_classes = AUTH

    def post(self, request):
        p = _profile(request)
        services.reset_progress(p)
        return Response({
            "detail": "Прогресс сброшен",
            "profile": {
                "xp": p.xp, "streak": p.streak, "kana_learned": p.kana_learned,
                "placement_completed": p.placement_completed, "skills": p.skills,
            },
        }, status=status.HTTP_200_OK)
