"""
Публичные сериализаторы контента.
ВАЖНО: правильные ответы (is_correct) НИКОГДА не сериализуются для студента.
"""
from rest_framework import serializers

from .models import (
    Achievement,
    AnswerOption,
    GrammarPoint,
    KanaChar,
    KanjiEntry,
    Lesson,
    LessonStep,
    Question,
    Spirit,
    Test,
    VocabEntry,
)


class AchievementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Achievement
        fields = ["code", "name", "description", "kanji", "emoji", "color"]


class SpiritSerializer(serializers.ModelSerializer):
    class Meta:
        model = Spirit
        fields = [
            "code", "kanji", "emoji", "name", "romaji",
            "level_label", "color", "threshold", "motto", "advice",
        ]


class PublicOptionSerializer(serializers.ModelSerializer):
    """Вариант ответа без раскрытия правильности."""

    class Meta:
        model = AnswerOption
        fields = ["id", "text"]


class PublicQuestionSerializer(serializers.ModelSerializer):
    options = PublicOptionSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = [
            "id", "category", "skill", "jlpt_level", "prompt", "glyph",
            "passage", "audio_text", "options",
        ]


# каталоги
class KanaCharSerializer(serializers.ModelSerializer):
    class Meta:
        model = KanaChar
        fields = [
            "id", "char", "script", "group", "romaji", "cyrillic",
            "row", "column", "stroke_count", "mnemonic",
        ]


class VocabSerializer(serializers.ModelSerializer):
    display = serializers.CharField(read_only=True)

    class Meta:
        model = VocabEntry
        fields = [
            "id", "word", "kanji_form", "display", "romaji", "meaning",
            "jlpt_level", "part_of_speech", "example_jp", "example_ru", "topic",
        ]


class KanjiListSerializer(serializers.ModelSerializer):
    class Meta:
        model = KanjiEntry
        fields = ["id", "char", "meaning", "on_readings", "kun_readings",
                  "jlpt_level", "stroke_count"]


class KanjiDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = KanjiEntry
        fields = [
            "id", "char", "meaning", "on_readings", "kun_readings", "jlpt_level",
            "stroke_count", "radicals", "mnemonic", "examples", "grade",
        ]


class GrammarSerializer(serializers.ModelSerializer):
    class Meta:
        model = GrammarPoint
        fields = [
            "id", "slug", "pattern", "title", "jlpt_level", "meaning",
            "formation", "explanation", "examples", "topic",
        ]


# уроки
class LessonListSerializer(serializers.ModelSerializer):
    steps_count = serializers.IntegerField(source="steps.count", read_only=True)
    phase_label = serializers.CharField(source="get_phase_display", read_only=True)

    class Meta:
        model = Lesson
        fields = [
            "slug", "kanji", "title", "subtitle", "description",
            "phase", "phase_label", "jlpt_level", "unit", "order",
            "minutes", "xp_reward", "accent_color", "steps_count",
        ]


class LessonQuizOptionSerializer(serializers.ModelSerializer):
    """Вариант для проверочного шага урока, с правильностью.
    В контексте обучения показывать верный ответ уместно."""

    class Meta:
        model = AnswerOption
        fields = ["id", "text", "is_correct"]


class LessonQuizQuestionSerializer(serializers.ModelSerializer):
    options = LessonQuizOptionSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ["id", "prompt", "glyph", "passage", "audio_text",
                  "explanation", "options"]


# Шаги, у которых есть прикреплённый вопрос.
QUESTION_STEPS = (
    LessonStep.StepType.QUIZ,
    LessonStep.StepType.READING,
    LessonStep.StepType.LISTENING,
)


class LessonStepSerializer(serializers.ModelSerializer):
    question = LessonQuizQuestionSerializer(read_only=True)

    class Meta:
        model = LessonStep
        fields = [
            "order", "step_type", "text", "glyph", "romaji",
            "hint", "kana_reward", "examples", "question",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Чистим пустые поля по типу шага, чтобы ответ был лаконичным
        if instance.step_type not in QUESTION_STEPS:
            data.pop("question", None)
        if instance.step_type not in (LessonStep.StepType.FLASH,
                                      LessonStep.StepType.GRAMMAR):
            for f in ("glyph", "romaji", "hint"):
                if not data.get(f):
                    data.pop(f, None)
        if not data.get("examples"):
            data.pop("examples", None)
        if not data.get("kana_reward"):
            data.pop("kana_reward", None)
        if not data.get("text"):
            data.pop("text", None)
        return data


class LessonDetailSerializer(serializers.ModelSerializer):
    steps = LessonStepSerializer(many=True, read_only=True)
    phase_label = serializers.CharField(source="get_phase_display", read_only=True)

    class Meta:
        model = Lesson
        fields = [
            "slug", "kanji", "title", "subtitle", "description",
            "phase", "phase_label", "jlpt_level", "unit",
            "minutes", "xp_reward", "accent_color", "steps",
        ]


# тест
class PlacementTestSerializer(serializers.ModelSerializer):
    questions = serializers.SerializerMethodField()

    class Meta:
        model = Test
        fields = ["slug", "title", "description", "questions"]

    def get_questions(self, obj):
        items = obj.items.select_related("question").prefetch_related("question__options")
        return PublicQuestionSerializer([it.question for it in items], many=True).data
