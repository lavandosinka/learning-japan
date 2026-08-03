"""Модели прогресса студента: результаты теста, прогресс уроков, лента активности, SRS."""
from django.db import models
from django.utils import timezone


class PlacementResult(models.Model):
    """Снимок результата вводного теста."""

    profile = models.ForeignKey(
        "accounts.StudentProfile", on_delete=models.CASCADE,
        related_name="placement_results", verbose_name="профиль",
    )
    test = models.ForeignKey(
        "content.Test", on_delete=models.SET_NULL, null=True, verbose_name="тест"
    )
    spirit = models.ForeignKey(
        "content.Spirit", on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="итоговый дух",
    )
    score = models.PositiveSmallIntegerField("балл", default=0)
    total = models.PositiveSmallIntegerField("всего вопросов", default=0)
    skills_snapshot = models.JSONField("профиль навыков (снимок)", default=dict, blank=True)
    jlpt_level = models.CharField("уровень JLPT", max_length=4, blank=True)
    cefr_level = models.CharField("уровень CEFR", max_length=4, blank=True)
    sections_snapshot = models.JSONField(
        "разбивка по секциям (снимок)", default=dict, blank=True,
        help_text="Точность по vocab / grammar / reading / listening, %.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "результат теста"
        verbose_name_plural = "результаты теста"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.profile.user} · {self.score}/{self.total}"


class LessonProgress(models.Model):
    """Прогресс прохождения урока студентом."""

    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Не начат"
        IN_PROGRESS = "in_progress", "В процессе"
        COMPLETED = "completed", "Завершён"

    profile = models.ForeignKey(
        "accounts.StudentProfile", on_delete=models.CASCADE,
        related_name="lesson_progress", verbose_name="профиль",
    )
    lesson = models.ForeignKey(
        "content.Lesson", on_delete=models.CASCADE,
        related_name="progress", verbose_name="урок",
    )
    status = models.CharField(
        "статус", max_length=12, choices=Status.choices, default=Status.NOT_STARTED
    )
    mistakes = models.PositiveSmallIntegerField("ошибок", default=0)
    xp_awarded = models.PositiveSmallIntegerField("начислено XP", default=0)
    completed_at = models.DateTimeField("завершён", null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "прогресс по уроку"
        verbose_name_plural = "прогресс по урокам"
        unique_together = ("profile", "lesson")
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.profile.user} · {self.lesson.slug} · {self.get_status_display()}"


class ActivityLog(models.Model):
    """Лента событий для кабинета."""

    profile = models.ForeignKey(
        "accounts.StudentProfile", on_delete=models.CASCADE,
        related_name="activity", verbose_name="профиль",
    )
    activity_type = models.CharField("тип", max_length=40)
    detail = models.CharField("описание", max_length=200, blank=True)
    xp = models.IntegerField("XP", default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "событие активности"
        verbose_name_plural = "лента активности"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.profile.user} · {self.activity_type} · +{self.xp}"


class SrsCard(models.Model):
    """
    Карточка интервального повторения (алгоритм SM-2).

    Одна запись = одна пара «студент × изучаемый элемент». Элемент задан парой
    (deck, item_id): обобщённая ссылка вместо четырёх почти одинаковых таблиц.
    """

    class Deck(models.TextChoices):
        VOCAB = "vocab", "Лексика"
        KANJI = "kanji", "Кандзи"
        KANA = "kana", "Кана"
        GRAMMAR = "grammar", "Грамматика"

    class State(models.TextChoices):
        NEW = "new", "Новая"
        LEARNING = "learning", "Изучается"
        REVIEW = "review", "На повторении"

    profile = models.ForeignKey(
        "accounts.StudentProfile", on_delete=models.CASCADE,
        related_name="srs_cards", verbose_name="профиль",
    )
    deck = models.CharField("колода", max_length=8, choices=Deck.choices)
    item_id = models.PositiveIntegerField("id элемента")

    state = models.CharField("состояние", max_length=8, choices=State.choices,
                             default=State.NEW)
    # SM-2: коэффициент лёгкости не опускается ниже 1.3.
    ease = models.FloatField("коэффициент лёгкости", default=2.5)
    interval_days = models.PositiveIntegerField("интервал, дней", default=0)
    repetitions = models.PositiveSmallIntegerField("успешных повторений подряд", default=0)
    lapses = models.PositiveSmallIntegerField("срывов", default=0)
    reviews = models.PositiveIntegerField("всего повторений", default=0)
    due_at = models.DateTimeField("следующее повторение", default=timezone.now)
    last_reviewed_at = models.DateTimeField("последнее повторение", null=True, blank=True)

    class Meta:
        verbose_name = "SRS-карточка"
        verbose_name_plural = "SRS-карточки"
        unique_together = ("profile", "deck", "item_id")
        ordering = ["due_at", "id"]
        indexes = [models.Index(fields=["profile", "deck", "due_at"])]

    def __str__(self):
        return f"{self.profile.user} · {self.deck}#{self.item_id} · {self.get_state_display()}"

    @property
    def is_due(self) -> bool:
        return self.due_at <= timezone.now()


class StudentAchievement(models.Model):
    """Факт получения достижения студентом."""

    profile = models.ForeignKey(
        "accounts.StudentProfile", on_delete=models.CASCADE,
        related_name="achievements", verbose_name="профиль",
    )
    achievement = models.ForeignKey(
        "content.Achievement", on_delete=models.CASCADE,
        related_name="earned_by", verbose_name="достижение",
    )
    earned_at = models.DateTimeField("получено", auto_now_add=True)

    class Meta:
        verbose_name = "полученное достижение"
        verbose_name_plural = "полученные достижения"
        unique_together = ("profile", "achievement")
        ordering = ["-earned_at"]

    def __str__(self):
        return f"{self.profile.user} · {self.achievement.name}"
