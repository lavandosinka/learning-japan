"""Модели аккаунтов: студент (User) и его учебный профиль (StudentProfile)."""
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

SKILL_FIELDS = ("reading", "writing", "listening", "grammar", "vocab")
# Полная слоговая азбука: 46 хираганы + 46 катаканы.
KANA_TOTAL = 92


class User(AbstractUser):
    """Студент платформы. Email обязателен и уникален."""

    email = models.EmailField("email", unique=True)
    display_name = models.CharField("отображаемое имя", max_length=80, blank=True)

    REQUIRED_FIELDS = ["email"]  # помимо username при createsuperuser

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return self.display_name or self.username


def _skill_field(label):
    return models.PositiveSmallIntegerField(
        label, default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )


class StudentProfile(models.Model):
    """Денормализованные агрегаты обучения студента (для дашборда и геймификации)."""

    user = models.OneToOneField(
        "accounts.User", on_delete=models.CASCADE, related_name="profile",
        verbose_name="студент",
    )
    spirit = models.ForeignKey(
        "content.Spirit", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="profiles", verbose_name="дух-проводник",
    )
    xp = models.PositiveIntegerField("опыт (XP)", default=0)
    streak = models.PositiveIntegerField("серия дней", default=0)
    last_active_date = models.DateField("последняя активность", null=True, blank=True)
    kana_learned = models.PositiveSmallIntegerField(
        "освоено каны", default=0, validators=[MaxValueValidator(KANA_TOTAL)]
    )

    skill_reading = _skill_field("навык: чтение")
    skill_writing = _skill_field("навык: письмо")
    skill_listening = _skill_field("навык: аудирование")
    skill_grammar = _skill_field("навык: грамматика")
    skill_vocab = _skill_field("навык: словарь")

    placement_completed = models.BooleanField("тест пройден", default=False)
    jlpt_level = models.CharField(
        "уровень JLPT", max_length=4, blank=True,
        help_text="Определяется вводным тестом: N5…N1 (или KANA до N5).",
    )
    cefr_level = models.CharField("уровень CEFR", max_length=4, blank=True)

    # Дневная цель и «заморозка» серии (одна в неделю, как у Duolingo).
    daily_goal = models.PositiveSmallIntegerField("дневная цель, XP", default=50)
    daily_xp = models.PositiveIntegerField("XP за сегодня", default=0)
    daily_xp_date = models.DateField("день дневного счётчика", null=True, blank=True)
    streak_freezes = models.PositiveSmallIntegerField("заморозок серии", default=1)
    streak_freeze_granted = models.DateField("заморозка выдана", null=True, blank=True)
    best_streak = models.PositiveIntegerField("рекорд серии", default=0)

    created_at = models.DateTimeField("создан", auto_now_add=True)
    updated_at = models.DateTimeField("обновлён", auto_now=True)

    class Meta:
        verbose_name = "профиль студента"
        verbose_name_plural = "профили студентов"

    def __str__(self):
        return f"Профиль · {self.user}"

    # доменные помощники
    @property
    def skills(self) -> dict:
        return {f: getattr(self, f"skill_{f}") for f in SKILL_FIELDS}

    def set_skills(self, mapping: dict):
        for f in SKILL_FIELDS:
            if f in mapping:
                setattr(self, f"skill_{f}", max(0, min(100, int(mapping[f]))))

    @property
    def overall_percent(self) -> int:
        return round(sum(self.skills.values()) / (len(SKILL_FIELDS) * 100) * 100)
