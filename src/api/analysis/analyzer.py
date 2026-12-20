"""Automatická analýza hotové odpovědi."""

from api.analysis.semantic import semantic_scores
from api.analysis.text_rules import count_sentences, has_foreign_script, has_markdown, mentions_sources, uses_third_person
from api.config import settings
from api.rag.retrieval.retrieval_result import RetrievalResult
from api.schemas.answer_analysis import AnswerAnalysis
from api.schemas.persona import Persona


async def analyze_answer(persona: Persona, answer: str, retrieval: RetrievalResult) -> AnswerAnalysis:
    """Zkontroluje pravidla odpovědi a porovná ji s podklady."""
    sentences = count_sentences(answer)
    groundedness, persona_match = await semantic_scores(persona.id, answer, retrieval.chunks)
    return AnswerAnalysis(
        sentences=sentences,
        sentence_limit=settings.max_answer_sentences,
        over_limit=sentences > settings.max_answer_sentences,
        foreign_script=has_foreign_script(answer),
        markdown=has_markdown(answer),
        mentions_sources=mentions_sources(answer),
        third_person=uses_third_person(answer, persona.name),
        groundedness=groundedness,
        persona_match=persona_match,
    )
