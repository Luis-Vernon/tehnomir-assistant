from app.services.parser import parse
from app.services.router import route, Intent


def test_route_catalog_category():
    assert route(parse("нужен ноутбук")) == Intent.CATALOG


def test_route_catalog_budget_only():
    assert route(parse("что-нибудь до 50000")) == Intent.CATALOG


def test_route_faq():
    assert route(parse("как вернуть товар")) == Intent.FAQ


def test_route_clarify_tag():
    assert route(parse("что-нибудь для учёбы")) == Intent.CLARIFY


def test_route_escalate_empty():
    assert route(parse("привет")) == Intent.ESCALATE


def test_route_priority_catalog_over_faq():
    assert route(parse("ноутбук до 70000 с доставкой")) == Intent.CATALOG