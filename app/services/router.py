from enum import StrEnum
from app.services.parser import Slots


class Intent(StrEnum):
    CATALOG = "catalog"
    FAQ = "faq"
    CLARIFY = "clarify"
    ESCALATE = "escalate"


def route(slots: Slots) -> Intent:
    """Правила маршрутизации.
        Приоритет:
        1. category или budget_max → CATALOG (подбор товара)
        2. topic → FAQ (типовой вопрос)
        3. иначе → CLARIFY (спросить категорию) или ESCALATE
        """
    if slots.category or slots.budget_max is not None:
        return Intent.CATALOG
    if slots.topic:
        return Intent.FAQ
    # Ни категории, ни темы — уточняем
    if slots.tags:
        # есть тег (например, «для учёбы»), но нет категории — спросим категорию
        return Intent.CLARIFY
    return Intent.ESCALATE
