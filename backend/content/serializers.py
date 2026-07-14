"""
Публичные сериализаторы контента.
ВАЖНО: правильные ответы (is_correct) НИКОГДА не сериализуются для студента.
"""
from rest_framework import serializers

from .models import Achievement, AnswerOption, Lesson, LessonStep, Question, Spirit, Test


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
        fields = ["id", "category", "skill", "prompt", "glyph", "options"]


# уроки
class LessonListSerializer(serializers.ModelSerializer):
    steps_count = serializers.IntegerField(source="steps.count", read_only=True)

    class Meta:
        model = Lesson
        fields = [
            "slug", "kanji", "title", "subtitle", "description",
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
        fields = ["id", "prompt", "glyph", "options"]


class LessonStepSerializer(serializers.ModelSerializer):
    question = LessonQuizQuestionSerializer(read_only=True)

    class Meta:
        model = LessonStep
        fields = [
            "order", "step_type", "text", "glyph", "romaji",
            "hint", "kana_reward", "question",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Чистим пустые поля по типу шага, чтобы ответ был лаконичным
        if instance.step_type != LessonStep.StepType.QUIZ:
            data.pop("question", None)
        if instance.step_type not in (LessonStep.StepType.FLASH,):
            for f in ("glyph", "romaji", "hint"):
                if not data.get(f):
                    data.pop(f, None)
        if not data.get("kana_reward"):
            data.pop("kana_reward", None)
        if not data.get("text"):
            data.pop("text", None)
        return data


class LessonDetailSerializer(serializers.ModelSerializer):
    steps = LessonStepSerializer(many=True, read_only=True)

    class Meta:
        model = Lesson
        fields = [
            "slug", "kanji", "title", "subtitle", "description",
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
