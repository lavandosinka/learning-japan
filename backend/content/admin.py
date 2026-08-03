"""
Админка контента (CMS): духи, вопросы+варианты, тесты, уроки+шаги.
Включает валидацию «ровно один правильный вариант», цветные бейджи и inline-редактирование.
"""
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet
from django.utils.html import format_html

from .models import (
    Achievement,
    AnswerOption,
    GrammarPoint,
    KanaChar,
    KanjiEntry,
    Lesson,
    LessonStep,
    Question,
    Spirit,
    Test,
    TestItem,
    VocabEntry,
)


def _level_badge(level):
    """Цветной бейдж уровня JLPT — общий для всех каталогов."""
    colors = {"KANA": "#9a8c98", "N5": "#7e8d3a", "N4": "#1f4e6b",
              "N3": "#c19a4b", "N2": "#d7382a", "N1": "#4a2a6b"}
    return format_html(
        '<span style="background:{};color:#fff;padding:2px 10px;border-radius:999px;'
        'font-size:12px;font-weight:600">{}</span>', colors.get(level, "#888"), level
    )


# общие помощники
def _bool_badge(value, yes="Да", no="Нет"):
    color = "#7e8d3a" if value else "#9a8c98"
    return format_html(
        '<span style="background:{};color:#fff;padding:2px 10px;border-radius:999px;'
        'font-size:12px;font-weight:600">{}</span>', color, yes if value else no
    )


def _swatch(hex_color):
    return format_html(
        '<span class="k-swatch" style="background:{}"></span><code>{}</code>',
        hex_color, hex_color,
    )


@admin.action(description="Опубликовать выбранное")
def make_published(modeladmin, request, queryset):
    queryset.update(is_published=True)


@admin.action(description="Снять с публикации")
def make_unpublished(modeladmin, request, queryset):
    queryset.update(is_published=False)


# Достижения и духи
@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ("order", "glyph_name", "condition_type", "threshold",
                    "color_swatch", "active_badge")
    list_display_links = ("glyph_name",)
    list_editable = ("threshold",)
    list_filter = ("condition_type", "is_active")
    search_fields = ("name", "code", "description")
    ordering = ("order",)
    fieldsets = (
        (None, {"fields": (("code", "order"), ("kanji", "emoji"), "name", "description")}),
        ("Условие выдачи", {"fields": (("condition_type", "threshold"),)}),
        ("Оформление", {"fields": ("color", "is_active")}),
    )

    @admin.display(description="Достижение")
    def glyph_name(self, obj):
        return format_html('<span class="k-glyph">{}</span> {} {}',
                           obj.kanji, obj.emoji, obj.name)

    @admin.display(description="Цвет")
    def color_swatch(self, obj):
        return _swatch(obj.color)

    @admin.display(description="Активно")
    def active_badge(self, obj):
        return _bool_badge(obj.is_active)


@admin.register(Spirit)
class SpiritAdmin(admin.ModelAdmin):
    list_display = ("order", "glyph_name", "level_label", "threshold", "color_swatch")
    list_display_links = ("glyph_name",)
    list_editable = ("threshold",)
    ordering = ("order",)
    search_fields = ("name", "code", "level_label")
    fieldsets = (
        (None, {"fields": (("code", "order"), ("kanji", "emoji"), ("name", "romaji"),
                           "level_label")}),
        ("Оформление", {"fields": ("color",)}),
        ("Тексты", {"fields": ("threshold", "motto", "advice")}),
    )

    @admin.display(description="Дух")
    def glyph_name(self, obj):
        return format_html('<span class="k-glyph">{}</span> {} {}',
                           obj.kanji, obj.emoji, obj.name)

    @admin.display(description="Цвет")
    def color_swatch(self, obj):
        return _swatch(obj.color)


# Question + Options
class AnswerOptionFormSet(BaseInlineFormSet):
    """Валидация инварианта: ровно один правильный вариант."""

    def clean(self):
        super().clean()
        correct = 0
        active = 0
        for form in self.forms:
            if not hasattr(form, "cleaned_data"):
                continue
            cd = form.cleaned_data
            if not cd or cd.get("DELETE"):
                continue
            active += 1
            if cd.get("is_correct"):
                correct += 1
        if active and correct != 1:
            raise ValidationError(
                "У вопроса должен быть ровно один правильный вариант "
                f"(сейчас отмечено: {correct})."
            )


