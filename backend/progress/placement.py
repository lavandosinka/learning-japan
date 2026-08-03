"""
Адаптивный вводный тест: подбор пула вопросов и подсчёт результата.

Ветвление по сложности выполняет клиент (после двух верных ответов подряд
уровень повышается, после двух ошибок — понижается), но правильность ответов
и итоговый уровень считает только сервер: клиенту правильные варианты не
отдаются вовсе.

Оценка уровня — упрощённая IRT: студент «владеет» уровнем, если на вопросах
этого уровня он набрал не ниже PASS_RATIO при минимум MIN_ASKED попытках.
Итог — самый высокий уровень, до которого лестница не прервалась.
"""
from content.models import JLPT, JLPT_ORDER, JLPT_TO_CEFR, Lesson, Question

# Четыре секции настоящего JLPT. Ключи совпадают с полем Question.skill,
# чтобы не заводить второй классификатор.
SECTIONS = ["vocab", "grammar", "reading", "listening"]
SECTION_LABELS = {
    "vocab": "Лексика",
    "grammar": "Грамматика",
    "reading": "Чтение",
    "listening": "Аудирование",
}

MIN_QUESTIONS = 15
MAX_QUESTIONS = 25
START_LEVEL = JLPT.N4      # старт в середине шкалы
PASS_RATIO = 0.6           # доля верных, при которой уровень считается взятым
MIN_ASKED = 2              # минимум вопросов на уровне для зачёта


def question_pool():
    """Опубликованные вопросы теста, сгруппированные как (уровень, секция) → [вопросы]."""
    qs = (
        Question.objects.filter(kind=Question.Kind.PLACEMENT, is_published=True)
        .prefetch_related("options")
        .order_by("jlpt_level", "order", "id")
    )
    pool = {}
    for q in qs:
        section = q.skill if q.skill in SECTIONS else "vocab"
        pool.setdefault((q.jlpt_level, section), []).append(q)
    return pool


def _level_index(level) -> int:
    try:
        return JLPT_ORDER.index(level)
    except ValueError:
        return JLPT_ORDER.index(JLPT.N5)


def estimate_level(per_level: dict):
    """
    per_level: {уровень: {"correct": int, "asked": int}}.
    Возвращает уровень JLPT — самый высокий из взятых подряд, начиная снизу.
    """
    achieved = JLPT.KANA
    for level in JLPT_ORDER:
        data = per_level.get(level)
        if not data or data["asked"] < MIN_ASKED:
            # Уровень не проверяли — выше подниматься не на чем.
            continue
        if data["correct"] / data["asked"] >= PASS_RATIO:
            achieved = level
        else:
            break
    return achieved


def recommend(level, sections: dict, profile=None, asked: dict = None):
    """
    Совет «с чего начать»: первый непройденный урок нужной фазы + слабейшая секция.
    `asked` — сколько вопросов задано в каждой секции: секции без вопросов
    в поиске слабого места не участвуют (0% там означает «не проверяли»).
    Возвращает (текст совета, slug урока или None).
    """
    phase_for_level = {
        JLPT.KANA: "script", JLPT.N5: "n5", JLPT.N4: "n4",
        JLPT.N3: "n3", JLPT.N2: "n2", JLPT.N1: "n1",
    }
    target_phase = phase_for_level.get(level, "script")

    lessons = list(Lesson.objects.filter(is_published=True).order_by("order", "id"))
    completed = set()
    if profile is not None:
        completed = set(
            profile.lesson_progress.filter(status="completed")
            .values_list("lesson__slug", flat=True)
        )

    # Кандидаты: уроки целевой фазы, затем любые следующие непройденные.
    in_phase = [l for l in lessons if l.phase == target_phase and l.slug not in completed]
    candidate = in_phase[0] if in_phase else next(
        (l for l in lessons if l.slug not in completed), None
    )

    tested = [s for s in sections if (asked or {}).get(s, 0) > 0] or list(sections)
    weakest = min(tested, key=lambda s: sections[s]) if tested else None
    parts = []
    if candidate:
        number = lessons.index(candidate) + 1
        parts.append(f"Начните с урока {number} — «{candidate.title}»")
    if weakest and sections.get(weakest, 100) < 70:
        parts.append(f"слабое место — {SECTION_LABELS[weakest].lower()}, "
                     f"уделите ему больше времени")
    if level == JLPT.KANA:
        parts.append("сначала доведите до автоматизма хирагану и катакану")

    return (". ".join(parts) + "." if parts else "Продолжайте курс по порядку."), (
        candidate.slug if candidate else None
    )


def score(answers: list, profile=None) -> dict:
    """
    answers: [{"question_id": int, "option_id": int}, …] — трасса адаптивного теста.
    Считает правильность на сервере и собирает полный результат.
    """
    ids = [a.get("question_id") for a in answers if a.get("question_id")]
    questions = {
        q.id: q
        for q in Question.objects.filter(
            id__in=ids, kind=Question.Kind.PLACEMENT
        ).prefetch_related("options")
    }

    per_level = {}
    per_section = {s: {"correct": 0, "asked": 0} for s in SECTIONS}
    correct_total = 0
    asked_total = 0

    for ans in answers:
        q = questions.get(ans.get("question_id"))
        if q is None:
            continue
        right = q.correct_option
        is_correct = bool(right and ans.get("option_id") == right.id)

        level = q.jlpt_level
        bucket = per_level.setdefault(level, {"correct": 0, "asked": 0})
        bucket["asked"] += 1

        section = q.skill if q.skill in SECTIONS else "vocab"
        per_section[section]["asked"] += 1

        asked_total += 1
        if is_correct:
            correct_total += 1
            bucket["correct"] += 1
            per_section[section]["correct"] += 1

    level = estimate_level(per_level)
    sections = {
        s: round(100 * d["correct"] / d["asked"]) if d["asked"] else 0
        for s, d in per_section.items()
    }
    asked_by_section = {s: d["asked"] for s, d in per_section.items()}
    advice, lesson_slug = recommend(level, sections, profile, asked=asked_by_section)

    return {
        "jlpt_level": level,
        "cefr_level": JLPT_TO_CEFR.get(level, "A1"),
        "level_index": _level_index(level),
        "score": correct_total,
        "total": asked_total,
        "accuracy": round(100 * correct_total / asked_total) if asked_total else 0,
        "sections": sections,
        "sections_asked": asked_by_section,
        "section_labels": SECTION_LABELS,
        "per_level": {
            str(k): {**v, "accuracy": round(100 * v["correct"] / v["asked"])}
            for k, v in per_level.items() if v["asked"]
        },
        "advice": advice,
        "start_lesson": lesson_slug,
    }


def skills_from_sections(sections: dict) -> dict:
    """
    Пять навыков профиля (для радара в кабинете) из четырёх секций теста.
    «Письмо» выводится из лексики и чтения — отдельной секции для него в JLPT нет.
    """
    vocab = sections.get("vocab", 0)
    grammar = sections.get("grammar", 0)
    reading = sections.get("reading", 0)
    listening = sections.get("listening", 0)
    return {
        "vocab": vocab,
        "grammar": grammar,
        "reading": reading,
        "listening": listening,
        "writing": round((vocab + reading) / 2),
    }
