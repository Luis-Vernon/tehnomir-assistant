"""Загружает products.csv в таблицу products с лемматизацией."""
import sys, csv
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import SessionLocal
from app.models import Product
from app.services.lemmatizer import lemmatize
from sqlalchemy import delete


def seed():
    db = SessionLocal()
    try:
        db.execute(delete(Product))
        with open("data/products.csv", encoding='utf-8') as f:
            reader = csv.DictReader(f)
            count = 0
            for row in reader:
                text_for_lemmas = f"{row['name']} {row['category']} {row['brand']} {row['description']}"
                product = Product(
                    id=int(row["id"]),
                    name=row["name"],
                    category=row["category"],
                    brand=row["brand"],
                    price=float(row["price"]),
                    stock=int(row["stock"]),
                    description=row["description"],
                    attrs_json=row["attrs_json"],
                    lemmas=lemmatize(text_for_lemmas)
                )
                db.add(product)
                count += 1
        db.commit()
        print(f"✅ Загружено {count} товаров")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
