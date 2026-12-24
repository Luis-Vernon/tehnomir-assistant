from app.services.parser import parse
from app.services.router import route, Intent
from app.services.retrieval import KeywordRetriever
from app.services.lemmatizer import lemmatize


retriever = KeywordRetriever()

def run(query: str):
    slots = parse(query)
    intent = route(slots)
    print(f"\n>>> {query}")
    print(f"    слоты: {slots}")
    print(f"    интент: {intent.value}")
    if intent == Intent.CATALOG:
        filters = {}
        if slots.category: filters["category"] = slots.category
        if slots.budget_max is not None: filters["price_max"] = slots.budget_max
        items = retriever.search_fts(lemmatize(query), "product", filters=filters, top_k=3)
        for it in items:
            print(f"      {it.score:.2f} {it.row['name']} {it.row['price']}")
    elif intent == Intent.FAQ:
        filters = {"topic": slots.topic} if slots.topic else {}
        items = retriever.search_fts(lemmatize(query), "faq", filters=filters, top_k=3)
        for it in items:
            print(f"      {it.score:.2f} {it.row['question']}")
    elif intent == Intent.CLARIFY:
        print("      → уточняющий вопрос: «Какой товар ищете?»")
    else:
        print("      → эскалация")

for q in [
    "нужен ноутбук до 70 000 для учёбы",
    "смартфон до 30к с хорошей камерой",
    "игровой ноутбук до 100 тысяч",
    "наушники с шумоподавлением",
    "как вернуть товар",
    "сколько идёт доставка",
    "какая гарантия на технику",
    "какие способы оплаты",
    "что-нибудь для учёбы",
    "привет",
    "планшет детский до 20000",
    "телевизор 4k",
]:
    run(q)