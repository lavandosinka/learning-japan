"""
Интервальное повторение: алгоритм SM-2 (SuperMemo 2) и сборка очереди на день.

Оценки пользователя (4 кнопки) переводятся в шкалу качества SM-2 (0..5):
    again → 0, hard → 3, good → 4, easy → 5.
Ответ считается провальным при quality < 3: повторения обнуляются, карточка
возвращается в изучение и показывается снова в том же сеансе.
"""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from content.models import GrammarPoint, KanaChar, KanjiEntry, VocabEntry

from .models import SrsCard

# Кнопки интерфейса → качество ответа SM-2.
GRADES = {"again": 0, "hard": 3, "good": 4, "easy": 5}

# Сколько минут ждать до повторного показа карточки внутри сеанса.
LEARNING_STEPS_MIN = {0: 1, 3: 6, 4: 10}

EASE_MIN = 1.3
NEW_PER_DAY = 12
REVIEW_PER_DAY = 60

# Колода → модель каталога.
DECK_MODELS = {
    SrsCard.Deck.VOCAB: VocabEntry,
    SrsCard.Deck.KANJI: KanjiEntry,
    SrsCard.Deck.KANA: KanaChar,
    SrsCard.Deck.GRAMMAR: GrammarPoint,
}


def _clamp_ease(ease: float) -> float:
    return max(EASE_MIN, round(ease, 3))


def sm2(card: SrsCard, quality: int):
    """
    Пересчитывает параметры карточки по SM-2. Мутирует карточку, но не сохраняет.
    Возвращает интервал в минутах, если карточка остаётся в этом сеансе, иначе None.
    """
    now = timezone.now()
    card.reviews += 1
    card.last_reviewed_at = now

    # Коэффициент лёгкости корректируется при любом ответе.
    card.ease = _clamp_ease(
        card.ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    )

    if quality < 3:
        # Провал: интервал сбрасывается, карточка вернётся через несколько минут.
        card.repetitions = 0
        card.lapses += 1
        card.interval_days = 0
        card.state = SrsCard.State.LEARNING
        minutes = LEARNING_STEPS_MIN[0]
        card.due_at = now + timedelta(minutes=minutes)
        return minutes

    card.repetitions += 1
    if card.repetitions == 1:
        card.interval_days = 1
    elif card.repetitions == 2:
        card.interval_days = 6
    else:
        card.interval_days = max(1, round(card.interval_days * card.ease))

    # «Легко» на ранних повторениях сразу уводит карточку дальше.
    if quality == 5 and card.repetitions <= 2:
        card.interval_days = max(card.interval_days, 4)

    card.state = SrsCard.State.REVIEW
    card.due_at = now + timedelta(days=card.interval_days)
    return None


@transaction.atomic
def review(profile, deck: str, item_id: int, grade: str):
    """Применяет оценку к карточке (создаёт её, если студент видит элемент впервые)."""
    quality = GRADES.get(grade)
    if quality is None:
        raise ValueError(f"Неизвестная оценка: {grade}")

    card, _ = SrsCard.objects.select_for_update().get_or_create(
        profile=profile, deck=deck, item_id=item_id
    )
    repeat_in = sm2(card, quality)
    card.save()
    return {
        "deck": card.deck,
        "item_id": card.item_id,
        "state": card.state,
        "ease": card.ease,
        "interval_days": card.interval_days,
        "repetitions": card.repetitions,
        "lapses": card.lapses,
        "due_at": card.due_at,
        "repeat_in_minutes": repeat_in,
        "correct": quality >= 3,
    }


def _catalog_queryset(deck: str, level: str = ""):
    model = DECK_MODELS[deck]
    qs = model.objects.all()
    if hasattr(model, "is_published"):
        qs = qs.filter(is_published=True)
    if level and hasattr(model, "jlpt_level"):
        qs = qs.filter(jlpt_level=level)
    return qs


def build_queue(profile, deck: str, level: str = "", limit: int = 20):
    """
    Очередь на сеанс: сначала просроченные повторения, затем изучаемые,
    затем новые элементы каталога. Возвращает (список id, счётчики).
    """
    now = timezone.now()
    catalog = _catalog_queryset(deck, level)
    catalog_ids = list(catalog.values_list("id", flat=True))
    known = {
        c.item_id: c
        for c in SrsCard.objects.filter(profile=profile, deck=deck, item_id__in=catalog_ids)
    }

    due, learning, new = [], [], []
    for item_id in catalog_ids:
        card = known.get(item_id)
        if card is None:
            new.append(item_id)
        elif card.state == SrsCard.State.LEARNING and card.due_at <= now:
            learning.append(item_id)
        elif card.due_at <= now:
            due.append(item_id)

    counts = {
        "new": len(new),
        "learning": len(learning),
        "review": len(due),
        "catalog": len(catalog_ids),
        "known": len(known),
    }
    queue = (
        due[:REVIEW_PER_DAY] + learning + new[:NEW_PER_DAY]
    )[: max(1, limit)]
    return queue, counts


def deck_stats(profile):
    """Сводка по всем колодам для дашборда: сколько карточек ждёт сегодня."""
    now = timezone.now()
    out = {}
    for deck in DECK_MODELS:
        total = _catalog_queryset(deck).count()
        cards = SrsCard.objects.filter(profile=profile, deck=deck)
        started = cards.count()
        out[deck] = {
            "catalog": total,
            "started": started,
            "due": cards.filter(due_at__lte=now).count(),
            "new": max(0, total - started),
            "mastered": cards.filter(
                state=SrsCard.State.REVIEW, interval_days__gte=21
            ).count(),
        }
    return out
