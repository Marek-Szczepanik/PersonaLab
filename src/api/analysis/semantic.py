"""Porovnání odpovědi s podklady pomocí embeddings z indexu."""

import asyncio
import logging
import math

import httpx
import ollama
from chromadb.errors import ChromaError
from langchain_core.documents import Document

from api.rag.rag_error import RagError
from api.rag.retrieval.retriever import load_index

logger = logging.getLogger(__name__)
# Počet nejbližších úryvků celého indexu pro shodu persony.
PERSONA_NEIGHBOURS = 10


def cosine(first: list[float], second: list[float]) -> float:
    """Kosinová podobnost dvou vektorů."""
    norm = math.hypot(*first) * math.hypot(*second)
    return sum(a * b for a, b in zip(first, second, strict=True)) / norm if norm else 0.0


async def semantic_scores(persona_id: str, answer: str, chunks: list[Document]) -> tuple[float | None, float | None]:
    """Vrátí podobnost odpovědi s předanými úryvky a podíl nejbližších úryvků persony v celém indexu."""
    if not chunks:
        return None, None
    try:
        index = await asyncio.to_thread(load_index)
        if index is None or index.store.embeddings is None:
            return None, None
        vectors = await index.store.embeddings.aembed_documents([answer, *(chunk.page_content for chunk in chunks)])
        neighbours = await asyncio.to_thread(index.store.similarity_search_by_vector, vectors[0], k=PERSONA_NEIGHBOURS)
    except (ConnectionError, httpx.HTTPError, ollama.ResponseError, ChromaError, RagError):
        # Analýza je doplňková, při chybě chybí jen tyto dvě hodnoty.
        logger.warning("Podobnost odpovědi s podklady se nepodařilo spočítat.", exc_info=True)
        return None, None
    groundedness = max(cosine(vectors[0], vector) for vector in vectors[1:])
    persona_match = sum(document.metadata.get("persona_id") == persona_id for document in neighbours) / len(neighbours) if neighbours else None
    return round(groundedness, 3), None if persona_match is None else round(persona_match, 2)
