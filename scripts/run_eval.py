"""Прогон eval_set.csv через парсер + роутер + retriever, вывод markdown-таблицы."""
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.lemmatizer import lemmatize
from app.services.parser import parse
from app.services.retrieval import KeywordRetriever
from app.services.router import Intent, route


def main():
    retriever = KeywordRetriever()

    csv_path = PROJECT_ROOT / "data" / "eval_set.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Не найден файл: {csv_path}")

    with csv_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    print("| ID | Запрос | Интент | Ожидаемо | Топ-3 | Hit@3 |")
    print("|---|---|---|---|---|---|")

    hits_cat = hits_faq = 0
    correct_neg = 0

    for row in rows:
        q = row["query"]
        exp_intent = row["expected_intent"]
        exp = row["expected_id"].strip()

        slots = parse(q)
        intent = route(slots).value
        top3: list[int] = []

        if intent == Intent.CATALOG.value:
            filters = {}
            if slots.category:
                filters["category"] = slots.category
            if slots.budget_max is not None:
                filters["price_max"] = slots.budget_max
            items = retriever.search_fts(lemmatize(q), "product", filters=filters, top_k=3)
            top3 = [it.source_id for it in items]
        elif intent == Intent.FAQ.value:
            filters = {"topic": slots.topic} if slots.topic else {}
            items = retriever.search_fts(lemmatize(q), "faq", filters=filters, top_k=3)
            top3 = [it.source_id for it in items]

        if exp:
            hit = int(exp) in top3
            mark = "✅" if hit else "❌"
            if exp_intent == "catalog" and hit:
                hits_cat += 1
            if exp_intent == "faq" and hit:
                hits_faq += 1
        else:
            hit = len(top3) == 0
            mark = "✅" if hit else "⚠️"
            if hit:
                correct_neg += 1

        top3_str = ", ".join(map(str, top3)) if top3 else "пусто"
        print(f"| {row['id']} | {q} | {intent} | {exp or '—'} | {top3_str} | {mark} |")

    print()
    print(f"**Итог:** Hit@3 catalog = {hits_cat}/10, FAQ = {hits_faq}/10, негативов корректно = {correct_neg}/10")


if __name__ == "__main__":
    main()