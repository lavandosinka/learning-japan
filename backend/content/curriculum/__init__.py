"""
Учебный план KOTONOHA, разложенный по модулям-источникам.

    kana       — полные таблицы хираганы и катаканы (Фаза 0)
    vocab      — лексика по уровням JLPT
    kanji      — кандзи с радикалами, мнемоникой и словами
    grammar    — грамматические конструкции с тегом JLPT
    placement  — пул вопросов адаптивного вводного теста
    trainer    — задания тренажёра
    lessons    — сами уроки, разложенные по фазам 0–5
    meta       — духи-уровни и достижения

Наполнение БД выполняет `python manage.py seed_content`.
"""
from . import grammar, kana, kanji, lessons, meta, placement, trainer, vocab

__all__ = ["grammar", "kana", "kanji", "lessons", "meta", "placement", "trainer", "vocab"]
