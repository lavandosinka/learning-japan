"""Админка аккаунтов: студент + встроенный учебный профиль."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html

from .models import StudentProfile, User


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    verbose_name_plural = "Учебный профиль"
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Геймификация", {"fields": ("xp", "streak", "last_active_date", "kana_learned")}),
        ("Уровень", {"fields": ("spirit", "placement_completed")}),
        ("Навыки (0–100)", {
            "fields": (
                ("skill_reading", "skill_writing"),
                ("skill_listening", "skill_grammar", "skill_vocab"),
            )
        }),
        ("Служебное", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = [StudentProfileInline]
    list_display = ("username", "display_name", "email", "xp_badge", "is_staff", "date_joined")
    list_filter = ("is_staff", "is_active", "date_joined")
    search_fields = ("username", "email", "display_name")
    ordering = ("-date_joined",)

    fieldsets = BaseUserAdmin.fieldsets + (
        ("Профиль KOTONOHA", {"fields": ("display_name",)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Профиль KOTONOHA", {"fields": ("email", "display_name")}),
    )

    @admin.display(description="XP")
    def xp_badge(self, obj):
        xp = getattr(getattr(obj, "profile", None), "xp", 0)
        return format_html(
            '<span style="background:#1f4e6b;color:#fff;padding:2px 10px;'
            'border-radius:999px;font-weight:600">{} XP</span>', xp
        )
