from app.services.parser import parse


def test_budget_with_colon():
    assert parse("Бюджет: 5000").budget_max == 5000

def test_budget_with_dash():
    assert parse("бюджет — 12000").budget_max == 12000

def test_budget_tr_suffix():
    assert parse("до 70 т.р.").budget_max == 70000

def test_budget_not_from_screen():
    assert parse("экран до 15.6 дюйма").budget_max is None

def test_budget_not_from_storage():
    assert parse("SSD до 512 ГБ").budget_max is None

def test_budget_max_among_many():
    assert parse("бюджет 5000, максимум 10000").budget_max == 10000

def test_category_wordform():
    assert parse("выбор ноутбука").category == "ноутбук"

def test_tag_wordform():
    assert "фотошоп" in parse("ноутбук для фотошопа").tags

def test_smart_watch_hyphen():
    assert parse("смарт-часы до 15000").category == "умные часы"

def test_hours_not_watch_category():
    assert parse("в какие часы работает пункт выдачи").category is None