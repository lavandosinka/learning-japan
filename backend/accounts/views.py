"""Вьюхи аккаунтов: регистрация и текущий пользователь."""
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .serializers import RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — создаёт студента и возвращает JWT-пару."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AnonRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = RegisterSerializer.tokens_for(user)
        return Response(
            {"user": UserSerializer(user).data, "tokens": tokens},
            status=201,
        )


class MeView(generics.RetrieveAPIView):
    """GET /api/auth/me/ — профиль текущего студента."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
