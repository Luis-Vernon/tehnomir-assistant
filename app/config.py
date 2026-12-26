"""Настройки приложения."""

# Поиск
TOP_K = 3

# Эскалация
CONFIDENCE_THRESHOLD = 0.0

# Ослабление ограничений
BUDGET_RELAX_FACTOR = 2.0
MAX_RELAX_LEVELS = 3   # strict → drop_min_max → drop_budget → drop_tags_brand

# Диалог
MAX_CLARIFY_PER_SESSION = 1
SESSION_TTL_MINUTES = 30   # если последнее сообщение старше — state сбрасывается

# Команды
COMMANDS = {
    "заново": "reset",
    "начать заново": "reset",
    "сброс": "reset",
    "история": "history",
    "что я спрашивал": "history",
}
GREETING_WORDS = {
    "привет", "здравствуйте", "добрый день", "добрый вечер",
    "хай", "hello", "hi", "салют",
}