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


class JLPT(models.TextChoices):
    """Уровни JLPT + служебный «кана» для добуквенной ступени (Фаза 0)."""

    KANA = "KANA", "Кана (до N5)"
    N5 = "N5", "N5"
    N4 = "N4", "N4"
    N3 = "N3", "N3"
    N2 = "N2", "N2"
    N1 = "N1", "N1"


# Порядок уровней от простого к сложному — общий источник правды для
# адаптивного теста и сортировок. Индекс = «сложность» уровня.
JLPT_ORDER = [JLPT.KANA, JLPT.N5, JLPT.N4, JLPT.N3, JLPT.N2, JLPT.N1]

# Соответствие JLPT → CEFR (принятое сопоставление, используется в результате теста).
JLPT_TO_CEFR = {
    JLPT.KANA: "A0",
    JLPT.N5: "A1",
    JLPT.N4: "A2",
    JLPT.N3: "B1",
    JLPT.N2: "B2",
    JLPT.N1: "C1",
}


class Phase(models.TextChoices):
    """Фаза учебного плана. Порядок фаз = порядок прохождения курса."""

    SCRIPT = "script", "Фаза 0 · Азбуки"
    N5 = "n5", "Фаза 1 · N5 · Фундамент"
    N4 = "n4", "Фаза 2 · N4 · Расширение"
    N3 = "n3", "Фаза 3 · N3 · Мост"
    N2 = "n2", "Фаза 4 · N2 · Продвинутый"
    N1 = "n1", "Фаза 5 · N1 · Мастерство"


PHASE_ORDER = [Phase.SCRIPT, Phase.N5, Phase.N4, Phase.N3, Phase.N2, Phase.N1]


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
    jlpt_level = models.CharField(
        "уровень JLPT", max_length=4, choices=JLPT.choices, default=JLPT.N5,
        help_text="Определяет, на каком шаге адаптивного теста задаётся вопрос.",
    )
    prompt = models.TextField("формулировка")
    glyph = models.CharField("глиф (кана/кандзи)", max_length=40, blank=True)
    passage = models.TextField(
        "текст для чтения", blank=True,
        help_text="Абзац перед вопросом (для заданий на понимание прочитанного).",
    )
    audio_text = models.TextField(
        "текст для озвучки", blank=True,
        help_text="Реплика, которую студент слышит (синтез речи ja-JP), но не видит.",
    )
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
        indexes = [
            models.Index(fields=["kind", "is_published"]),
            models.Index(fields=["kind", "jlpt_level", "skill"]),
        ]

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
    phase = models.CharField(
        "фаза курса", max_length=8, choices=Phase.choices, default=Phase.SCRIPT,
        help_text="Ступень учебного плана: азбуки → N5 → N4 → N3 → N2 → N1.",
    )
    jlpt_level = models.CharField(
        "уровень JLPT", max_length=4, choices=JLPT.choices, default=JLPT.KANA
    )
    unit = models.CharField(
        "блок (юнит)", max_length=60, blank=True,
        help_text="Группа уроков внутри фазы, напр. «Хирагана» или «Частицы».",
    )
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
        GRAMMAR = "grammar", "Грамматика (разбор)"
        READING = "reading", "Чтение (текст + вопрос)"
        LISTENING = "listening", "Аудирование"
        OUTRO = "outro", "Завершение"

    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="steps", verbose_name="урок"
    )
    order = models.PositiveSmallIntegerField("порядок", default=0)
    step_type = models.CharField("тип шага", max_length=10, choices=StepType.choices)
    text = models.TextField("текст", blank=True)
    glyph = models.CharField("глиф", max_length=60, blank=True)
    romaji = models.CharField("ромадзи", max_length=60, blank=True)
    hint = models.CharField("подсказка", max_length=160, blank=True)
    kana_reward = models.PositiveSmallIntegerField("награда (знаков каны)", default=0)
    examples = models.JSONField(
        "примеры", default=list, blank=True,
        help_text='Список [{"jp": "…", "romaji": "…", "ru": "…"}] для разбора грамматики.',
    )
    question = models.ForeignKey(
        Question, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="lesson_steps", verbose_name="вопрос (для проверки)",
        help_text="Заполняется для шагов «Проверка», «Чтение» и «Аудирование».",
    )

    class Meta:
        verbose_name = "шаг урока"
        verbose_name_plural = "шаги урока"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.lesson.slug} · {self.order}. {self.get_step_type_display()}"


class KanaChar(models.Model):
    """Знак слоговой азбуки. Основа модуля «Хирагана / Катакана»."""

    class Script(models.TextChoices):
        HIRAGANA = "hiragana", "Хирагана"
        KATAKANA = "katakana", "Катакана"

    class Group(models.TextChoices):
        BASE = "base", "Основные (46)"
        DAKUTEN = "dakuten", "Озвончение ゛/゜"
        COMBO = "combo", "Сочетания ゃゅょ"

    char = models.CharField("знак", max_length=4)
    script = models.CharField("азбука", max_length=8, choices=Script.choices)
    group = models.CharField("группа", max_length=8, choices=Group.choices, default=Group.BASE)
    romaji = models.CharField("ромадзи", max_length=8)
    cyrillic = models.CharField("кириллицей", max_length=8, blank=True)
    row = models.CharField("ряд", max_length=8, blank=True,
                           help_text="Согласная ряда: a, k, s, t, n, h, m, y, r, w.")
    column = models.CharField("столбец (гласная)", max_length=4, blank=True)
    stroke_count = models.PositiveSmallIntegerField("черт", default=0)
    mnemonic = models.CharField("мнемоника", max_length=200, blank=True)
    order = models.PositiveSmallIntegerField("порядок", default=0)

    class Meta:
        verbose_name = "знак каны"
        verbose_name_plural = "кана (азбуки)"
        ordering = ["script", "order", "id"]
        unique_together = ("char", "script")

    def __str__(self):
        return f"{self.char} ({self.romaji})"


