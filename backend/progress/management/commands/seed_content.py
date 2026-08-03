"""
Наполнение БД учебным планом KOTONOHA.

Данные лежат в пакете `content.curriculum` — по модулю на сущность
(кана, лексика, кандзи, грамматика, тест, тренажёр, уроки, метаданные).
Эта команда только раскладывает их по моделям.

Использование:  python manage.py seed_content [--force]
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from content import curriculum
from content.models import (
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


def _make_question(kind, *, skill, prompt, options, answer, glyph="", passage="",
                   audio_text="", category="", jlpt_level="N5", order=0):
    q = Question.objects.create(
        kind=kind, skill=skill, jlpt_level=jlpt_level, prompt=prompt, glyph=glyph,
        passage=passage, audio_text=audio_text, category=category,
        is_published=True, order=order,
    )
    AnswerOption.objects.bulk_create([
        AnswerOption(question=q, text=text, is_correct=(i == answer), order=i)
        for i, text in enumerate(options)
    ])
    return q


class Command(BaseCommand):
    help = "Наполняет БД учебным планом KOTONOHA (азбуки → N5 → N4 → N3 → N2 → N1)."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true",
                            help="Удалить существующий контент и пересоздать.")

    @transaction.atomic
    def handle(self, *args, **options):
        if Spirit.objects.exists() and not options["force"]:
            self.stdout.write(self.style.WARNING(
                "Контент уже есть. Используйте --force для пересоздания."))
            return

        if options["force"]:
            # Прогресс студентов не трогаем: он ссылается на контент через
            # SET_NULL/CASCADE и восстанавливается при следующем занятии.
            Question.objects.all().delete()
            Lesson.objects.all().delete()
            Test.objects.all().delete()
            Spirit.objects.all().delete()
            Achievement.objects.all().delete()
            KanaChar.objects.all().delete()
            VocabEntry.objects.all().delete()
            KanjiEntry.objects.all().delete()
            GrammarPoint.objects.all().delete()

        self._seed_meta()
        self._seed_catalogs()
        self._seed_placement()
        self._seed_trainer()
        self._seed_lessons()
        self.stdout.write(self.style.SUCCESS("Учебный план KOTONOHA загружен ✓"))

    # метаданные
    def _seed_meta(self):
        Spirit.objects.bulk_create([Spirit(**data) for data in curriculum.meta.SPIRITS])
        Achievement.objects.bulk_create([
            Achievement(code=code, name=name, description=desc, kanji=kanji, emoji=emoji,
                        color=color, condition_type=cond, threshold=thr, order=order,
                        is_active=True)
            for code, name, desc, kanji, emoji, color, cond, thr, order
            in curriculum.meta.ACHIEVEMENTS
        ])
        self.stdout.write(f"  духи: {Spirit.objects.count()}, "
                          f"достижения: {Achievement.objects.count()}")

    # каталоги
    def _seed_catalogs(self):
        KanaChar.objects.bulk_create([KanaChar(**row) for row in curriculum.kana.rows()])
        VocabEntry.objects.bulk_create([VocabEntry(**row) for row in curriculum.vocab.rows()])
        KanjiEntry.objects.bulk_create([KanjiEntry(**row) for row in curriculum.kanji.rows()])
        GrammarPoint.objects.bulk_create([
            GrammarPoint(**row) for row in curriculum.grammar.rows()
        ])
        self.stdout.write(
            f"  кана: {KanaChar.objects.count()}, "
            f"лексика: {VocabEntry.objects.count()}, "
            f"кандзи: {KanjiEntry.objects.count()}, "
            f"грамматика: {GrammarPoint.objects.count()}"
        )

    # вводный тест
    def _seed_placement(self):
        test = Test.objects.create(
            slug="placement", title="Вводный тест", is_active=True,
            description="Адаптивный тест: определяем уровень JLPT и точки роста.",
        )
        for order, row in enumerate(curriculum.placement.rows(), start=1):
            q = _make_question(
                Question.Kind.PLACEMENT,
                skill=row["skill"], jlpt_level=row["jlpt_level"], prompt=row["prompt"],
                glyph=row["glyph"], passage=row["passage"], audio_text=row["audio_text"],
                options=row["options"], answer=row["answer"],
                category=row["category"], order=order,
            )
            TestItem.objects.create(test=test, question=q, order=order)
        self.stdout.write(f"  вопросов теста: {test.items.count()} "
                          f"(уровни: {len(curriculum.placement.BY_LEVEL)})")

    # тренажёр
    def _seed_trainer(self):
        for row in curriculum.trainer.rows():
            _make_question(
                Question.Kind.TRAINER,
                skill=row["skill"], jlpt_level=row["jlpt_level"], prompt=row["prompt"],
                glyph=row["glyph"], options=row["options"], answer=row["answer"],
                category=row["category"], order=row["order"],
            )
        self.stdout.write(
            f"  заданий тренажёра: "
            f"{Question.objects.filter(kind=Question.Kind.TRAINER).count()}"
        )

    # уроки
    def _seed_lessons(self):
        for original in curriculum.lessons.LESSONS:
            data = dict(original)
            steps = data.pop("steps")
            lesson = Lesson.objects.create(is_published=True, **data)
            for order, (stype, text, glyph, romaji, hint, kana, examples, payload) in \
                    enumerate(steps, start=1):
                question = None
                if payload:
                    qprompt, qglyph, qpassage, qaudio, qopts, qans = payload
                    question = _make_question(
                        Question.Kind.LESSON,
                        skill={"reading": "reading", "listening": "listening"}.get(
                            stype, "vocab"),
                        jlpt_level=lesson.jlpt_level, prompt=qprompt, glyph=qglyph,
                        passage=qpassage, audio_text=qaudio, options=qopts, answer=qans,
                        category=lesson.title, order=order,
                    )
                LessonStep.objects.create(
                    lesson=lesson, order=order, step_type=stype, text=text,
                    glyph=glyph, romaji=romaji, hint=hint, kana_reward=kana,
                    examples=examples, question=question,
                )
        by_phase = {}
        for lesson in Lesson.objects.all():
            by_phase[lesson.phase] = by_phase.get(lesson.phase, 0) + 1
        self.stdout.write(
            f"  уроков: {Lesson.objects.count()} (шагов: {LessonStep.objects.count()}); "
            + ", ".join(f"{p}: {n}" for p, n in by_phase.items())
        )
