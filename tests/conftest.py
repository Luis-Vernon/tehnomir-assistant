import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

DB = Path(__file__).resolve().parent.parent / "data" / "tehnomir.db"

@pytest.fixture(scope="session", autouse=True)
def require_db():
    if not DB.exists():
        pytest.skip(
            "data/tehnomir.db не найден — запусти: "
            "python scripts/init_db.py && python scripts/seed_products.py && "
            "python scripts/seed_faq.py && python scripts/build_fts.py"
        )