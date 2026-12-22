import pytest

from app.services.lemmatizer import lemmatize
from app.services.retrieval import KeywordRetriever

retriever = KeywordRetriever()


# ─── FTS5 / bm25 ──────────────────────────────────────────────────────

def test_fts_products_notebook():
    lemmas = lemmatize("ноутбук для учёбы")
    items = retriever.search_fts(lemmas, "product", top_k=3)
    assert items
    assert all(it.row["category"] == "ноутбук" for it in items)


def test_fts_products_budget_filter():
    lemmas = lemmatize("ноутбук")
    items = retriever.search_fts(
        lemmas, "product",
        filters={"category": "ноутбук", "price_max": 60000},
        top_k=5,
    )
    assert items
    assert all(it.row["price"] <= 60000 for it in items)


def test_fts_faq_vozvrat():
    lemmas = lemmatize("вернуть товар")
    items = retriever.search_fts(
        lemmas, "faq", filters={"topic": "возврат"}, top_k=3,
    )
    assert items
    assert all(it.row["topic"] == "возврат" for it in items)


def test_fts_empty_lemmas():
    assert retriever.search_fts("", "product") == []
    assert retriever.search_fts("   ", "faq") == []


def test_fts_unknown_source():
    with pytest.raises(ValueError):
        retriever.search_fts("ноутбук", "unknown")


# ─── LIKE-baseline ────────────────────────────────────────────────────

def test_like_products_notebook():
    items = retriever.search_like("ноутбук", "product", top_k=5)
    assert items
    assert all(it.source_type == "product" for it in items)
    assert all(it.score > 0 for it in items)


def test_like_products_with_filter():
    items = retriever.search_like(
        "ноутбук", "product",
        filters={"category": "ноутбук", "price_max": 60000},
        top_k=5,
    )
    assert items
    assert all(it.row["price"] <= 60000 for it in items)
    assert all(it.row["category"] == "ноутбук" for it in items)


def test_like_faq_vernut():
    items = retriever.search_like(
        "вернуть", "faq", filters={"topic": "возврат"}, top_k=3,
    )
    assert items
    assert all(it.row["topic"] == "возврат" for it in items)


def test_like_empty_query():
    assert retriever.search_like("", "product") == []
    assert retriever.search_like("   ", "faq") == []


def test_like_unknown_source():
    with pytest.raises(ValueError):
        retriever.search_like("ноутбук", "unknown")