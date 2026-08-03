"""
Сервис-слой прогресса: вся бизнес-логика геймификации в одном месте.
Вьюхи остаются тонкими и только вызывают эти функции в транзакциях.
"""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from accounts.models import KANA_TOTAL, SKILL_FIELDS
from content.models import Achievement, Lesson, Question, Spirit, Test

from . import placement as placement_module
from . import srs
from .models import ActivityLog, LessonProgress, PlacementResult, SrsCard, StudentAchievement


# достижения
def _achievement_metric(profile, ctype):
    """Текущее значение метрики профиля для условия достижения."""
    if ctype == Achievement.Cond.PLACEMENT:
        return 1 if profile.placement_completed else 0
    if ctype == Achievement.Cond.XP:
        return profile.xp
    if ctype == Achievement.Cond.STREAK:
        return profile.streak
    if ctype == Achievement.Cond.LESSONS:
        return profile.lesson_progress.filter(
            status=LessonProgress.Status.COMPLETED).count()
    if ctype == Achievement.Cond.KANA:
        return profile.kana_learned
    if ctype == Achievement.Cond.TRAINER:
        return profile.activity.filter(activity_type="Тренажёр").count()
    if ctype == Achievement.Cond.SKILL:
        return profile.overall_percent
    return 0


def check_achievements(profile):
    """Выдаёт все достижения, условие которых выполнено и которые ещё не получены.
    Возвращает список свежеполученных объектов Achievement (для уведомления)."""
    earned = set(profile.achievements.values_list("achievement__code", flat=True))
    new = []
    for a in Achievement.objects.filter(is_active=True):
        if a.code in earned:
            continue
        if _achievement_metric(profile, a.condition_type) >= a.threshold:
            StudentAchievement.objects.create(profile=profile, achievement=a)
            new.append(a)
    return new


# серия (streak)
def _grant_weekly_freeze(profile, today):
    """Раз в 7 дней студент получает одну «заморозку» серии (максимум 2 в запасе)."""
    granted = profile.streak_freeze_granted
    if granted is None or (today - granted).days >= 7:
        profile.streak_freezes = min(2, profile.streak_freezes + 1)
        profile.streak_freeze_granted = today


def _touch_streak(profile):
    """
    Обновляет серию дней по факту активности сегодня.
    Пропуск ровно одного дня гасится «заморозкой», если она есть в запасе.
    """
    today = timezone.localdate()
    last = profile.last_active_date
    _grant_weekly_freeze(profile, today)

    if last == today:
        return None
    used_freeze = False
    if last is None:
        profile.streak = 1
    elif last == today - timedelta(days=1):
        profile.streak += 1
    elif last == today - timedelta(days=2) and profile.streak_freezes > 0:
        # Пропущен один день — списываем заморозку и сохраняем серию.
        profile.streak_freezes -= 1
        profile.streak += 1
        used_freeze = True
    else:
        profile.streak = 1

    profile.best_streak = max(profile.best_streak, profile.streak)
    profile.last_active_date = today
    return "freeze" if used_freeze else None


def _touch_daily(profile, amount):
    """Дневной счётчик XP для кольца прогресса на дашборде."""
    today = timezone.localdate()
    if profile.daily_xp_date != today:
        profile.daily_xp_date = today
        profile.daily_xp = 0
    profile.daily_xp += max(0, int(amount))


def award_xp(profile, amount, activity_type, detail=""):
    """Начисляет XP, обновляет серию и дневную цель, пишет событие в ленту."""
    freeze = _touch_streak(profile)
    _touch_daily(profile, amount)
    profile.xp += int(amount)
    profile.save()
    ActivityLog.objects.create(
        profile=profile, activity_type=activity_type, detail=detail[:200], xp=int(amount)
    )
    return freeze


# выбор духа
def spirit_for_score(score):
    """Дух с наибольшим threshold ≤ score."""
    return (
        Spirit.objects.filter(threshold__lte=score).order_by("-threshold").first()
        or Spirit.objects.order_by("threshold").first()
    )