class AnswerOptionInline(admin.TabularInline):
    model = AnswerOption
    formset = AnswerOptionFormSet
    extra = 4
    min_num = 2
    fields = ("order", "text", "is_correct")
    ordering = ("order",)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = [AnswerOptionInline]
    list_display = ("prompt_short", "kind_badge", "level_badge", "category", "skill",
                    "glyph", "difficulty", "published_badge")
    list_filter = ("kind", "jlpt_level", "skill", "category", "is_published")
    search_fields = ("prompt", "glyph", "category")
    list_per_page = 30
    actions = [make_published, make_unpublished]
    fieldsets = (
        (None, {"fields": (("kind", "skill", "jlpt_level"), ("category", "difficulty"),
                           "prompt", "glyph")}),
        ("Чтение и аудирование", {
            "classes": ("collapse",),
            "fields": ("passage", "audio_text"),
            "description": "Текст для заданий на понимание прочитанного и реплика "
                           "для синтеза речи (студент её слышит, но не видит).",
        }),
        ("Дополнительно", {"fields": ("explanation", ("is_published", "order"))}),
    )

    @admin.display(description="Вопрос")
    def prompt_short(self, obj):
        return (obj.prompt[:60] + "…") if len(obj.prompt) > 60 else obj.prompt

    @admin.display(description="JLPT", ordering="jlpt_level")
    def level_badge(self, obj):
        return _level_badge(obj.jlpt_level)

    @admin.display(description="Тип", ordering="kind")
    def kind_badge(self, obj):
        colors = {"PLACEMENT": "#d7382a", "TRAINER": "#1f4e6b", "LESSON": "#7e8d3a"}
        labels = {"PLACEMENT": "Тест", "TRAINER": "Тренажёр", "LESSON": "Урок"}
        return format_html(
            '<span style="display:inline-block;white-space:nowrap;background:{};color:#fff;'
            'padding:3px 12px;border-radius:999px;font-size:12px;font-weight:600">{}</span>',
            colors.get(obj.kind, "#888"), labels.get(obj.kind, obj.get_kind_display())
        )

    @admin.display(description="Публ.")
    def published_badge(self, obj):
        return _bool_badge(obj.is_published, "Опубл.", "Черновик")


# Test
class TestItemInline(admin.TabularInline):
    model = TestItem
    extra = 1
    autocomplete_fields = ("question",)
    ordering = ("order",)
    fields = ("order", "question")


@admin.register(Test)
class TestAdmin(admin.ModelAdmin):
    inlines = [TestItemInline]
    list_display = ("title", "slug", "questions_count", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}

    @admin.display(description="Вопросов")
    def questions_count(self, obj):
        return obj.items.count()


# Lesson + Steps
class LessonStepInline(admin.StackedInline):
    model = LessonStep
    extra = 1
    autocomplete_fields = ("question",)
    ordering = ("order",)
    fields = ("order", "step_type", "text", ("glyph", "romaji"), "hint",
              "kana_reward", "examples", "question")


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    inlines = [LessonStepInline]
    list_display = ("glyph_title", "phase", "level_badge", "unit", "minutes",
                    "xp_reward", "steps_count", "accent_swatch", "order", "published_badge")
    list_display_links = ("glyph_title",)
    list_editable = ("order",)
    list_filter = ("phase", "jlpt_level", "unit", "is_published")
    search_fields = ("title", "slug", "subtitle", "unit")
    prepopulated_fields = {"slug": ("title",)}
    actions = [make_published, make_unpublished]
    fieldsets = (
        (None, {"fields": (("title", "slug"), ("kanji", "subtitle"), "description")}),
        ("Место в учебном плане", {
            "fields": (("phase", "jlpt_level"), "unit", "order"),
            "description": "Порядок прохождения курса: азбуки → N5 → N4 → N3 → N2 → N1.",
        }),
        ("Параметры", {"fields": (("minutes", "xp_reward"), "accent_color",
                                  "is_published")}),
    )

    @admin.display(description="Урок")
    def glyph_title(self, obj):
        return format_html('<span class="k-glyph">{}</span> {}', obj.kanji, obj.title)

    @admin.display(description="JLPT", ordering="jlpt_level")
    def level_badge(self, obj):
        return _level_badge(obj.jlpt_level)

    @admin.display(description="Шагов")
    def steps_count(self, obj):
        return obj.steps.count()

    @admin.display(description="Акцент")
    def accent_swatch(self, obj):
        return _swatch(obj.accent_color)

    @admin.display(description="Публ.")
    def published_badge(self, obj):
        return _bool_badge(obj.is_published, "Опубл.", "Черновик")


