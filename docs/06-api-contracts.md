# Контракт REST API — Backend «KOTONOHA»

> Роль: **Системный аналитик + Senior Backend Engineer**
> База: `/api/`. Формат: JSON. Аутентификация: **JWT (Bearer)**.
> Версия: v1. Все защищённые эндпойнты требуют заголовок `Authorization: Bearer <access>`.

---

## 0. Соглашения

- **Коды:** `200 OK`, `201 Created`, `400 Bad Request`, `401 Unauthorized`,
  `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`.
- **Ошибки:** DRF-формат — `{"detail": "..."}` или `{ "<поле>": ["..."] }`.
- **Пагинация** (списки): `{ "count", "next", "previous", "results": [...] }`,
  `page_size=20`, параметр `?page=`.
- **Безопасность контента:** публичные представления вопросов **не содержат** `is_correct`.

---

## 1. Аутентификация — `/api/auth/`

### POST `/api/auth/register/`  · публичный · `201`
Регистрация студента. Профиль создаётся автоматически.
```jsonc
// request
{ "username": "hana", "email": "hana@example.com",
  "password": "Strong_pass123", "display_name": "Хана" }
// response 201
{ "user": { "id": 1, "username": "hana", "email": "hana@example.com",
            "display_name": "Хана" },
  "tokens": { "access": "<jwt>", "refresh": "<jwt>" } }
```
Ошибки: `400` — занятый username/email, слабый пароль.

### POST `/api/auth/login/`  · публичный · `200`
```jsonc
{ "username": "hana", "password": "Strong_pass123" }
// → { "access": "<jwt>", "refresh": "<jwt>" }
```

### POST `/api/auth/refresh/`  · публичный · `200`
```jsonc
{ "refresh": "<jwt>" }  // → { "access": "<jwt>", "refresh": "<jwt>" }
```

### GET `/api/auth/me/`  · авторизованный · `200`
Текущий студент с агрегатами профиля.
```jsonc
{ "id": 1, "username": "hana", "email": "hana@example.com",
  "display_name": "Хана",
  "profile": { "xp": 320, "streak": 5, "kana_learned": 14,
    "placement_completed": true,
    "spirit": { "code": "tiger", "kanji": "虎", "emoji": "🐯",
                "name": "Тигр", "level_label": "N3", "color": "#c19a4b" },
    "skills": { "reading": 80, "writing": 55, "listening": 40,
                "grammar": 70, "vocab": 88 } } }
```

---

## 2. Контент (чтение) — `/api/`

### GET `/api/spirits/`  · публичный · `200`
Справочник духов-уровней (по `order`).
```jsonc
[ { "code": "sparrow", "kanji": "雀", "emoji": "🐦", "name": "Воробей",
    "romaji": "Suzume", "level_label": "Старт · до N5", "color": "#9a8c98",
    "threshold": 0, "motto": "...", "advice": "..." }, ... ]
```

### GET `/api/lessons/`  · публичный · `200`
Опубликованные уроки (по `order`). Краткая карточка.
```jsonc
[ { "slug": "hiragana", "kanji": "あ", "title": "Хирагана: первые гласные",
    "subtitle": "あ・い・う・え・お", "description": "...",
    "minutes": 6, "xp_reward": 40, "accent_color": "#d7382a",
    "steps_count": 9 } ]
```

### GET `/api/lessons/{slug}/`  · публичный · `200`
Детальная карточка урока со шагами. Для quiz-шагов — варианты **без** `is_correct`.
```jsonc
{ "slug": "hiragana", "kanji": "あ", "title": "...", "subtitle": "...",
  "minutes": 6, "xp_reward": 40, "accent_color": "#d7382a",
  "steps": [
    { "order": 1, "step_type": "intro", "text": "..." },
    { "order": 2, "step_type": "flash", "glyph": "あ", "romaji": "a", "hint": "..." },
    { "order": 7, "step_type": "quiz",
      "question": { "id": 12, "prompt": "Как читается «え»?", "glyph": "え",
        "options": [ { "id": 40, "text": "a" }, { "id": 41, "text": "e" } ] } },
    { "order": 9, "step_type": "outro", "text": "...", "kana_reward": 5 }
  ] }
```

### GET `/api/tests/placement/`  · публичный · `200`
Placement-тест с вопросами (варианты **без** `is_correct`).
```jsonc
{ "slug": "placement", "title": "Вводный тест", "description": "...",
  "questions": [
    { "id": 1, "skill": "reading", "prompt": "Какой звук...?", "glyph": "あ",
      "options": [ { "id": 1, "text": "a" }, { "id": 2, "text": "o" }, ... ] }, ... ] }
```

