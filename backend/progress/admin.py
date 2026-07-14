"""Админка прогресса: результаты теста, прогресс уроков, лента активности (только просмотр)."""
from django.contrib import admin
from django.utils.html import format_html

from .models import ActivityLog, LessonProgress, PlacementResult, StudentAchievement


@admin.register(PlacementResult)
class PlacementResultAdmin(admin.ModelAdmin):
    list_display = ("profile", "score_badge", "spirit", "created_at")
    list_filter = ("spirit", "created_at")
    search_fields = ("profile__user__username", "profile__user__email")
    readonly_fields = [f.name for f in PlacementResult._meta.fields]
    date_hierarchy = "created_at"

    @admin.display(description="Результат")
    def score_badge(self, obj):
        return format_html(
            '<span style="background:#d7382a;color:#fff;padding:2px 10px;'
            'border-radius:999px;font-weight:600">{}/{}</span>', obj.score, obj.total
        )

    def has_add_permission(self, request):
        return False


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ("profile", "lesson", "status_badge", "mistakes",
                    "xp_awarded", "completed_at")
    list_filter = ("status", "lesson")
    search_fields = ("profile__user__username", "lesson__title")
    readonly_fields = ("completed_at", "updated_at")

    @admin.display(description="Статус")
    def status_badge(self, obj):
        colors = {"completed": "#7e8d3a", "in_progress": "#c19a4b", "not_started": "#9a8c98"}
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 10px;border-radius:999px;'
            'font-size:12px;font-weight:600">{}</span>',
            colors.get(obj.status, "#888"), obj.get_status_display()
        )


@admin.register(StudentAchievement)
class StudentAchievementAdmin(admin.ModelAdmin):
    list_display = ("profile", "achievement", "earned_at")
    list_filter = ("achievement", "earned_at")
    search_fields = ("profile__user__username", "achievement__name")
    readonly_fields = ("profile", "achievement", "earned_at")
    date_hierarchy = "earned_at"

    def has_add_permission(self, request):
        return False


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("profile", "activity_type", "detail", "xp", "created_at")
    list_filter = ("activity_type", "created_at")
    search_fields = ("profile__user__username", "detail")
    readonly_fields = [f.name for f in ActivityLog._meta.fields]
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False