# placement
# Дух-проводник по определённому уровню JLPT (духи остались образной шкалой уровня).
SPIRIT_BY_LEVEL = {
    "KANA": "sparrow", "N5": "fox", "N4": "crane",
    "N3": "tiger", "N2": "dragon", "N1": "dragon",
}


def spirit_for_level(level):
    """Дух по коду уровня; при отсутствии — падаем обратно на шкалу порогов."""
    code = SPIRIT_BY_LEVEL.get(str(level))
    return (
        Spirit.objects.filter(code=code).first()
        or Spirit.objects.order_by("threshold").first()
    )


@transaction.atomic
def apply_placement(profile, answers: list, test: Test = None):
    """
    answers: [{"question_id": int, "option_id": int}, …] — трасса адаптивного теста.
    Считает уровень JLPT/CEFR, разбивку по секциям, навыки и духа-проводника.
    """
    result = placement_module.score(answers, profile=profile)
    skills = placement_module.skills_from_sections(result["sections"])

    spirit = spirit_for_level(result["jlpt_level"])
    profile.spirit = spirit
    profile.set_skills(skills)
    profile.placement_completed = True
    profile.jlpt_level = result["jlpt_level"]
    profile.cefr_level = result["cefr_level"]

    # Награда растёт с уровнем: за N2 логично получить больше, чем за кану.
    xp = 40 + result["level_index"] * 30 + result["score"] * 5
    award_xp(profile, xp, "Тест",
             f"Уровень {result['jlpt_level']} · {result['score']}/{result['total']}")

    PlacementResult.objects.create(
        profile=profile, test=test, spirit=spirit,
        score=result["score"], total=result["total"], skills_snapshot=skills,
        jlpt_level=result["jlpt_level"], cefr_level=result["cefr_level"],
        sections_snapshot=result["sections"],
    )
    return {
        **result,
        "xp_awarded": xp,
        "spirit": spirit,
        "skills": skills,
        "new_achievements": check_achievements(profile),
    }


# уроки
# Какие навыки слегка повышает завершение урока (по слагу курса).
LESSON_SKILL_BUMP = {
    "hiragana-1": ["reading", "writing"],
    "hiragana-2": ["reading", "writing"],
    "hiragana-dakuten": ["reading", "writing"],
    "katakana-1": ["reading", "writing"],
    "katakana-2": ["reading", "writing"],
    "greetings": ["vocab", "listening"],
    "self-intro": ["vocab", "listening"],
    "numbers": ["vocab", "listening"],
    "numbers-big": ["vocab", "grammar"],
    "time-days": ["vocab", "listening"],
    "family": ["vocab"],
    "food": ["vocab"],
    "colors": ["vocab"],
    "verbs": ["vocab", "grammar"],
    "adjectives": ["vocab", "grammar"],
    "particles": ["grammar", "reading"],
}
# Урок без явной записи всё равно немного повышает словарь.
DEFAULT_BUMP = ["vocab"]


@transaction.atomic
def complete_lesson(profile, lesson: Lesson, mistakes: int = 0):
    """Отмечает урок завершённым, начисляет XP, кану и прирост навыков."""
    progress, _ = LessonProgress.objects.get_or_create(profile=profile, lesson=lesson)
    first_completion = progress.status != LessonProgress.Status.COMPLETED

    progress.status = LessonProgress.Status.COMPLETED
    progress.mistakes = mistakes
    progress.completed_at = timezone.now()

    if first_completion:
        progress.xp_awarded = lesson.xp_reward
        award_xp(profile, lesson.xp_reward, "Урок", lesson.title)
        # Кана
        kana = lesson.total_kana_reward
        if kana:
            profile.kana_learned = min(KANA_TOTAL, profile.kana_learned + kana)
        # Навыки
        for f in LESSON_SKILL_BUMP.get(lesson.slug, DEFAULT_BUMP):
            attr = f"skill_{f}"
            setattr(profile, attr, min(100, getattr(profile, attr) + 6))
        profile.save()
    progress.save()

    return {
        "lesson": lesson.slug,
        "status": progress.status,
        "xp_awarded": progress.xp_awarded if first_completion else 0,
        "first_completion": first_completion,
        "profile": {
            "xp": profile.xp,
            "streak": profile.streak,
            "kana_learned": profile.kana_learned,
            "lessons_completed": profile.lesson_progress.filter(
                status=LessonProgress.Status.COMPLETED
            ).count(),
        },
        "new_achievements": check_achievements(profile),
    }


