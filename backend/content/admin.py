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
    Lesson,
    LessonStep,
    Question,
    Spirit,
    Test,
    TestItem,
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
    list_display = ("prompt_short", "kind_badge", "category", "skill", "glyph",
                    "difficulty", "published_badge")
    list_filter = ("kind", "skill", "category", "is_published")
    search_fields = ("prompt", "glyph", "category")
    list_per_page = 30
    actions = [make_published, make_unpublished]
    fieldsets = (
        (None, {"fields": (("kind", "skill"), ("category", "difficulty"),
                           "prompt", "glyph")}),
        ("Дополнительно", {"fields": ("explanation", ("is_published", "order"))}),
    )

    @admin.display(description="Вопрос")
    def prompt_short(self, obj):
        return (obj.prompt[:60] + "…") if len(obj.prompt) > 60 else obj.prompt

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
              "kana_reward", "question")


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    inlines = [LessonStepInline]
    list_display = ("glyph_title", "subtitle", "minutes", "xp_reward",
                    "steps_count", "accent_swatch", "order", "published_badge")
    list_display_links = ("glyph_title",)
    list_editable = ("order",)
    list_filter = ("is_published",)
    search_fields = ("title", "slug", "subtitle")
    prepopulated_fields = {"slug": ("title",)}
    actions = [make_published, make_unpublished]
    fieldsets = (
        (None, {"fields": (("title", "slug"), ("kanji", "subtitle"), "description")}),
        ("Параметры", {"fields": (("minutes", "xp_reward"), ("accent_color", "order"),
                                  "is_published")}),
    )

    @admin.display(description="Урок")
    def glyph_title(self, obj):
        return format_html('<span class="k-glyph">{}</span> {}', obj.kanji, obj.title)

    @admin.display(description="Шагов")
    def steps_count(self, obj):
        return obj.steps.count()

    @admin.display(description="Акцент")
    def accent_swatch(self, obj):
        return _swatch(obj.accent_color)

    @admin.display(description="Публ.")
    def published_badge(self, obj):
        return _bool_badge(obj.is_published, "Опубл.", "Черновик")
