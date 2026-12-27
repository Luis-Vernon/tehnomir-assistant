"""Поиск по каталогу: strict → relax → выполнимость → escalate."""

from sqlalchemy import text

from app.config import TOP_K, BUDGET_RELAX_FACTOR
from app.db import engine
from app.schemas import CatalogResult
from app.services.lemmatizer import lemmatize
from app.services.parser import Slots
from app.services.retrieval import KeywordRetriever

_retriever = KeywordRetriever()


def search(slots: Slots) -> CatalogResult:
    """Ступени:
    1) strict:   category + price_min/max + brand + in_stock + full query
    2) relax-1:  снять бюджет (min/max), остальное как в strict
    3) relax-2:  снять теги (brand остаётся жёстким ограничением)
    4) выполнимость: если brand/in_stock + budget_max слишком малы — hint
    5) escalate
    """
    query_lemmas = lemmatize(slots.raw)
    has_budget = slots.budget_max is not None or slots.budget_min is not None

    # ── Ступень 1: strict ──
    strict = _build_filters(slots, with_budget=True, with_brand=True)
    items = _retriever.search_fts(
        query_lemmas, "product", strict, TOP_K, drop_numbers=has_budget,
    )
    if items:
        items = _apply_sort(items, slots)
        return CatalogResult(
            products=_cards(items, slots),
            relaxed=False, reason="strict",
            top_score=_top_score(items),
        )

    # ── Ступень 2: relax-1 (снять бюджет) ──
    if has_budget:
        relax1 = _build_filters(slots, with_budget=False, with_brand=True)
        items = _retriever.search_fts(
            query_lemmas, "product", relax1, TOP_K, drop_numbers=has_budget,
        )
        if items and _within_budget_ceiling(items, slots.budget_max):
            items = _apply_sort(items, slots)
            return CatalogResult(
                products=_cards(items, slots),
                relaxed=True, reason="relaxed_budget",
                top_score=_top_score(items),
            )

    # ── Ступень 3: relax-2 (снять только теги; brand сохраняем) ──
    if slots.tags:
        relax2_filters = {}
        if slots.category:
            relax2_filters["category"] = slots.category
        if slots.brand:
            relax2_filters["brand"] = slots.brand
        if slots.in_stock:
            relax2_filters["in_stock"] = True
        cat_query = lemmatize(slots.category or "") or lemmatize(slots.raw)
        items = _retriever.search_fts(
            cat_query, "product", relax2_filters, TOP_K, drop_numbers=has_budget,
        )
        if items and _within_budget_ceiling(items, slots.budget_max):
            items = _apply_sort(items, slots)
            return CatalogResult(
                products=_cards(items, slots),
                relaxed=True, reason="relaxed_tags_budget",
                top_score=_top_score(items),
            )

    # ── Ступень 4: проверка выполнимости ──
    hint = _feasibility_hint(slots)
    if hint:
        return CatalogResult(
            reason="empty", escalated=True,
            escalation_reason="budget_too_low",
            hint=hint,
        )

    # ── Ступень 5: escalate ──
    esc_reason = _escalation_reason(slots)
    return CatalogResult(
        reason="empty", escalated=True,
        escalation_reason=esc_reason,
    )


# ── Фильтры ────────────────────────────────────────────────────────────

def _build_filters(slots: Slots, *, with_budget: bool, with_brand: bool) -> dict:
    f = {}
    if slots.category:
        f["category"] = slots.category
    if with_budget:
        if slots.budget_max is not None:
            f["price_max"] = slots.budget_max
        if slots.budget_min is not None:
            f["price_min"] = slots.budget_min
    if with_brand and slots.brand:
        f["brand"] = slots.brand
    if slots.in_stock:
        f["in_stock"] = True
    return f


def _within_budget_ceiling(items, budget_max: int | None) -> bool:
    if budget_max is None:
        return True
    limit = budget_max * BUDGET_RELAX_FACTOR
    return any(it.row["price"] <= limit for it in items)


# ── Проверка выполнимости ──────────────────────────────────────────────

def _feasibility_hint(slots: Slots) -> str:
    """Если есть category + (brand ИЛИ in_stock) и бюджет слишком мал —
    сообщить минимальную цену в этом подмножестве."""
    if not slots.category:
        return ""
    if not (slots.brand or slots.in_stock):
        return ""

    where = ["category = :cat"]
    params = {"cat": slots.category}
    if slots.brand:
        where.append("brand = :brand")
        params["brand"] = slots.brand
    if slots.in_stock:
        where.append("stock > 0")

    sql = f"SELECT MIN(price) AS mn, COUNT(*) AS cnt FROM products WHERE {' AND '.join(where)}"
    with engine.connect() as conn:
        row = conn.execute(text(sql), params).mappings().first()

    if not row or row["cnt"] == 0:
        return ""
    if slots.budget_max is not None and row["mn"] > slots.budget_max:
        brand_part = f" {slots.brand}" if slots.brand else ""
        stock_part = " в наличии" if slots.in_stock else ""
        return (f"Минимальная цена{stock_part} в категории «{slots.category}»{brand_part} — "
                f"{int(row['mn'])} ₽. Попробуйте увеличить бюджет.")
    return ""


def _escalation_reason(slots: Slots) -> str:
    if not slots.category:
        return "no_category"
    if slots.brand:
        return "brand_not_found"
    return "not_found"


# ── Сортировка + карточки ──────────────────────────────────────────────

def _apply_sort(items, slots: Slots):
    if slots.sort_by == "price_asc":
        return sorted(items, key=lambda it: it.row["price"])
    if slots.sort_by == "price_desc":
        return sorted(items, key=lambda it: -it.row["price"])
    return items


def _cards(items, slots: Slots) -> list[dict]:
    return [_card(it, slots) for it in items]


def _card(it, slots: Slots) -> dict:
    r = it.row
    return {
        "id": r["id"],
        "name": r["name"],
        "category": r["category"],
        "brand": r["brand"],
        "price": r["price"],
        "stock": r["stock"],
        "description": r["description"],
        "why": _why(r, slots),
    }


def _why(row: dict, slots: Slots) -> str:
    marks = []
    if slots.category:
        marks.append("✅ категория" if row["category"] == slots.category else "⚠️ категория")
    if slots.budget_max is not None:
        marks.append("✅ бюджет" if row["price"] <= slots.budget_max else "⚠️ бюджет")
    if slots.budget_min is not None:
        marks.append("✅ от" if row["price"] >= slots.budget_min else "⚠️ от")
    if slots.brand:
        marks.append("✅ бренд" if row["brand"] == slots.brand else "⚠️ бренд")
    if slots.in_stock:
        marks.append("✅ в наличии" if row["stock"] > 0 else "⚠️ нет в наличии")
    return " ".join(marks) if marks else f"цена {int(row['price'])} ₽"


def _top_score(items) -> float:
    return max((it.score for it in items), default=0.0)
