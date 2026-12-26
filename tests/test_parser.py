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


def test_brand_lenovo():
    assert parse("ноутбук lenovo").brand == "Lenovo"


def test_brand_synonym():
    assert parse("смартфон самсунг").brand == "Samsung"


def test_budget_min():
    assert parse("ноутбук от 30000").budget_min == 30000


def test_budget_range():
    s = parse("ноутбук от 30000 до 70000")
    assert s.budget_min == 30000
    assert s.budget_max == 70000


def test_budget_min_thousands():
    assert parse("ноутбук от 30 тысяч").budget_min == 30000


def test_in_stock():
    assert parse("ноутбук в наличии").in_stock is True
    assert parse("ноутбук").in_stock is False


def test_in_stock_negative():
    assert parse("нет в наличии").in_stock is False
    assert parse("есть ли рассрочка").in_stock is False


def test_sort_asc():
    assert parse("а подешевле").sort_by == "price_asc"


def test_sort_desc():
    assert parse("подороже").sort_by == "price_desc"


def test_sort_not_triggered_by_budget_markers():
    s = parse("ноутбук не дороже 70000")
    assert s.budget_max == 70000
    assert s.sort_by is None

    s2 = parse("ноутбук не дешевле 30000")
    assert s2.budget_min == 30000
    assert s2.sort_by is None


def test_command_reset():
    assert parse("заново").command == "reset"


def test_command_history():
    assert parse("история").command == "history"


def test_greeting_privet():
    assert parse("привет").greeting is True


def test_greeting_not_triggered_by_slots():
    s = parse("привет, нужен ноутбук")
    assert s.category == "ноутбук"