"""Lokální vektorová databáze Chroma s úryvky podkladů všech person."""

from dataclasses import dataclass

import chromadb
from chromadb.api import ClientAPI
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

from api.config import settings

# Verze uspořádání dat v kolekci.
INDEX_FORMAT = 2
# Název kolekce s úryvky všech person.
COLLECTION_NAME = "chunks"
# Soubor, podle kterého se pozná existující databáze.
DATABASE_FILE = "chroma.sqlite3"


@dataclass
class RagIndex:
    """Otevřená kolekce úryvků a údaje o jejím stavu."""

    # Revize se mění po každé indexaci.
    revision: int
    embedding_model: str
    store: Chroma


def create_embeddings(model: str) -> OllamaEmbeddings:
    """Vytvoří klienta embeddings v Ollamě pro zadaný model."""
    return OllamaEmbeddings(model=model)


def index_config(embedding_model: str) -> dict[str, str | int]:
    """Nastavení, se kterým index vznikl, při jeho změně se index sestaví znovu."""
    return {
        "format": INDEX_FORMAT,
        "embedding_model": embedding_model,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
    }


def database_exists() -> bool:
    """Zjistí, jestli už indexace databázi vytvořila."""
    return (settings.index_dir / DATABASE_FILE).is_file()


def open_client() -> ClientAPI:
    """Otevře lokální databázi bez odesílání telemetrie."""
    settings.index_dir.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(settings.index_dir), settings=ChromaSettings(anonymized_telemetry=False))


def open_store(client: ClientAPI, embedding_model: str) -> Chroma:
    """Vektorové úložiště nad existující kolekcí s embeddings z Ollamy."""
    return Chroma(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding_function=create_embeddings(embedding_model),
        create_collection_if_not_exists=False,
    )
