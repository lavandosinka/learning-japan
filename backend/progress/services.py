"""
Сервис-слой прогресса: вся бизнес-логика геймификации в одном месте.
Вьюхи остаются тонкими и только вызывают эти функции в транзакциях.
"""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from accounts.models import KANA_TOTAL, SKILL_FIELDS
from content.models import Achievement, Lesson, Question, Spirit, Test
from .models import ActivityLog, LessonProgress, PlacementResult, StudentAchievement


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
def _touch_streak(profile):
    """Обновляет серию дней по факту активности сегодня."""
    today = timezone.localdate()
    last = profile.last_active_date
    if last == today:
        return
    if last == today - timedelta(days=1):
        profile.streak += 1
    else:
        profile.streak = 1
    profile.last_active_date = today


def award_xp(profile, amount, activity_type, detail=""):
    """Начисляет XP, обновляет серию и пишет событие в ленту."""
    _touch_streak(profile)
    profile.xp += int(amount)
    profile.save()
    ActivityLog.objects.create(
        profile=profile, activity_type=activity_type, detail=detail[:200], xp=int(amount)
    )


# выбор духа
def spirit_for_score(score):
    """Дух с наибольшим threshold ≤ score."""
    return (
        Spirit.objects.filter(threshold__lte=score).order_by("-threshold").first()
        or Spirit.objects.order_by("threshold").first()
    )


# placement
@transaction.atomic
def apply_placement(profile, test: Test, answers: list[dict]):
    """
    answers: [{"question_id": int, "option_id": int}, ...]
    Считает балл, профиль навыков, присваивает духа, сохраняет результат.
    Возвращает dict с результатом (под контракт API).
    """
    # Допустимые вопросы теста + их правильные варианты
    items = test.items.select_related("question").all()
    questions = {it.question_id: it.question for it in items}

    per_skill = {f: {"c": 0, "t": 0} for f in SKILL_FIELDS}
    score = 0
    for ans in answers:
        q = questions.get(ans.get("question_id"))
        if not q:
            continue
        correct = q.correct_option
        skill = q.skill if q.skill in per_skill else "vocab"
        per_skill[skill]["t"] += 1
        if correct and ans.get("option_id") == correct.id:
            score += 1
            per_skill[skill]["c"] += 1

    total = len(questions)
    # Навыки: базовый 15 + до 85 по доле правильных (как во фронтенде)
    skills = {}
    for f in SKILL_FIELDS:
        d = per_skill[f]
        skills[f] = round(15 + 85 * (d["c"] / d["t"])) if d["t"] else 15

    spirit = spirit_for_score(score)
    profile.spirit = spirit
    profile.set_skills(skills)
    profile.placement_completed = True
    award_xp(profile, score * 15, "Тест",
             f"Уровень: {spirit.name if spirit else '—'} ({score}/{total})")

    PlacementResult.objects.create(
        profile=profile, test=test, spirit=spirit,
        score=score, total=total, skills_snapshot=skills,
    )
    return {"score": score, "total": total, "xp_awarded": score * 15,
            "spirit": spirit, "skills": skills,
            "new_achievements": check_achievements(profile)}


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
    profile.xp = 0
    profile.streak = 0
    profile.last_active_date = None
    profile.kana_learned = 0
    profile.placement_completed = False
    profile.spirit = None
    for f in SKILL_FIELDS:
        setattr(profile, f"skill_{f}", 0)
    profile.save()
