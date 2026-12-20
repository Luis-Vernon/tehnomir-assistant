import csv, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models import Faq
from sqlalchemy import delete
from app.db import SessionLocal
from app.services.lemmatizer import lemmatize


def seed():
    db = SessionLocal()
    try:
        db.execute(delete(Faq))
        with open("data/faq.csv", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            count = 0
            for row in reader:
                text_for_lemmas = f"{row['question']} {row['answer']} {row['keywords']}"
                faq = Faq(
                    id=int(row["id"]),
                    question=row["question"],
                    answer=row["answer"],
                    keywords=row["keywords"],
                    topic=row["topic"],
                    source=row["source"],
                    lemmas=lemmatize(text_for_lemmas),
                )
                db.add(faq)
                count += 1
        db.commit()
        print(f"✅ Загружено {count} FAQ")
    finally:
        db.close()


if __name__ == "__main__":
    seed()