### GET `/api/trainer/random/?count=10`  · публичный · `200`
Случайная выборка заданий тренажёра (варианты **без** `is_correct`).
```jsonc
{ "count": 10, "questions": [
   { "id": 101, "category": "Кана", "skill": "reading",
     "prompt": "Прочитай: か", "glyph": "",
     "options": [ {"id":501,"text":"ka"}, {"id":502,"text":"sa"}, ... ] } ] }
```

---

## 3. Прогресс (запись, авторизованный) — `/api/`

### POST `/api/tests/placement/submit/`  · авторизованный · `200`
Отправка ответов, расчёт результата, присвоение духа и навыков, сохранение.
```jsonc
// request
{ "answers": [ { "question_id": 1, "option_id": 1 },
               { "question_id": 2, "option_id": 6 } ] }
// response 200
{ "score": 8, "total": 10, "xp_awarded": 120,
  "spirit": { "code": "tiger", "kanji": "虎", "emoji": "🐯", "name": "Тигр",
              "level_label": "N3", "color": "#c19a4b",
              "motto": "...", "advice": "..." },
  "skills": { "reading": 100, "writing": 57, "listening": 15,
              "grammar": 100, "vocab": 71 } }
```
Ошибки: `400` — неизвестный `question_id`/`option_id`, пустой список.

### POST `/api/lessons/{slug}/complete/`  · авторизованный · `200`
Завершение урока: начисление XP, статус `completed`, лог, прирост навыков и каны.
```jsonc
// request
{ "mistakes": 0 }
// response 200
{ "lesson": "hiragana", "status": "completed", "xp_awarded": 40,
  "first_completion": true,
  "profile": { "xp": 360, "streak": 5, "kana_learned": 19,
               "lessons_completed": 1 } }
```

### POST `/api/trainer/answer/`  · авторизованный · `200`
Проверка ответа тренажёра на сервере, начисление XP, обновление серии.
```jsonc
// request
{ "question_id": 101, "option_id": 501 }
// response 200
{ "correct": true, "correct_option_id": 501,
  "xp_awarded": 5, "xp_total": 365, "streak": 6 }
```

### GET `/api/profile/`  · авторизованный · `200`
Агрегаты для дашборда кабинета (графики).
```jsonc
{ "xp": 365, "streak": 6, "kana_learned": 19, "kana_total": 46,
  "placement_completed": true,
  "spirit": { "code": "tiger", "kanji": "虎", "emoji": "🐯", "name": "Тигр",
              "level_label": "N3", "color": "#c19a4b" },
  "skills": { "reading": 100, "writing": 57, "listening": 15,
              "grammar": 100, "vocab": 71 },
  "weekly": [ { "day": "Пн", "xp": 25 }, ... 7 элементов ..., { "day": "Вс", "xp": 40 } ],
  "lessons": { "completed": 1, "total": 3 },
  "overall_percent": 67 }
```

### GET `/api/profile/activity/?page=1`  · авторизованный · `200`
Лента активности (пагинация).
```jsonc
{ "count": 12, "next": null, "previous": null,
  "results": [ { "activity_type": "Тренажёр", "detail": "Прочитай: か",
                 "xp": 5, "created_at": "2026-06-20T10:15:00Z" }, ... ] }
```

### POST `/api/profile/reset/`  · авторизованный · `200`
Сброс прогресса студента к началу пути.
```jsonc
// → { "detail": "Прогресс сброшен", "profile": { "xp": 0, "streak": 0, ... } }
```

---

## 4. Матрица доступа

| Эндпойнт | Аноним | Студент | Контент-менеджер (admin) |
|----------|:------:|:-------:|:------------------------:|
| `auth/register`, `auth/login`, `auth/refresh` | ✅ | ✅ | ✅ |
| `auth/me`, `profile*` | ❌ | ✅ (свой) | ✅ |
| `spirits`, `lessons`, `tests/placement`, `trainer/random` | ✅ | ✅ | ✅ |
| `*/submit`, `*/complete`, `trainer/answer`, `profile/reset` | ❌ | ✅ | ✅ |
| Django Admin `/admin/` | ❌ | ❌ | ✅ |

## 5. Троттлинг
- `register`, `login` — `AnonRateThrottle` (например, 20/час на IP).
- Прочие — `UserRateThrottle` по умолчанию (настраивается).

## 6. Соответствие фронтенду
Контракт повторяет структуры `assets/js/data.js` и состояние `app.js` (XP, streak, skills,
weekly, kana, history, духи), что позволяет подключить существующий SPA-макет без переделки UI.