class VocabEntry(models.Model):
    """Словарная единица для карточек интервального повторения."""

    word = models.CharField("слово (кана)", max_length=40)
    kanji_form = models.CharField("запись кандзи", max_length=40, blank=True)
    romaji = models.CharField("ромадзи", max_length=60, blank=True)
    meaning = models.CharField("значение (рус.)", max_length=160)
    jlpt_level = models.CharField("уровень JLPT", max_length=4, choices=JLPT.choices,
                                  default=JLPT.N5)
    part_of_speech = models.CharField("часть речи", max_length=40, blank=True)
    example_jp = models.CharField("пример (яп.)", max_length=200, blank=True)
    example_ru = models.CharField("пример (рус.)", max_length=200, blank=True)
    topic = models.CharField("тема", max_length=40, blank=True)
    order = models.PositiveSmallIntegerField("порядок", default=0)
    is_published = models.BooleanField("опубликовано", default=True)

    class Meta:
        verbose_name = "слово"
        verbose_name_plural = "лексика"
        ordering = ["jlpt_level", "order", "id"]
        indexes = [models.Index(fields=["jlpt_level", "is_published"])]
        unique_together = ("word", "meaning")

    def __str__(self):
        return f"{self.kanji_form or self.word} — {self.meaning}"

    @property
    def display(self) -> str:
        return self.kanji_form or self.word


class KanjiEntry(models.Model):
    """Кандзи с чтениями, радикалами и мнемоникой (страница разбора знака)."""

    char = models.CharField("кандзи", max_length=2, unique=True)
    meaning = models.CharField("значение (рус.)", max_length=120)
    on_readings = models.CharField("оны (ON)", max_length=120, blank=True,
                                   help_text="Через запятую, катаканой.")
    kun_readings = models.CharField("куны (kun)", max_length=160, blank=True,
                                    help_text="Через запятую, хираганой.")
    jlpt_level = models.CharField("уровень JLPT", max_length=4, choices=JLPT.choices,
                                  default=JLPT.N5)
    stroke_count = models.PositiveSmallIntegerField("черт", default=0)
    radicals = models.JSONField(
        "радикалы", default=list, blank=True,
        help_text='[{"char": "言", "meaning": "речь"}, …] — разбор знака на части.',
    )
    mnemonic = models.TextField("мнемоника", blank=True,
                                help_text="История для запоминания (в духе WaniKani).")
    examples = models.JSONField(
        "слова со знаком", default=list, blank=True,
        help_text='[{"jp": "日本", "reading": "にほん", "ru": "Япония"}, …]',
    )
    grade = models.PositiveSmallIntegerField("класс школы", default=0)
    order = models.PositiveSmallIntegerField("порядок", default=0)
    is_published = models.BooleanField("опубликовано", default=True)

    class Meta:
        verbose_name = "кандзи"
        verbose_name_plural = "кандзи"
        ordering = ["jlpt_level", "order", "id"]
        indexes = [models.Index(fields=["jlpt_level", "is_published"])]

    def __str__(self):
        return f"{self.char} — {self.meaning}"


class GrammarPoint(models.Model):
    """Грамматическая конструкция с тегом JLPT — для раздела грамматики и SRS."""

    slug = models.SlugField("код", unique=True, max_length=60)
    pattern = models.CharField("конструкция", max_length=80,
                               help_text="Напр.: ～たことがある")
    title = models.CharField("название", max_length=120)
    jlpt_level = models.CharField("уровень JLPT", max_length=4, choices=JLPT.choices,
                                  default=JLPT.N5)
    meaning = models.CharField("значение", max_length=200)
    formation = models.CharField("образование", max_length=200, blank=True,
                                 help_text="Напр.: гл. в た-форме + ことがある")
    explanation = models.TextField("пояснение", blank=True)
    examples = models.JSONField(
        "примеры", default=list, blank=True,
        help_text='[{"jp": "…", "romaji": "…", "ru": "…"}, …]',
    )
    topic = models.CharField("тема", max_length=40, blank=True)
    order = models.PositiveSmallIntegerField("порядок", default=0)
    is_published = models.BooleanField("опубликовано", default=True)

    class Meta:
        verbose_name = "грамматика"
        verbose_name_plural = "грамматика"
        ordering = ["jlpt_level", "order", "id"]
        indexes = [models.Index(fields=["jlpt_level", "is_published"])]

    def __str__(self):
        return f"{self.pattern} ({self.jlpt_level})"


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
