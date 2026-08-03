"""Публичные вьюхи контента (только чтение для студентов)."""
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, views
from rest_framework import status as drf_status
from rest_framework.response import Response

from .models import (
    JLPT,
    JLPT_ORDER,
    PHASE_ORDER,
    GrammarPoint,
    KanaChar,
    KanjiEntry,
    Lesson,
    Phase,
    Question,
    Spirit,
    Test,
    VocabEntry,
)
from .serializers import (
    GrammarSerializer,
    KanaCharSerializer,
    KanjiDetailSerializer,
    KanjiListSerializer,
    LessonDetailSerializer,
    LessonListSerializer,
    PlacementTestSerializer,
    PublicQuestionSerializer,
    SpiritSerializer,
    VocabSerializer,
)

PUBLIC = [permissions.AllowAny]


def _level_param(request):
    """Валидный код уровня из ?level= или пустая строка."""
    level = (request.query_params.get("level") or "").upper()
    return level if level in JLPT.values else ""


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


class CurriculumView(views.APIView):
    """
    GET /api/curriculum/ — учебный план, сгруппированный по фазам и блокам.
    Порядок фаз задан PHASE_ORDER: азбуки → N5 → N4 → N3 → N2 → N1.
    """

    permission_classes = PUBLIC

    def get(self, request):
        lessons = (
            Lesson.objects.filter(is_published=True)
            .prefetch_related("steps")
            .order_by("order", "id")
        )
        data = LessonListSerializer(lessons, many=True).data
        by_phase = {p: [] for p in PHASE_ORDER}
        for item in data:
            by_phase.setdefault(item["phase"], []).append(item)

        phases = []
        for phase in PHASE_ORDER:
            items = by_phase.get(phase, [])
            units, seen = [], {}
            for item in items:
                key = item["unit"] or "—"
                if key not in seen:
                    seen[key] = {"title": key, "lessons": []}
                    units.append(seen[key])
                seen[key]["lessons"].append(item)
            phases.append({
                "code": phase,
                "label": Phase(phase).label,
                "lessons_count": len(items),
                "units": units,
            })

        return Response({
            "phases": phases,
            "levels": [{"code": l, "label": JLPT(l).label} for l in JLPT_ORDER],
            "total_lessons": len(data),
        })


class PlacementTestView(views.APIView):
    """GET /api/tests/placement/ — статический список вопросов (совместимость)."""

    permission_classes = PUBLIC

    def get(self, request):
        test = get_object_or_404(
            Test.objects.prefetch_related("items__question__options"),
            slug="placement", is_active=True,
        )
        return Response(PlacementTestSerializer(test).data)


class PlacementPoolView(views.APIView):
    """
    GET /api/tests/placement/pool/ — пул вопросов адаптивного теста.

    Отдаёт вопросы, сгруппированные по «уровень → секция», без указания
    правильных вариантов: ветвление по сложности выполняет клиент,
    проверку ответов — сервер при отправке результата.
    """

    permission_classes = PUBLIC

    def get(self, request):
        from progress.placement import (
            MAX_QUESTIONS, MIN_QUESTIONS, SECTION_LABELS, SECTIONS, START_LEVEL,
        )

        questions = (
            Question.objects.filter(kind=Question.Kind.PLACEMENT, is_published=True)
            .prefetch_related("options")
            .order_by("jlpt_level", "order", "id")
        )
        pool = {}
        for q in questions:
            section = q.skill if q.skill in SECTIONS else "vocab"
            pool.setdefault(q.jlpt_level, {}).setdefault(section, []).append(q)

        serialized = {
            level: {
                section: PublicQuestionSerializer(items, many=True).data
                for section, items in sections.items()
            }
            for level, sections in pool.items()
        }
        return Response({
            "levels": [l for l in JLPT_ORDER if l in serialized],
            "sections": SECTIONS,
            "section_labels": SECTION_LABELS,
            "start_level": START_LEVEL,
            "min_questions": MIN_QUESTIONS,
            "max_questions": MAX_QUESTIONS,
            "questions": serialized,
            "total": questions.count(),
        })


