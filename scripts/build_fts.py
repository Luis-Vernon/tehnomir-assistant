"""Пересобирает FTS5-индексы из таблиц products и faq. Идемпотентно."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text
from app.db import engine


def rebuild():
    with engine.begin() as conn:
        # products
        conn.execute(text("INSERT INTO products_fts(products_fts) VALUES('delete-all')"))
        result = conn.execute(text("SELECT id, lemmas FROM products WHERE lemmas != ''"))
        rows = result.fetchall()
        for row in rows:
            conn.execute(
                text("INSERT INTO products_fts(rowid, lemmas) VALUES(:id, :lemmas)"),
                {'id': row[0], 'lemmas': row[1]}
            )
        print(f"✅ products_fts: {len(rows)} записей")

        # faq
        conn.execute(text("INSERT INTO faq_fts(faq_fts) VALUES('delete-all')"))
        result = conn.execute(text("SELECT id, lemmas FROM faq WHERE lemmas != ''"))
        rows = result.fetchall()
        for row in rows:
            conn.execute(
                text("INSERT INTO faq_fts(rowid, lemmas) VALUES(:id, :lemmas)"),
                {"id": row[0], "lemmas": row[1]}
            )
        print(f"✅ faq_fts: {len(rows)} записей")

if __name__ == "__main__":
    rebuild()