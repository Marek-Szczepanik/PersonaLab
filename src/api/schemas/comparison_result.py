"""Uložený výsledek jedné kombinace persony a modelu."""

from typing import Literal

from pydantic import BaseModel

from api.generation.generation_stats import GenerationStats
from api.schemas.answer_analysis import AnswerAnalysis


class ResultChunk(BaseModel):
    """Úryvek podkladů předaný modelu."""

    chunk_id: str
    source: str
    text: str


class ResultSettings(BaseModel):
    """Nastavení, se kterým odpověď vznikla."""

    embedding_model: str | None
    top_k: int
    max_answer_sentences: int


class ComparisonResult(BaseModel):
    """Jeden řádek souboru s výsledky porovnání."""

    run_id: str
    finished_at: str
    question: str
    persona_id: str
    persona_name: str
    model: str
    # Přeskočení i zastavení se na backendu projeví stejně jako přerušení.
    status: Literal["done", "error", "interrupted"]
    answer: str
    error: str | None
    sources: list[str]
    chunks: list[ResultChunk]
    stats: GenerationStats | None
    settings: ResultSettings
    # Starší výsledky analýzu nemají.
    analysis: AnswerAnalysis | None = None
