from dataclasses import dataclass, field


@dataclass
class CatalogResult:
    products: list[dict] = field(default_factory=list)
    relaxed: bool = False
    reason: str = "empty"
    escalated: bool = False
    escalation_reason: str = ""
    hint: str = ""  # текст-подсказка при эскалации (напр. «минимальная цена Lenovo — 45990»)
    top_score: float = 0.0


@dataclass
class FAQResult:
    answer: str | None = None
    source: str | None = None
    question: str | None = None
    score: float = 0.0
    suggestions: list[str] = field(default_factory=list)


@dataclass
class Answer:
    text: str
    intent: str
    products: list[dict] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)
    confidence: float = 0.0
    escalate: bool = False
    escalation_reason: str = ""
    relaxed: bool = False