# тренажёр
@transaction.atomic
def answer_trainer(profile, question: Question, option_id: int):
    """Проверяет ответ, начисляет XP за верный, обновляет серию."""
    correct = question.correct_option
    is_correct = bool(correct and option_id == correct.id)
    new_ach = []
    if is_correct:
        award_xp(profile, 5, "Тренажёр", question.prompt)
        new_ach = check_achievements(profile)
    return {
        "correct": is_correct,
        "correct_option_id": correct.id if correct else None,
        "xp_awarded": 5 if is_correct else 0,
        "xp_total": profile.xp,
        "streak": profile.streak,
        "new_achievements": new_ach,
    }


# дашборд
def weekly_activity(profile):
    """XP по дням за последние 7 дней (пн..вс по позициям, как во фронтенде)."""
    labels = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    sums = {d: 0 for d in days}
    start = days[0]
    for log in profile.activity.filter(created_at__date__gte=start):
        d = timezone.localtime(log.created_at).date()
        if d in sums:
            sums[d] += log.xp
    return [{"day": labels[i], "xp": sums[days[i]]} for i in range(7)]


@transaction.atomic
def reset_progress(profile):
    """Полный сброс прогресса студента к началу пути."""
    profile.activity.all().delete()
    profile.lesson_progress.all().delete()
    profile.placement_results.all().delete()
    profile.achievements.all().delete()
    profile.srs_cards.all().delete()
    profile.xp = 0
    profile.streak = 0
    profile.best_streak = 0
    profile.last_active_date = None
    profile.kana_learned = 0
    profile.placement_completed = False
    profile.jlpt_level = ""
    profile.cefr_level = ""
    profile.daily_xp = 0
    profile.daily_xp_date = None
    profile.streak_freezes = 1
    profile.streak_freeze_granted = None
    profile.spirit = None
    for f in SKILL_FIELDS:
        setattr(profile, f"skill_{f}", 0)
    profile.save()


# уровни XP
# Ступень N требует 100·N XP сверх предыдущей: 100, 300, 600, 1000, …
def xp_level(xp: int) -> dict:
    """Игровой уровень по общему XP: номер, прогресс до следующего и границы."""
    level, spent, need = 1, 0, 100
    while xp >= spent + need:
        spent += need
        level += 1
        need = 100 * level
    return {
        "level": level,
        "into_level": xp - spent,
        "level_span": need,
        "percent": round(100 * (xp - spent) / need) if need else 0,
        "next_at": spent + need,
    }


# SRS
@transaction.atomic
def review_card(profile, deck: str, item_id: int, grade: str):
    """Повторение карточки: SM-2 + XP за верный ответ + серия."""
    result = srs.review(profile, deck, item_id, grade)
    xp = 0
    new_ach = []
    if result["correct"]:
        # «Легко» на давно знакомой карточке даёт меньше, чем честное «хорошо».
        xp = 3 if result["repetitions"] > 3 else 5
        award_xp(profile, xp, "Повторение", f"{deck} · карточка #{item_id}")
        new_ach = check_achievements(profile)
    result["xp_awarded"] = xp
    result["xp_total"] = profile.xp
    result["new_achievements"] = new_ach
    return result
