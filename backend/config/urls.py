"""Корневая маршрутизация KOTONOHA."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import render
from django.urls import include, path
from django.urls import reverse

# Брендирование заголовков админки
admin.site.site_header = "KOTONOHA · CMS"
admin.site.site_title = "KOTONOHA CMS"
admin.site.index_title = "Управление контентом и студентами"


# Полный реестр маршрутов API (метод · путь · доступ · описание).
# Параметризованные пути показаны шаблоном ({slug} и т.п.).
API_ENDPOINTS = [
    {"group": "Аутентификация", "items": [
        ("POST", "/api/auth/register/", "аноним", "Регистрация студента (возвращает JWT-пару)"),
        ("POST", "/api/auth/login/", "аноним", "Получение JWT-пары (access + refresh)"),
        ("POST", "/api/auth/refresh/", "аноним", "Обновление access-токена по refresh"),
        ("GET", "/api/auth/me/", "студент", "Текущий пользователь и его профиль"),
    ]},
    {"group": "Контент (чтение)", "items": [
        ("GET", "/api/spirits/", "публичный", "Справочник духов-уровней"),
        ("GET", "/api/lessons/", "публичный", "Список опубликованных уроков"),
        ("GET", "/api/lessons/{slug}/", "публичный", "Урок со всеми шагами"),
        ("GET", "/api/tests/placement/", "публичный", "Вводный тест (без правильных ответов)"),
        ("GET", "/api/trainer/random/?count=N", "публичный", "N случайных заданий тренажёра (1–30)"),
    ]},
    {"group": "Прогресс (запись)", "items": [
        ("POST", "/api/tests/placement/submit/", "студент", "Отправка ответов → дух + профиль навыков"),
        ("POST", "/api/lessons/{slug}/complete/", "студент", "Завершение урока (+XP, кана)"),
        ("POST", "/api/trainer/answer/", "студент", "Проверка ответа тренажёра (+XP, серия)"),
        ("GET", "/api/profile/", "студент", "Дашборд кабинета (XP, навыки, активность)"),
        ("GET", "/api/profile/activity/?page=N", "студент", "Лента активности (пагинация)"),
        ("POST", "/api/profile/reset/", "студент", "Сброс прогресса студента"),
    ]},
    {"group": "Служебное", "items": [
        ("GET", "/api/", "публичный", "Эта документация API"),
        ("GET/POST", "/api-auth/login/", "—", "Вход для Browsable API (DRF)"),
        ("—", "/admin/", "персонал", "Django Admin (CMS)"),
    ]},
]


def _safe(name):
    try:
        return reverse(name)
    except Exception:
        return None


def api_docs(request):
    """Документация API — человекочитаемая HTML-страница со всеми маршрутами."""
    groups = [
        {"title": g["group"], "endpoints": [
            {"method": m, "path": p, "access": a, "description": d}
            for (m, p, a, d) in g["items"]
        ]}
        for g in API_ENDPOINTS
    ]
    quick_links = [
        ("Справочник духов", _safe("content:spirits")),
        ("Список уроков", _safe("content:lessons")),
        ("Вводный тест", _safe("content:placement")),
        ("Тренажёр (случайные)", _safe("content:trainer-random")),
    ]
    return render(request, "api_docs.html", {
        "groups": groups,
        "total_routes": sum(len(g["items"]) for g in API_ENDPOINTS),
        "quick_links": [q for q in quick_links if q[1]],
    })


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api_docs, name="api-root"),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("content.urls")),
    path("api/", include("progress.urls")),
    path("api-auth/", include("rest_framework.urls")),  # login для browsable API
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