class PlacementAnswerView(views.APIView):
    """
    POST /api/tests/placement/answer/ — проверка одного ответа вводного теста.

    Нужна для адаптивности: клиент обязан знать исход, чтобы поднять или
    опустить сложность следующего вопроса. Ответ отдаётся строго по одному
    заданному вопросу — весь ключ теста таким образом не выгружается.
    Итоговый уровень всё равно пересчитывается на сервере при отправке трассы.
    """

    permission_classes = PUBLIC

    def post(self, request):
        try:
            question_id = int(request.data.get("question_id"))
            option_id = int(request.data.get("option_id"))
        except (TypeError, ValueError):
            return Response({"detail": "Нужны question_id и option_id."},
                            status=drf_status.HTTP_400_BAD_REQUEST)

        question = get_object_or_404(
            Question, pk=question_id, kind=Question.Kind.PLACEMENT, is_published=True
        )
        correct = question.correct_option
        return Response({
            "correct": bool(correct and option_id == correct.id),
            "correct_option_id": correct.id if correct else None,
            "explanation": question.explanation,
        })


class TrainerRandomView(views.APIView):
    """GET /api/trainer/random/?count=10&level=N5 — случайные задания тренажёра."""

    permission_classes = PUBLIC

    def get(self, request):
        try:
            count = int(request.query_params.get("count", 10))
        except (TypeError, ValueError):
            count = 10
        count = max(1, min(count, 30))
        qs = Question.objects.filter(kind=Question.Kind.TRAINER, is_published=True)
        level = _level_param(request)
        if level:
            qs = qs.filter(jlpt_level=level)
        category = request.query_params.get("category")
        if category:
            qs = qs.filter(category=category)
        qs = qs.prefetch_related("options").order_by("?")[:count]
        data = PublicQuestionSerializer(qs, many=True).data
        return Response({"count": len(data), "questions": data})


# каталоги: кана, лексика, кандзи, грамматика
class KanaListView(views.APIView):
    """GET /api/kana/?script=hiragana — таблица азбуки, сгруппированная по группам."""

    permission_classes = PUBLIC

    def get(self, request):
        qs = KanaChar.objects.all()
        script = request.query_params.get("script")
        if script in KanaChar.Script.values:
            qs = qs.filter(script=script)
        data = KanaCharSerializer(qs, many=True).data
        return Response({"count": len(data), "characters": data})


class VocabListView(generics.ListAPIView):
    """GET /api/vocab/?level=N5&topic=… — словарь уровня."""

    serializer_class = VocabSerializer
    permission_classes = PUBLIC
    pagination_class = None

    def get_queryset(self):
        qs = VocabEntry.objects.filter(is_published=True)
        level = _level_param(self.request)
        if level:
            qs = qs.filter(jlpt_level=level)
        topic = self.request.query_params.get("topic")
        if topic:
            qs = qs.filter(topic=topic)
        return qs


class KanjiListView(generics.ListAPIView):
    """
    GET /api/kanji/?level=N5 — список кандзи уровня (краткая карточка).
    GET /api/kanji/?full=1 — то же, но с радикалами и словами: нужно режиму
    чтения, который строит по словам-примерам словарь чтений.
    """

    permission_classes = PUBLIC
    pagination_class = None

    def get_serializer_class(self):
        full = str(self.request.query_params.get("full", "")).lower()
        return KanjiDetailSerializer if full in ("1", "true", "yes") else KanjiListSerializer

    def get_queryset(self):
        qs = KanjiEntry.objects.filter(is_published=True)
        level = _level_param(self.request)
        if level:
            qs = qs.filter(jlpt_level=level)
        return qs


class KanjiDetailView(views.APIView):
    """GET /api/kanji/{char}/ — разбор знака: радикалы, чтения, слова."""

    permission_classes = PUBLIC

    def get(self, request, char):
        entry = get_object_or_404(KanjiEntry, char=char, is_published=True)
        return Response(KanjiDetailSerializer(entry).data)


class GrammarListView(generics.ListAPIView):
    """GET /api/grammar/?level=N5 — грамматические конструкции уровня."""

    serializer_class = GrammarSerializer
    permission_classes = PUBLIC
    pagination_class = None

    def get_queryset(self):
        qs = GrammarPoint.objects.filter(is_published=True)
        level = _level_param(self.request)
        if level:
            qs = qs.filter(jlpt_level=level)
        return qs


class GrammarDetailView(generics.RetrieveAPIView):
    """GET /api/grammar/{slug}/ — одна конструкция."""

    serializer_class = GrammarSerializer
    permission_classes = PUBLIC
    lookup_field = "slug"
    queryset = GrammarPoint.objects.filter(is_published=True)
