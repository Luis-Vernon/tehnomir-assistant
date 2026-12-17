"""Создание таблиц и FTS5 - виртуальных таблиц"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text
from app.db import engine, Base
from app import models  # noqa: F401 — регистрирует модели в Base.metadata


def create_tables():
    Base.metadata.create_all(engine)
    print("✅ Таблицы созданы")


def create_fts():
    with engine.begin() as conn:
        conn.execute(text("""
        CREATE VIRTUAL TABLE IF NOT EXISTS products_fts USING fts5(
        lemmas,
        content='',
        tokenize='unicode61'
        )
        """))
        conn.execute(text("""
        CREATE VIRTUAL TABLE IF NOT EXISTS faq_fts USING fts5(
        lemmas,
        content='',
        tokenize='unicode61'
        )
        """))
    print("✅ FTS5-таблицы созданы")

if __name__ == '__main__':
    create_tables()
    create_fts()
    print("Готово. БД: data/tehnomir.db")
