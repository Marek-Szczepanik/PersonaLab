"""Automatická analýza jedné odpovědi."""

from pydantic import BaseModel


class AnswerAnalysis(BaseModel):
    """Dodržení pravidel a vztah odpovědi k podkladům."""

    sentences: int
    sentence_limit: int
    over_limit: bool
    foreign_script: bool
    markdown: bool
    mentions_sources: bool
    third_person: bool
    # Nejvyšší kosinová podobnost odpovědi s předanými úryvky, bez podkladů chybí.
    groundedness: float | None
    # Podíl nejbližších úryvků celého indexu, které patří personě, bez podkladů chybí.
    persona_match: float | None
