"""Načtený index podkladů."""

from dataclasses import dataclass

from langchain_chroma import Chroma


@dataclass
class RagIndex:
    """Otevřená kolekce úryvků a údaje o jejím stavu."""

    # Revize se mění po každé indexaci, která index upravila.
    revision: int
    embedding_model: str
    store: Chroma
