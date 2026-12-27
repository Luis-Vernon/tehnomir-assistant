from dataclasses import dataclass
import re

from sqlalchemy import text

from app.db import engine


@dataclass
class RetrievedItem:
    source_type: str  # 'product' | 'faq'
    source_id: int
    score: float  # больше — лучше (переворачиваем bm25)
    row: dict  # все поля строки (name, price, ...)


_TOKEN_RE = re.compile(r"[а-яёa-z0-9]+(?:[.,]\d+)?", re.IGNORECASE)
_K_SUFFIX_RE = re.compile(r"^\d+[кkКK]$")
_THOUSAND_WORDS = {"тысяча", "тысячи", "тысяч", "тыс", "тысяч"}


def _fts_query(lemmas: str, drop_numbers: bool = False) -> str:
    """Собирает безопасный запрос для FTS5 MATCH.
       - каждый токен оборачивается в двойные кавычки (защита от операторов/пунктуации);
       - при drop_numbers=True удаляются чисто целые числа (бюджет, 16, 512 и т.п.),
         чтобы неявный AND в FTS5 не требовал их наличия в документе."""
    tokens = (lemmas or "").split()
    parts: list[str] = []
    for t in tokens:
        if drop_numbers:
            if t.isdigit() or _K_SUFFIX_RE.match(t) or t.lower() in _THOUSAND_WORDS:
                continue
        if _TOKEN_RE.fullmatch(t) is None:
            continue
        safe = t.replace('"', '""')
        parts.append(f'"{safe}"')
    return " ".join(parts)


class KeywordRetriever:
    """Полнотекстовый поиск по FTS5 + структурные фильтры."""

    def search_fts(
            self,
            lemmas: str,
            source_type: str,
            filters: dict | None = None,
            top_k: int = 5,
            drop_numbers: bool | None = None,
    ) -> list[RetrievedItem]:

        """FTS5 MATCH + bm25() + WHERE-фильтры.
        filters для products: {'category': str, 'price_max': int}
        filters для faq:      {'topic': str}"""

        if source_type not in ("product", "faq"):
            raise ValueError(f"unknown source_type: {source_type}")

        if not (lemmas or "").strip():
            return []

        fts_table = "products_fts" if source_type == "product" else "faq_fts"

        # если есть ценовой фильтр — числа из запроса не должны участвовать в MATCH
        if drop_numbers is None:
            drop_numbers = (
                    source_type == "product"
                    and bool(filters)
                    and filters.get("price_max") is not None
            )
        query = _fts_query(lemmas, drop_numbers=drop_numbers)
        if not query:
            return []

        where_parts = [f"{fts_table} MATCH :lemmas"]
        params = {"lemmas": query, "top_k": top_k}

        if source_type == "product":
            if filters:
                if filters.get("category"):
                    where_parts.append("p.category = :category")
                    params["category"] = filters["category"]
                if filters.get("brand"):
                    where_parts.append("p.brand = :brand")
                    params["brand"] = filters["brand"]
                if filters.get("price_max") is not None:
                    where_parts.append("p.price <= :price_max")
                    params["price_max"] = filters["price_max"]
                if filters.get("price_min") is not None:
                    where_parts.append("p.price >= :price_min")
                    params["price_min"] = filters["price_min"]
                if filters.get("in_stock"):
                    where_parts.append("p.stock > 0")
            sql = f"""
                SELECT p.id, p.name, p.category, p.brand, p.price, p.stock,
                       p.description, p.attrs_json,
                       bm25({fts_table}) AS bm25_score
                FROM {fts_table}
                JOIN products p ON p.id = {fts_table}.rowid
                WHERE {' AND '.join(where_parts)}
                ORDER BY bm25_score
                LIMIT :top_k
                """
        else:
            if filters and filters.get("topic"):
                where_parts.append("f.topic = :topic")
                params["topic"] = filters["topic"]
            sql = f"""
                SELECT f.id, f.question, f.answer, f.topic, f.source,
                        bm25({fts_table}) AS bm25_score
                FROM {fts_table}
                JOIN faq f ON f.id = {fts_table}.rowid
                WHERE {' AND '.join(where_parts)}
                ORDER BY bm25_score
                LIMIT :top_k
                """

        with engine.connect() as conn:
            rows = conn.execute(text(sql), params).mappings().all()

        items: list[RetrievedItem] = []
        for r in rows:
            score = -float(r["bm25_score"])
            row = {k: v for k, v in r.items() if k != "bm25_score"}
            items.append(RetrievedItem(source_type=source_type, source_id=r["id"], score=score, row=row))
        return items

    def search_like(
            self,
            query: str,
            source_type: str,
            filters: dict | None = None,
            top_k: int = 5
    ) -> list[RetrievedItem]:
        """Baseline: LIKE-поиск по исходным полям (без лемматизации, без bm25)."""
        if source_type not in ("product", "faq"):
            raise ValueError(f"unknown source_type: {source_type}")

        if not (query or "").strip():
            return []

        q = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        q = f"%{q}%"
        params = {"q": q, "top_k": top_k}

        if source_type == "product":
            where = ["(name LIKE :q ESCAPE '\\' OR description LIKE :q ESCAPE '\\')"]
            if filters:
                if filters.get('category'):
                    where.append("category = :category")
                    params["category"] = filters["category"]
                if filters.get("price_max") is not None:
                    where.append("price <= :price_max")
                    params["price_max"] = filters["price_max"]
            sql = f"""
                SELECT id, name, category, brand, price, stock, description
                FROM products
                WHERE {' AND '.join(where)}
                ORDER BY id
                LIMIT :top_k
            """
        else:
            where = ["(question LIKE :q ESCAPE '\\' OR answer LIKE :q ESCAPE '\\')"]
            if filters and filters.get("topic"):
                where.append("topic = :topic")
                params["topic"] = filters["topic"]
            sql = f"""
                SELECT id, question, answer, topic, source
                FROM faq
                WHERE {' AND '.join(where)}
                ORDER BY id
                LIMIT :top_k
            """

        with engine.connect() as conn:
            rows = conn.execute(text(sql), params).mappings().all()

        items: list[RetrievedItem] = []
        for idx, r in enumerate(rows):
            items.append(RetrievedItem(source_type=source_type, source_id=r["id"], score=1.0 - idx * 0.1, row=dict(r)))
        return items
