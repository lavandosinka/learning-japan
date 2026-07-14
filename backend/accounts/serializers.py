"""Сериализаторы аккаунтов: регистрация, пользователь, профиль."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from content.models import Spirit
from .models import StudentProfile

User = get_user_model()


class SpiritMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Spirit
        fields = ["code", "kanji", "emoji", "name", "romaji", "level_label", "color"]


class ProfileSerializer(serializers.ModelSerializer):
    spirit = SpiritMiniSerializer(read_only=True)
    skills = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = ["xp", "streak", "kana_learned", "placement_completed", "spirit", "skills"]

    def get_skills(self, obj):
        return obj.skills


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "display_name", "profile"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["username", "email", "password", "display_name"]

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()  # профиль создастся сигналом
        return user

    @staticmethod
    def tokens_for(user):
        refresh = RefreshToken.for_user(user)
        return {"access": str(refresh.access_token), "refresh": str(refresh)}
