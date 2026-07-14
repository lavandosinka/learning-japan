# Модель данных и ER-диаграмма — Backend «KOTONOHA»

> Роль: **Системный аналитик + Senior Backend Engineer**
> СУБД: SQLite (демо) / PostgreSQL (прод). ORM: Django.

---

## 1. ER-диаграмма

```mermaid
erDiagram
    USER ||--|| STUDENT_PROFILE : "имеет"
    SPIRIT ||--o{ STUDENT_PROFILE : "присвоен"
    STUDENT_PROFILE ||--o{ PLACEMENT_RESULT : "результаты"
    STUDENT_PROFILE ||--o{ LESSON_PROGRESS : "прогресс"
    STUDENT_PROFILE ||--o{ ACTIVITY_LOG : "события"

    TEST ||--o{ TEST_ITEM : "состоит из"
    QUESTION ||--o{ TEST_ITEM : "входит в"
    QUESTION ||--o{ ANSWER_OPTION : "варианты"
    QUESTION ||--o{ LESSON_STEP : "проверка шага"

    LESSON ||--o{ LESSON_STEP : "шаги"
    LESSON ||--o{ LESSON_PROGRESS : "прогресс по уроку"

    PLACEMENT_RESULT }o--|| TEST : "по тесту"
    PLACEMENT_RESULT }o--o| SPIRIT : "итоговый дух"

    USER {
        int id PK
        string username UK
        string email UK
        string password
        string display_name
        bool is_staff
        datetime date_joined
    }
    STUDENT_PROFILE {
        int id PK
        int user_id FK "OneToOne USER"
        int spirit_id FK "nullable -> SPIRIT"
        int xp
        int streak
        date last_active_date
        int kana_learned
        int skill_reading
        int skill_writing
        int skill_listening
        int skill_grammar
        int skill_vocab
        bool placement_completed
    }
    SPIRIT {
        int id PK
        string code UK
        string kanji
        string emoji
        string name
        string romaji
        string level_label
        string color
        int threshold "мин. балл"
        text motto
        text advice
        int order
    }
    QUESTION {
        int id PK
        string kind "PLACEMENT|TRAINER|LESSON"
        string category "тег: Кана/Слова/Кандзи..."
        string skill "reading|writing|listening|grammar|vocab"
        text prompt
        string glyph "опц. иероглиф/кана"
        text explanation
        int difficulty "1..5"
        bool is_published
        int order
    }
    ANSWER_OPTION {
        int id PK
        int question_id FK
        string text
        bool is_correct
        int order
    }
    TEST {
        int id PK
        string slug UK "placement"
        string title
        text description
        bool is_active
    }
    TEST_ITEM {
        int id PK
        int test_id FK
        int question_id FK
        int order
    }
    LESSON {
        int id PK
        string slug UK
        string kanji
        string title
        string subtitle
        text description
        int minutes
        int xp_reward
        string accent_color
        int order
        bool is_published
    }
    LESSON_STEP {
        int id PK
        int lesson_id FK
        int order
        string step_type "intro|flash|quiz|outro"
        text text
        string glyph
        string romaji
        string hint
        int kana_reward
        int question_id FK "nullable -> QUESTION"
    }
    PLACEMENT_RESULT {
        int id PK
        int profile_id FK
        int test_id FK
        int spirit_id FK "nullable"
        int score
        int total
        json skills_snapshot
        datetime created_at
    }
    LESSON_PROGRESS {
        int id PK
        int profile_id FK
        int lesson_id FK
        string status "not_started|in_progress|completed"
        int mistakes
        int xp_awarded
        datetime completed_at "nullable"
        datetime updated_at
    }
    ACTIVITY_LOG {
        int id PK
        int profile_id FK
        string activity_type "Тест|Урок|Тренажёр"
        string detail
        int xp
        datetime created_at
    }
```

## 2. Описание сущностей

### accounts
- **User** — кастомная модель (`AbstractUser`), `email` обязателен и уникален; `display_name`
  — отображаемое имя студента. Используется как `AUTH_USER_MODEL`.
- **StudentProfile** — 1:1 с `User`. Денормализованные агрегаты обучения: `xp`, `streak`,
  `last_active_date` (для расчёта серии), `kana_learned`, пять полей навыков `skill_*` (0..100),
  ссылка на текущего `spirit` и флаг `placement_completed`. Создаётся сигналом `post_save`.

### content (CMS)
- **Spirit** — справочник духов-уровней. `threshold` — минимальный балл теста для присвоения.
- **Question** — унифицированный вопрос (DRY): одна модель обслуживает placement-тест,
  тренажёр и проверочные шаги уроков, различаясь полем `kind`. `skill` связывает вопрос с
  измеряемым навыком. `is_published` управляет видимостью.
- **AnswerOption** — вариант ответа. Инвариант: **ровно один** `is_correct=True` на вопрос
  (валидируется на уровне формы админки и модели).
- **Test** + **TestItem** — упорядоченный набор вопросов теста (placement — `slug="placement"`).
- **Lesson** + **LessonStep** — урок и его упорядоченные шаги. Шаг типа `quiz` ссылается на
  `Question`; шаги `flash`/`intro`/`outro` используют собственные поля.

### progress
- **PlacementResult** — снимок результата теста: балл, итог, дух, JSON-профиль навыков.
- **LessonProgress** — статус прохождения урока студентом (unique `profile+lesson`),
  число ошибок и начисленный XP.
- **ActivityLog** — лента событий для кабинета (тип, описание, XP, время).

## 3. Ключевые инварианты и индексы

- `User.email` UNIQUE; `Spirit.code` UNIQUE; `Lesson.slug` UNIQUE; `Test.slug` UNIQUE.
- `LessonProgress` UNIQUE(`profile`, `lesson`).
- `Question` индекс по (`kind`, `is_published`) — быстрая выборка тренажёра/теста.
- `AnswerOption` — ровно один правильный на вопрос (валидация).
- `Spirit.threshold` — диапазоны не пересекаются по смыслу; выбор духа = максимальный
  `threshold ≤ score`.
- `skill_*` ограничены [0..100] (`MinValueValidator/MaxValueValidator`).

## 4. Доменные правила (бизнес-логика)

- **Расчёт placement:** `score` = число правильных; `spirit` = дух с наибольшим
  `threshold ≤ score`; навыки = `15 + 85 * (правильные_по_навыку / всего_по_навыку)`,
  округление; навыки без вопросов = 15 (базовый уровень).
- **Начисление XP:** урок → `lesson.xp_reward`; правильный ответ тренажёра → +5;
  placement → `score * 15`. Любое начисление пишет `ActivityLog` и обновляет серию.
- **Серия (streak):** при активности в новый день `last_active_date`:
  вчера → `streak += 1`; раньше → `streak = 1`; сегодня → без изменений.
- **Кана:** завершение урока добавляет `kana_reward` его шагов к `kana_learned` (макс. 46).
