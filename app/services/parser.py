import math
import re
from dataclasses import dataclass, field

from app.services.dictionaries import (
    CATEGORY_SYNONYMS, TAG_SYNONYMS, TOPIC_SYNONYMS,
)
from app.services.lemmatizer import lemmatize


@dataclass
class Slots:
    category: str | None = None  # 'ноутбук' | 'смартфон' | ... | None
    budget_max: int | None = None  # 70000 | None
    topic: str | None = None  # 'доставка' | 'возврат' | ... | None
    tags: list[str] = field(default_factory=list)  # ['учёба', 'игры']
    raw: str = ""  # исходный текст (для логов)


"""Извлечение слотов (категория, бюджет, теги, тема) из текста запроса."""
# ── Бюджет ────────────────────────────────────────────────────────────
_BUDGET_RE = re.compile(
    r"(?<![а-яёa-z0-9])"
    r"(?:до|не[ \t\u00a0]+дороже|недорого|бюджет|максимум|макс\.?|<=|≤)"
    r"[ \t\u00a0]*(?:[:—–\-][ \t\u00a0]*)?"  # ← фикс: двоеточие/тире
    r"(\d+(?:[ \t\u00a0]\d{3})*(?:[.,]\d+)?)"
    r"[ \t\u00a0]*"
    r"(к\b"
    r"|тыс\b\.?"
    r"|тысяч(?:ами|ах|ам|ей|а|и|е|у)?\b"
    r"|руб(?:лями|лях|лям|лей|ль|ля)?\b\.?"
    r"|т\.?р\.?"  # ← «т.р.», «тр»
    r"|р\b\.?"
    r"|₽)?",
    re.IGNORECASE,
)

_MEASURE_AFTER_RE = re.compile(
    r"^[ \t\u00a0]*(?:"
    r"(?:гб|мб|тб|гц|мгц|дюйм(?:а|ов)?|мм|см|кг|вт|мп|мач|г)\b"
    r"|\"|″|%"
    r")",
    re.IGNORECASE,
)


def _is_thousand_suffix(suffix: str) -> bool:
    s = (suffix or "").lower().strip().rstrip(".")
    if s == "к" or s.startswith("тыс"):
        return True
    return s.replace(".", "") == "тр"


# ── Индекс лемм синонимов ─────────────────────────────────────────────
def _build_lemma_index(d: dict[str, list[str]]) -> dict[str, list[frozenset[str]]]:
    index: dict[str, list[frozenset[str]]] = {}
    for canonical, synonyms in d.items():
        sets: list[frozenset[str]] = []
        seen: set[frozenset[str]] = set()
        for syn in synonyms:
            lemmas = frozenset(lemmatize(syn).split())
            if lemmas and lemmas not in seen:
                seen.add(lemmas)
                sets.append(lemmas)
        index[canonical] = sets
    return index


_CATEGORY_INDEX = _build_lemma_index(CATEGORY_SYNONYMS)
_TAG_INDEX = _build_lemma_index(TAG_SYNONYMS)
_TOPIC_INDEX = _build_lemma_index(TOPIC_SYNONYMS)


def _text_lemmas(text: str) -> frozenset[str]:
    return frozenset(lemmatize(text).split())


def _find_canonical(
        text_lemmas: frozenset[str],
        index: dict[str, list[frozenset[str]]],
) -> str | None:
    for canonical, syn_sets in index.items():
        for syn_lemmas in syn_sets:
            if syn_lemmas <= text_lemmas:
                return canonical
    return None


# ── Экстракторы ───────────────────────────────────────────────────────
def extract_category(text: str) -> str | None:
    return _find_canonical(_text_lemmas(text), _CATEGORY_INDEX)


def extract_topic(text: str) -> str | None:
    return _find_canonical(_text_lemmas(text), _TOPIC_INDEX)


def extract_tags(text: str) -> list[str]:
    tl = _text_lemmas(text)
    return [
        canonical
        for canonical, syn_sets in _TAG_INDEX.items()
        if any(s <= tl for s in syn_sets)
    ]


def extract_budget(text: str) -> int | None:
    matches = list(_BUDGET_RE.finditer(text))
    if not matches:
        return None

    best: float | None = None
    for m in matches:
        unit = m.group(2)
        tail = text[m.end():]

        # «до 512 ГБ», «до 15.6 дюйма», «до 108 Мп» — это не бюджет
        if unit is None and _MEASURE_AFTER_RE.match(tail):
            continue

        num_str = re.sub(r"[ \t\u00a0]", "", m.group(1)).replace(",", ".")
        try:
            value = float(num_str)
        except ValueError:
            continue
        if not math.isfinite(value):
            continue

        if _is_thousand_suffix(unit or ""):
            value *= 1000
        elif unit is None and value < 100:
            # «до 15.6», «до 5» без валюты — почти наверняка не цена
            continue

        if best is None or value > best:
            best = value

    if best is None:
        return None
    return int(best)


def parse(text: str) -> Slots:
    tl = _text_lemmas(text)
    return Slots(
        category=_find_canonical(tl, _CATEGORY_INDEX),
        budget_max=extract_budget(text),
        tags=[
            c
            for c, syn_sets in _TAG_INDEX.items()
            if any(s <= tl for s in syn_sets)
        ],
        topic=_find_canonical(tl, _TOPIC_INDEX),
        raw=text,
    )
