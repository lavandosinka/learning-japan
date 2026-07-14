"""
Оформление и UX Django Admin как CMS «KOTONOHA» (django-jazzmin).
Брендирование под палитру проекта: вермильон 朱, индиго, бумага.
"""

JAZZMIN_SETTINGS = {
    "site_title": "KOTONOHA CMS",
    "site_header": "ことのは · KOTONOHA",
    "site_brand": "KOTONOHA CMS",
    "site_logo": "admin/kotonoha_logo.svg",
    "site_logo_classes": "img-circle elevation-2",
    "login_logo": "admin/kotonoha_logo.svg",
    "site_icon": "admin/kotonoha_logo.svg",
    "welcome_sign": "Панель управления контентом KOTONOHA",
    "copyright": "KOTONOHA · 言の葉",
    # Одно поле поиска в шапке, по вопросам (самая объёмная контент-модель).
    "search_model": ["content.Question"],

    # Верхнее меню
    "topmenu_links": [
        {"name": "Главная", "url": "admin:index"},
        {"name": "Документация API", "url": "/api/", "new_window": True},
        {"app": "content"},
    ],

    # Иконки (FontAwesome 5)
    "icons": {
        "auth.Group": "fas fa-users-cog",
        "accounts.User": "fas fa-user-graduate",
        "content.Spirit": "fas fa-dragon",
        "content.Achievement": "fas fa-medal",
        "progress.StudentAchievement": "fas fa-trophy",
        "content.Lesson": "fas fa-book-open",
        "content.Question": "fas fa-circle-question",
        "content.Test": "fas fa-clipboard-list",
        "progress.PlacementResult": "fas fa-award",
        "progress.LessonProgress": "fas fa-chart-line",
        "progress.ActivityLog": "fas fa-stream",
    },
    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",

    # Порядок приложений и моделей в боковом меню
    "order_with_respect_to": [
        "content",
        "content.Lesson",
        "content.Question",
        "content.Test",
        "content.Spirit",
        "progress",
        "accounts",
        "auth",
    ],

    # UX форм
    # "single": вертикальный layout, поля не съезжают и подписи не переносятся.
    "related_modal_active": True,
    "changeform_format": "single",
    "language_chooser": False,
    "custom_css": "admin/kotonoha_admin.css",
    "show_ui_builder": False,
}

JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "footer_small_text": True,
    "body_small_text": False,
    "brand_small_text": False,
    "brand_colour": "navbar-danger",
    "accent": "accent-danger",
    "navbar": "navbar-danger navbar-dark",
    "no_navbar_border": True,
    "navbar_fixed": True,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": True,
    "sidebar": "sidebar-dark-danger",
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": True,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_flat_style": False,
    "theme": "flatly",
    "dark_mode_theme": "darkly",
    "button_classes": {
        "primary": "btn-danger",
        "secondary": "btn-outline-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success",
    },
    "actions_sticky_top": True,
}
