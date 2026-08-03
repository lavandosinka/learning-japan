"""Вьюхи прогресса: приём ответов, завершение уроков, SRS, дашборд кабинета."""
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status, views
from rest_framework.response import Response

from accounts.models import KANA_TOTAL
from accounts.serializers import SpiritMiniSerializer
from content.models import Achievement, Lesson, Question, Test
from content.serializers import (
    AchievementSerializer,
    GrammarSerializer,
    KanaCharSerializer,
    KanjiDetailSerializer,
    VocabSerializer,
)

from . import services, srs
from .models import ActivityLog, LessonProgress, SrsCard
from .serializers import (
    ActivityLogSerializer,
    LessonCompleteSerializer,
    PlacementSubmitSerializer,
    SrsReviewSerializer,
    TrainerAnswerSerializer,
)

# Колода → (модель каталога, сериализатор карточки).
DECK_SERIALIZERS = {
    SrsCard.Deck.VOCAB: VocabSerializer,
    SrsCard.Deck.KANJI: KanjiDetailSerializer,
    SrsCard.Deck.KANA: KanaCharSerializer,
    SrsCard.Deck.GRAMMAR: GrammarSerializer,
}

AUTH = [permissions.IsAuthenticated]


def _profile(request):
    return request.user.profile


class PlacementSubmitView(views.APIView):
    """
    POST /api/tests/placement/submit/ — расчёт результата адаптивного теста.

    Принимает трассу ответов; уровень JLPT/CEFR, разбивку по секциям и совет
    считает сервер (клиенту правильные варианты никогда не отдавались).
    """

    permission_classes = AUTH

    def post(self, request):
        ser = PlacementSubmitSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        test = Test.objects.filter(slug="placement", is_active=True).first()
        result = services.apply_placement(
            _profile(request), ser.validated_data["answers"], test=test
        )
        spirit = result["spirit"]
        return Response({
            "jlpt_level": result["jlpt_level"],
            "cefr_level": result["cefr_level"],
            "score": result["score"],
            "total": result["total"],
            "accuracy": result["accuracy"],
            "sections": result["sections"],
            "section_labels": result["section_labels"],
            "per_level": result["per_level"],
            "advice": result["advice"],
            "start_lesson": result["start_lesson"],
            "xp_awarded": result["xp_awarded"],
            "spirit": {
                **SpiritMiniSerializer(spirit).data,
                "motto": spirit.motto, "advice": spirit.advice,
            } if spirit else None,
            "skills": result["skills"],
            "new_achievements": AchievementSerializer(result["new_achievements"], many=True).data,
        })


class SrsQueueView(views.APIView):
    """
    GET /api/srs/queue/?deck=vocab&level=N5&limit=20 — очередь повторений.

    Порядок: просроченные повторения → изучаемые → новые элементы каталога.
    """

    permission_classes = AUTH

    def get(self, request):
        deck = request.query_params.get("deck", SrsCard.Deck.VOCAB)
        if deck not in DECK_SERIALIZERS:
            return Response({"detail": "Неизвестная колода."},
                            status=status.HTTP_400_BAD_REQUEST)
        level = (request.query_params.get("level") or "").upper()
        try:
            limit = int(request.query_params.get("limit", 20))
        except (TypeError, ValueError):
            limit = 20
        limit = max(1, min(limit, 60))

        profile = _profile(request)
        ids, counts = srs.build_queue(profile, deck, level=level, limit=limit)
        model = srs.DECK_MODELS[deck]
        items = {obj.id: obj for obj in model.objects.filter(id__in=ids)}
        cards = {
            c.item_id: c
            for c in SrsCard.objects.filter(profile=profile, deck=deck, item_id__in=ids)
        }
        serializer = DECK_SERIALIZERS[deck]

        payload = []
        for item_id in ids:
            obj = items.get(item_id)
            if obj is None:
                continue
            card = cards.get(item_id)
            payload.append({
                "item": serializer(obj).data,
                "state": card.state if card else SrsCard.State.NEW,
                "interval_days": card.interval_days if card else 0,
                "repetitions": card.repetitions if card else 0,
            })
        return Response({"deck": deck, "counts": counts, "cards": payload})


class SrsReviewView(views.APIView):
    """POST /api/srs/review/ — оценка карточки (again / hard / good / easy)."""

    permission_classes = AUTH

    def post(self, request):
        ser = SrsReviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        result = services.review_card(
            _profile(request), data["deck"], data["item_id"], data["grade"]
        )
        result["new_achievements"] = AchievementSerializer(
            result["new_achievements"], many=True).data
        return Response(result)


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
        # Дневной счётчик обнуляется при смене даты (без записи в БД на чтение).
        today = timezone.localdate()
        daily_xp = p.daily_xp if p.daily_xp_date == today else 0

        next_lesson = (
            Lesson.objects.filter(is_published=True)
            .exclude(progress__profile=p, progress__status=LessonProgress.Status.COMPLETED)
            .order_by("order", "id")
            .first()
        )

        return Response({
            "xp": p.xp,
            "level": services.xp_level(p.xp),
            "streak": p.streak,
            "best_streak": p.best_streak,
            "streak_freezes": p.streak_freezes,
            "daily": {
                "xp": daily_xp,
                "goal": p.daily_goal,
                "percent": min(100, round(100 * daily_xp / p.daily_goal))
                if p.daily_goal else 0,
            },
            "kana_learned": p.kana_learned,
            "kana_total": KANA_TOTAL,
            "placement_completed": p.placement_completed,
            "jlpt_level": p.jlpt_level,
            "cefr_level": p.cefr_level,
            "spirit": SpiritMiniSerializer(p.spirit).data if p.spirit else None,
            "skills": p.skills,
            "weekly": services.weekly_activity(p),
            "srs": srs.deck_stats(p),
            "lessons": {
                "completed": completed,
                "total": Lesson.objects.filter(is_published=True).count(),
                "next": {
                    "slug": next_lesson.slug,
                    "title": next_lesson.title,
                    "kanji": next_lesson.kanji,
                    "minutes": next_lesson.minutes,
                    "accent_color": next_lesson.accent_color,
                } if next_lesson else None,
            },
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
