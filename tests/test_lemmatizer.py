from app.services.lemmatizer import lemmatize
import sys
def test_lemmatize_basic():
    # Проверяем, что в результате лемматизации есть слово "ноутбук"
    assert 'ноутбук' in lemmatize("нужен ноутбук до 70 000 для учёбы")


def test_lemmatize_stopwords_removed():
    result = lemmatize("нужен ноутбук для учёбы")
    assert "для" not in result
    assert "нужен" not in result

def test_lemmatize_wordforms():
    assert "ноутбук" in lemmatize("ноутбуки")
    assert "ноутбук" in lemmatize("ноутбука")