"""Souhrn analýzy uložených výsledků."""

from pydantic import BaseModel


class SummaryRow(BaseModel):
    """Průměry za jeden model nebo jednu personu, podíly jsou v rozsahu 0 až 1."""

    name: str
    label: str
    answers: int
    sentences: float | None
    over_limit: float | None
    markdown: float | None
    foreign_script: float | None
    mentions_sources: float | None
    third_person: float | None
    # Podíl odpovědí, které porušily aspoň jedno pravidlo.
    violations: float | None
    groundedness: float | None
    persona_match: float | None
    tokens_per_second: float | None
    # Doba do prvního tokenu bez načtení modelu do paměti.
    first_token_ms: float | None


class ResultsSummary(BaseModel):
    """Souhrn hotových odpovědí podle modelů a person."""

    runs: int
    answers: int
    by_model: list[SummaryRow]
    by_persona: list[SummaryRow]
