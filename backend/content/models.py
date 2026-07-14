"""
Контентные модели (CMS): духи-уровни, вопросы/варианты, тесты, уроки и шаги.
Вопрос унифицирован: обслуживает placement-тест, тренажёр и проверки уроков.
"""
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

SKILL_CHOICES = [
    ("reading", "Чтение"),
    ("writing", "Письмо"),
    ("listening", "Аудирование"),
    ("grammar", "Грамматика"),
    ("vocab", "Словарь"),
]


class Spirit(models.Model):
    """Дух-проводник: уровень-классификатор по результату теста."""

    code = models.SlugField("код", unique=True, max_length=40)
    kanji = models.CharField("кандзи", max_length=4)
    emoji = models.CharField("эмодзи", max_length=8, blank=True)
    name = models.CharField("название", max_length=60)
    romaji = models.CharField("ромадзи", max_length=60, blank=True)
    level_label = models.CharField("уровень (метка)", max_length=40, blank=True)
    color = models.CharField("цвет (HEX)", max_length=7, default="#d7382a")
    threshold = models.PositiveSmallIntegerField(
        "порог (мин. балл)", default=0,
        help_text="Минимальный балл теста для присвоения этого духа.",
    )
    motto = models.TextField("девиз", blank=True)
    advice = models.TextField("совет", blank=True)
    order = models.PositiveSmallIntegerField("порядок", default=0)

    class Meta:
        verbose_name = "дух-уровень"
        verbose_name_plural = "духи-уровни"
        ordering = ["order", "threshold"]

    def __str__(self):
        return f"{self.kanji} {self.name}"


class Question(models.Model):
    """Унифицированный вопрос с вариантами ответа."""

    class Kind(models.TextChoices):
        PLACEMENT = "PLACEMENT", "Вводный тест"
        TRAINER = "TRAINER", "Тренажёр"
        LESSON = "LESSON", "Урок (проверка)"

    kind = models.CharField("тип", max_length=10, choices=Kind.choices, default=Kind.TRAINER)
    category = models.CharField(
        "категория (тег)", max_length=40, blank=True,
        help_text="Напр.: Кана, Слова, Кандзи, Грамматика, Числа, Фразы.",
    )
    skill = models.CharField("навык", max_length=10, choices=SKILL_CHOICES, default="vocab")
    prompt = models.TextField("формулировка")
    glyph = models.CharField("глиф (кана/кандзи)", max_length=40, blank=True)
    explanation = models.TextField("пояснение", blank=True)
    difficulty = models.PositiveSmallIntegerField(
        "сложность", default=1, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    is_published = models.BooleanField("опубликован", default=True)
    order = models.PositiveSmallIntegerField("порядок", default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "вопрос"
        verbose_name_plural = "вопросы"
        ordering = ["order", "id"]
        indexes = [models.Index(fields=["kind", "is_published"])]

    def __str__(self):
        return f"[{self.get_kind_display()}] {self.prompt[:50]}"

    @property
    def correct_option(self):
        return self.options.filter(is_correct=True).first()

    def clean(self):
        # Инвариант проверяется в формсете админки; тут дублирующая проверка.
        if self.pk and self.options.filter(is_correct=True).count() > 1:
            raise ValidationError("У вопроса должен быть ровно один правильный вариант.")


class AnswerOption(models.Model):
    """Вариант ответа. Инвариант: ровно один правильный на вопрос."""

    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="options", verbose_name="вопрос"
    )
    text = models.CharField("текст", max_length=120)
    is_correct = models.BooleanField("правильный", default=False)
    order = models.PositiveSmallIntegerField("порядок", default=0)

    class Meta:
        verbose_name = "вариант ответа"
        verbose_name_plural = "варианты ответа"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{'✓ ' if self.is_correct else ''}{self.text}"


class Test(models.Model):
    """Набор вопросов теста (placement — slug='placement')."""

    slug = models.SlugField("код", unique=True, max_length=40)
    title = models.CharField("название", max_length=120)
    description = models.TextField("описание", blank=True)
    is_active = models.BooleanField("активен", default=True)
    questions = models.ManyToManyField(
        Question, through="TestItem", related_name="tests", verbose_name="вопросы"
    )

    class Meta:
        verbose_name = "тест"
        verbose_name_plural = "тесты"

    def __str__(self):
        return self.title


class TestItem(models.Model):
    """Вопрос в составе теста (с порядком)."""

    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="items",
                             verbose_name="тест")
    question = models.ForeignKey(Question, on_delete=models.CASCADE,
                                 related_name="test_items", verbose_name="вопрос")
    order = models.PositiveSmallIntegerField("порядок", default=0)

    class Meta:
        verbose_name = "вопрос теста"
        verbose_name_plural = "вопросы теста"
        ordering = ["order", "id"]
        unique_together = ("test", "question")

    def __str__(self):
        return f"{self.test.slug} · {self.question_id}"


