"""
Импорт полных списков JLPT из JSON — для объёмов, которые не имеет смысла
держать в исходниках (N5 800 слов → N1 ~10 000, кандзи до полного дзёё).

Формат файла — список объектов. Обязательные поля зависят от типа:

    --type vocab
      [{"word": "経験", "kana": "けいけん", "romaji": "keiken",
        "meaning": "опыт", "level": "N4", "pos": "сущ.",
        "example_jp": "…", "example_ru": "…", "topic": "Абстрактное"}]

    --type kanji
      [{"char": "経", "meaning": "проходить; основа", "on": "ケイ",
        "kun": "へ・る", "level": "N3", "strokes": 11, "grade": 5,
        "radicals": [{"char": "糸", "meaning": "нить"}],
        "mnemonic": "…",
        "examples": [{"jp": "経験", "reading": "けいけん", "ru": "опыт"}]}]

    --type grammar
      [{"slug": "tame-ni", "pattern": "～ために", "title": "Цель ために",
        "meaning": "ради того чтобы", "level": "N3", "formation": "…",
        "explanation": "…", "topic": "Грамматика",
        "examples": [{"jp": "…", "romaji": "…", "ru": "…"}]}]

Записи сопоставляются по естественному ключу (слово+значение, знак, slug):
повторный запуск обновляет существующие, а не плодит дубликаты.

Использование:
    python manage.py import_jlpt --type vocab --file data/n3_vocab.json
    python manage.py import_jlpt --type kanji --file data/n3_kanji.json --dry-run
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from content.models import JLPT, GrammarPoint, KanjiEntry, VocabEntry


def _level(raw, path_hint=""):
    level = str(raw or "").upper()
    if level not in JLPT.values:
        raise CommandError(
            f"Неизвестный уровень {raw!r} в записи {path_hint}. "
            f"Допустимые: {', '.join(JLPT.values)}."
        )
    return level


class Command(BaseCommand):
    help = "Импортирует лексику / кандзи / грамматику JLPT из JSON-файла."

    def add_arguments(self, parser):
        parser.add_argument("--type", required=True, choices=["vocab", "kanji", "grammar"],
                            help="Что импортируем.")
        parser.add_argument("--file", required=True, help="Путь к JSON-файлу.")
        parser.add_argument("--dry-run", action="store_true",
                            help="Только проверить файл, не записывая в БД.")

    def handle(self, *args, **options):
        path = Path(options["file"])
        if not path.exists():
            raise CommandError(f"Файл не найден: {path}")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CommandError(f"Некорректный JSON: {exc}") from exc
        if not isinstance(payload, list):
            raise CommandError("Ожидается список объектов на верхнем уровне.")

        handler = {
            "vocab": self._import_vocab,
            "kanji": self._import_kanji,
            "grammar": self._import_grammar,
        }[options["type"]]

        with transaction.atomic():
            created, updated = handler(payload)
            if options["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING(
                    "--dry-run: изменения откачены."))

        self.stdout.write(self.style.SUCCESS(
            f"{options['type']}: создано {created}, обновлено {updated} "
            f"(всего в файле {len(payload)})"
        ))

    def _import_vocab(self, payload):
        created = updated = 0
        for i, row in enumerate(payload):
            word = row.get("kana") or row.get("word")
            if not word:
                raise CommandError(f"Запись #{i}: нет ни 'kana', ни 'word'.")
            _, is_new = VocabEntry.objects.update_or_create(
                word=word, meaning=row["meaning"],
                defaults=dict(
                    kanji_form=row.get("word", "") if row.get("kana") else "",
                    romaji=row.get("romaji", ""),
                    jlpt_level=_level(row.get("level"), f"#{i}"),
                    part_of_speech=row.get("pos", ""),
                    example_jp=row.get("example_jp", ""),
                    example_ru=row.get("example_ru", ""),
                    topic=row.get("topic", ""),
                    order=row.get("order", i + 1),
                    is_published=True,
                ),
            )
            created, updated = (created + 1, updated) if is_new else (created, updated + 1)
        return created, updated

    def _import_kanji(self, payload):
        created = updated = 0
        for i, row in enumerate(payload):
            if not row.get("char"):
                raise CommandError(f"Запись #{i}: нет поля 'char'.")
            _, is_new = KanjiEntry.objects.update_or_create(
                char=row["char"],
                defaults=dict(
                    meaning=row.get("meaning", ""),
                    on_readings=row.get("on", ""),
                    kun_readings=row.get("kun", ""),
                    jlpt_level=_level(row.get("level"), f"#{i}"),
                    stroke_count=row.get("strokes", 0),
                    grade=row.get("grade", 0),
                    radicals=row.get("radicals", []),
                    mnemonic=row.get("mnemonic", ""),
                    examples=row.get("examples", []),
                    order=row.get("order", i + 1),
                    is_published=True,
                ),
            )
            created, updated = (created + 1, updated) if is_new else (created, updated + 1)
        return created, updated

    def _import_grammar(self, payload):
        created = updated = 0
        for i, row in enumerate(payload):
            if not row.get("slug"):
                raise CommandError(f"Запись #{i}: нет поля 'slug'.")
            _, is_new = GrammarPoint.objects.update_or_create(
                slug=row["slug"],
                defaults=dict(
                    pattern=row.get("pattern", ""),
                    title=row.get("title", ""),
                    meaning=row.get("meaning", ""),
                    jlpt_level=_level(row.get("level"), f"#{i}"),
                    formation=row.get("formation", ""),
                    explanation=row.get("explanation", ""),
                    examples=row.get("examples", []),
                    topic=row.get("topic", ""),
                    order=row.get("order", i + 1),
                    is_published=True,
                ),
            )
            created, updated = (created + 1, updated) if is_new else (created, updated + 1)
        return created, updated
