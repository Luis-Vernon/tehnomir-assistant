from app.services.catalog import search
from app.services.parser import parse


def test_strict_notebook():
    r = search(parse("нужен ноутбук до 70 000 для учёбы"))
    assert r.reason == "strict"
    assert r.products and all(p["category"] == "ноутбук" for p in r.products)
    assert all(p["price"] <= 70000 for p in r.products)


def test_brand_filter():
    r = search(parse("ноутбук Lenovo до 70000"))
    assert r.products and all(p["brand"] == "Lenovo" for p in r.products)


def test_in_stock_filter():
    r = search(parse("ноутбук в наличии"))
    assert r.products and all(p["stock"] > 0 for p in r.products)


def test_budget_min_max():
    r = search(parse("ноутбук от 30000 до 70000"))
    assert r.products and all(30000 <= p["price"] <= 70000 for p in r.products)


def test_sort_price_asc():
    r = search(parse("ноутбук до 100000 подешевле"))
    if len(r.products) >= 2:
        prices = [p["price"] for p in r.products]
        assert prices == sorted(prices)


def test_feasibility_hint():
    r = search(parse("ноутбук Lenovo до 30000"))
    assert r.escalated is True
    assert r.escalation_reason == "budget_too_low"
    assert r.hint and "Минимальная цена" in r.hint


def test_escalate_budget_too_small():
    r = search(parse("ноутбук до 5000"))
    assert r.escalated is True
    assert r.escalation_reason == "not_found"


def test_escalate_no_category():
    r = search(parse("фотоаппарат до 50 000"))
    assert r.escalated is True
    assert r.escalation_reason == "no_category"


def test_why_present():
    r = search(parse("ноутбук до 70000 для учёбы"))
    assert r.products
    for p in r.products:
        assert "why" in p and "✅" in p["why"]
