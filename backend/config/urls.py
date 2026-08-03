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
        ("GET", "/api/curriculum/", "публичный", "Учебный план по фазам и блокам (азбуки → N5 → … → N1)"),
        ("GET", "/api/lessons/", "публичный", "Список опубликованных уроков"),
        ("GET", "/api/lessons/{slug}/", "публичный", "Урок со всеми шагами"),
        ("GET", "/api/tests/placement/", "публичный", "Вводный тест списком (совместимость)"),
        ("GET", "/api/tests/placement/pool/", "публичный", "Пул адаптивного теста: уровень × секция"),
        ("GET", "/api/trainer/random/?count=N&level=N5", "публичный", "N случайных заданий тренажёра (1–30)"),
    ]},
    {"group": "Каталоги (чтение)", "items": [
        ("GET", "/api/kana/?script=hiragana", "публичный", "Таблица каны: знаки, ромадзи, мнемоники"),
        ("GET", "/api/vocab/?level=N5&topic=…", "публичный", "Лексика уровня с примерами"),
        ("GET", "/api/kanji/?level=N5", "публичный", "Список кандзи уровня"),
        ("GET", "/api/kanji/{char}/", "публичный", "Разбор знака: радикалы, чтения, слова"),
        ("GET", "/api/grammar/?level=N5", "публичный", "Грамматические конструкции уровня"),
        ("GET", "/api/grammar/{slug}/", "публичный", "Одна конструкция с примерами"),
    ]},
    {"group": "Прогресс (запись)", "items": [
        ("POST", "/api/tests/placement/submit/", "студент", "Трасса адаптивного теста → JLPT/CEFR + разбивка"),
        ("POST", "/api/lessons/{slug}/complete/", "студент", "Завершение урока (+XP, кана)"),
        ("POST", "/api/trainer/answer/", "студент", "Проверка ответа тренажёра (+XP, серия)"),
        ("GET", "/api/srs/queue/?deck=vocab&level=N5", "студент", "Очередь повторений: новые + к повтору"),
        ("POST", "/api/srs/review/", "студент", "Оценка карточки SM-2 (again/hard/good/easy)"),
        ("GET", "/api/profile/", "студент", "Дашборд кабинета (XP, уровень, навыки, SRS)"),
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
        ("Учебный план", _safe("content:curriculum")),
        ("Список уроков", _safe("content:lessons")),
        ("Пул адаптивного теста", _safe("content:placement-pool")),
        ("Тренажёр (случайные)", _safe("content:trainer-random")),
        ("Таблица каны", _safe("content:kana")),
        ("Лексика", _safe("content:vocab")),
        ("Кандзи", _safe("content:kanji")),
        ("Грамматика", _safe("content:grammar")),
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
