# KOTONOHA · Backend (Django + DRF)

Серверная часть платформы изучения японского: регистрация/авторизация студентов,
REST API для уроков/теста/тренажёра/прогресса и **CMS на Django Admin** для управления
всем контентом.

> Документы: [требования](../docs/04-backend-requirements.md) ·
> [модель данных и ERD](../docs/05-data-model-erd.md) ·
> [контракт API](../docs/06-api-contracts.md)

---

## Стек
Python 3.9+ · Django 4.2 LTS · Django REST Framework · SimpleJWT (JWT-аутентификация) ·
django-jazzmin (брендированная админка) · django-cors-headers · django-environ · django-filter.

## Архитектура
```
backend/
├── config/            # настройки проекта (settings, urls, jazzmin-тема)
├── accounts/          # кастомный User + StudentProfile, регистрация, JWT, /me
├── content/           # CMS-модели: Spirit, Question/AnswerOption, Test, Lesson/LessonStep
├── progress/          # PlacementResult, LessonProgress, ActivityLog + сервис-слой логики
│   └── management/commands/seed_content.py   # наполнение демо-контентом
├── static/admin/      # фирменный CSS админки
├── requirements.txt
└── manage.py
```
Бизнес-логика (XP, серия, расчёт теста) вынесена в `progress/services.py`; вьюхи тонкие.

## Запуск (с нуля)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_content                 # демо-контент (духи, тест, уроки, тренажёр)
python manage.py createsuperuser              # доступ в админку
python manage.py runserver                    # http://127.0.0.1:8000
```

- **Админка (CMS):** http://127.0.0.1:8000/admin/
- **Карта API:** http://127.0.0.1:8000/api/

> В этом макете уже создан суперпользователь: **admin / admin12345** (демо, смените в проде),
> и БД наполнена сидом. Достаточно `runserver`.

## Тесты
```bash
python manage.py test          # 19 тестов: auth, безопасность контента, учебный цикл, валидация админки
```

## Краткая карта API (полностью — в [контракте](../docs/06-api-contracts.md))

| Метод | URL | Доступ | Назначение |
|-------|-----|--------|-----------|
| POST | `/api/auth/register/` | аноним | регистрация студента (+ JWT) |
| POST | `/api/auth/login/` | аноним | получение JWT-пары |
| POST | `/api/auth/refresh/` | аноним | обновление access-токена |
| GET | `/api/auth/me/` | студент | текущий профиль |
| GET | `/api/spirits/` | публ. | справочник духов-уровней |
| GET | `/api/lessons/` · `/api/lessons/{slug}/` | публ. | уроки и шаги |
| GET | `/api/tests/placement/` | публ. | вводный тест (без правильных ответов) |
| GET | `/api/trainer/random/?count=N` | публ. | случайные задания тренажёра |
| POST | `/api/tests/placement/submit/` | студент | расчёт результата → дух + навыки |
| POST | `/api/lessons/{slug}/complete/` | студент | завершение урока (+XP, кана) |
| POST | `/api/trainer/answer/` | студент | проверка ответа (+XP, серия) |
| GET | `/api/profile/` | студент | дашборд кабинета (графики) |
| GET | `/api/profile/activity/` | студент | лента активности |
| POST | `/api/profile/reset/` | студент | сброс прогресса |

## Безопасность
- Пароли: PBKDF2 (стандарт Django) + валидаторы сложности.
- Правильные ответы (`is_correct`) **никогда** не отдаются в публичных эндпойнтах; проверка на сервере.
- Запись прогресса только аутентифицированным; данные строго `filter(user=request.user)`.
- Троттлинг анонимных запросов; `SECRET_KEY`/`DEBUG`/БД — через `.env` (см. `.env.example`).

## Прод-конфигурация
Скопируйте `.env.example` → `.env`, задайте `DEBUG=False`, `SECRET_KEY`, `ALLOWED_HOSTS`,
при необходимости `DATABASE_URL` (PostgreSQL) и список `CORS_ALLOWED_ORIGINS`.

## Связь с фронтендом
REST-контракт намеренно повторяет структуры `assets/js/data.js` и состояние SPA
(`xp`, `streak`, `skills`, `weekly`, `kana`, духи). Это позволяет подключить существующий
HTML-макет к API без переделки UI (текущий макет работает автономно на `localStorage`).