# Каталоги: кана, лексика, кандзи, грамматика
@admin.register(KanaChar)
class KanaCharAdmin(admin.ModelAdmin):
    list_display = ("big_char", "script", "group", "romaji", "cyrillic",
                    "row", "stroke_count", "order")
    list_display_links = ("big_char",)
    list_editable = ("order",)
    list_filter = ("script", "group", "row")
    search_fields = ("char", "romaji", "cyrillic")
    list_per_page = 60
    fieldsets = (
        (None, {"fields": (("char", "script", "group"), ("romaji", "cyrillic"))}),
        ("Таблица", {"fields": (("row", "column"), ("stroke_count", "order"))}),
        ("Запоминание", {"fields": ("mnemonic",)}),
    )

    @admin.display(description="Знак", ordering="order")
    def big_char(self, obj):
        return format_html('<span class="k-glyph" style="font-size:24px">{}</span>', obj.char)


@admin.register(VocabEntry)
class VocabEntryAdmin(admin.ModelAdmin):
    list_display = ("display_word", "level_badge", "romaji", "meaning",
                    "part_of_speech", "topic", "published_badge")
    list_display_links = ("display_word",)
    list_filter = ("jlpt_level", "part_of_speech", "topic", "is_published")
    search_fields = ("word", "kanji_form", "romaji", "meaning")
    list_per_page = 50
    actions = [make_published, make_unpublished]
    fieldsets = (
        (None, {"fields": (("word", "kanji_form"), ("romaji", "part_of_speech"), "meaning")}),
        ("Классификация", {"fields": (("jlpt_level", "topic"), ("order", "is_published"))}),
        ("Пример", {"fields": ("example_jp", "example_ru")}),
    )

    @admin.display(description="Слово", ordering="word")
    def display_word(self, obj):
        return format_html('<span class="k-glyph">{}</span>', obj.display)

    @admin.display(description="JLPT", ordering="jlpt_level")
    def level_badge(self, obj):
        return _level_badge(obj.jlpt_level)

    @admin.display(description="Публ.")
    def published_badge(self, obj):
        return _bool_badge(obj.is_published, "Опубл.", "Черновик")


@admin.register(KanjiEntry)
class KanjiEntryAdmin(admin.ModelAdmin):
    list_display = ("big_char", "meaning", "level_badge", "on_readings",
                    "kun_readings", "stroke_count", "published_badge")
    list_display_links = ("big_char",)
    list_filter = ("jlpt_level", "grade", "is_published")
    search_fields = ("char", "meaning", "on_readings", "kun_readings")
    list_per_page = 50
    actions = [make_published, make_unpublished]
    fieldsets = (
        (None, {"fields": (("char", "meaning"), ("on_readings", "kun_readings"))}),
        ("Классификация", {"fields": (("jlpt_level", "grade"),
                                      ("stroke_count", "order"), "is_published")}),
        ("Разбор", {"fields": ("radicals", "mnemonic", "examples"),
                    "description": "Радикалы и слова задаются JSON-списками — "
                                   "формат подсказан под каждым полем."}),
    )

    @admin.display(description="Знак", ordering="char")
    def big_char(self, obj):
        return format_html('<span class="k-glyph" style="font-size:26px">{}</span>', obj.char)

    @admin.display(description="JLPT", ordering="jlpt_level")
    def level_badge(self, obj):
        return _level_badge(obj.jlpt_level)

    @admin.display(description="Публ.")
    def published_badge(self, obj):
        return _bool_badge(obj.is_published, "Опубл.", "Черновик")


@admin.register(GrammarPoint)
class GrammarPointAdmin(admin.ModelAdmin):
    list_display = ("pattern_glyph", "title", "level_badge", "meaning",
                    "topic", "order", "published_badge")
    list_display_links = ("pattern_glyph",)
    list_editable = ("order",)
    list_filter = ("jlpt_level", "topic", "is_published")
    search_fields = ("pattern", "title", "meaning", "slug")
    prepopulated_fields = {"slug": ("title",)}
    actions = [make_published, make_unpublished]
    fieldsets = (
        (None, {"fields": (("pattern", "slug"), "title", "meaning")}),
        ("Классификация", {"fields": (("jlpt_level", "topic"), ("order", "is_published"))}),
        ("Разбор", {"fields": ("formation", "explanation", "examples")}),
    )

    @admin.display(description="Конструкция", ordering="pattern")
    def pattern_glyph(self, obj):
        return format_html('<span class="k-glyph">{}</span>', obj.pattern)

    @admin.display(description="JLPT", ordering="jlpt_level")
    def level_badge(self, obj):
        return _level_badge(obj.jlpt_level)

    @admin.display(description="Публ.")
    def published_badge(self, obj):
        return _bool_badge(obj.is_published, "Опубл.", "Черновик")
