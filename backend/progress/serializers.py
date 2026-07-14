"""Сериализаторы прогресса: входные DTO запросов и лента активности."""
from rest_framework import serializers

from .models import ActivityLog


class PlacementAnswerSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    option_id = serializers.IntegerField()


class PlacementSubmitSerializer(serializers.Serializer):
    answers = PlacementAnswerSerializer(many=True, allow_empty=False)


class LessonCompleteSerializer(serializers.Serializer):
    mistakes = serializers.IntegerField(min_value=0, required=False, default=0)


class TrainerAnswerSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    option_id = serializers.IntegerField()


class ActivityLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityLog
        fields = ["activity_type", "detail", "xp", "created_at"]