class Lesson(models.Model):
    """Интерактивный урок."""

    slug = models.SlugField("код", unique=True, max_length=40)
    kanji = models.CharField("кандзи-символ", max_length=4)
    title = models.CharField("название", max_length=120)
    subtitle = models.CharField("подзаголовок", max_length=120, blank=True)
    description = models.TextField("описание", blank=True)
    minutes = models.PositiveSmallIntegerField("длительность, мин", default=5)
    xp_reward = models.PositiveSmallIntegerField("награда XP", default=40)
    accent_color = models.CharField("акцентный цвет (HEX)", max_length=7, default="#d7382a")
    order = models.PositiveSmallIntegerField("порядок", default=0)
    is_published = models.BooleanField("опубликован", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "урок"
        verbose_name_plural = "уроки"
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    @property
    def total_kana_reward(self) -> int:
        return sum(s.kana_reward for s in self.steps.all())


class LessonStep(models.Model):
    """Шаг урока: вступление / карточка / проверка / завершение."""

    class StepType(models.TextChoices):
        INTRO = "intro", "Вступление"
        FLASH = "flash", "Карточка"
        QUIZ = "quiz", "Проверка"
        OUTRO = "outro", "Завершение"

    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="steps", verbose_name="урок"
    )
    order = models.PositiveSmallIntegerField("порядок", default=0)
    step_type = models.CharField("тип шага", max_length=8, choices=StepType.choices)
    text = models.TextField("текст", blank=True)
    glyph = models.CharField("глиф", max_length=60, blank=True)
    romaji = models.CharField("ромадзи", max_length=60, blank=True)
    hint = models.CharField("подсказка", max_length=160, blank=True)
    kana_reward = models.PositiveSmallIntegerField("награда (знаков каны)", default=0)
    question = models.ForeignKey(
        Question, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="lesson_steps", verbose_name="вопрос (для проверки)",
        help_text="Заполняется только для шага типа «Проверка».",
    )

    class Meta:
        verbose_name = "шаг урока"
        verbose_name_plural = "шаги урока"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.lesson.slug} · {self.order}. {self.get_step_type_display()}"


class Achievement(models.Model):
    """Достижение (каталог). Условие проверяется по метрике профиля студента."""

    class Cond(models.TextChoices):
        PLACEMENT = "PLACEMENT", "Пройден вводный тест"
        XP = "XP", "Набрано XP (всего)"
        STREAK = "STREAK", "Серия дней подряд"
        LESSONS = "LESSONS", "Пройдено уроков"
        KANA = "KANA", "Освоено знаков каны"
        TRAINER = "TRAINER", "Верных ответов в тренажёре"
        SKILL = "SKILL", "Общий прогресс, %"

    code = models.SlugField("код", unique=True, max_length=40)
    name = models.CharField("название", max_length=80)
    description = models.CharField("описание", max_length=160, blank=True)
    kanji = models.CharField("кандзи-символ", max_length=4)
    emoji = models.CharField("эмодзи", max_length=8, blank=True)
    color = models.CharField("цвет (HEX)", max_length=7, default="#c19a4b")
    condition_type = models.CharField("условие", max_length=10, choices=Cond.choices)
    threshold = models.PositiveIntegerField(
        "порог", default=1, help_text="Значение метрики, при котором достижение выдаётся."
    )
    order = models.PositiveSmallIntegerField("порядок", default=0)
    is_active = models.BooleanField("активно", default=True)

    class Meta:
        verbose_name = "достижение"
        verbose_name_plural = "достижения"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.kanji} {self.name}"
