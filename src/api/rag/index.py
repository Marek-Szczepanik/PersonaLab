"""Načítání podkladů person a přístup k lokální vektorové databázi Chroma."""

import hashlib
from pathlib import Path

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


def create_embeddings(model: str) -> OllamaEmbeddings:
    """Vytvoří klienta embeddings v Ollamě pro zadaný model."""
    return OllamaEmbeddings(model=model)


def persona_source_files(persona_id: str) -> list[Path]:
    """Vrátí podporované soubory ze složky persony."""
    folder = settings.documents_dir / persona_id
    if folder.is_symlink() or not folder.is_dir() or folder.resolve().parent != settings.documents_dir.resolve():
        return []
    return sorted(
        (path for path in folder.iterdir() if path.suffix.lower() in settings.supported_suffixes and not path.is_symlink() and path.is_file()),
        key=lambda path: path.name.casefold(),
    )


def read_source(path: Path) -> tuple[str, str]:
    """Načte text v UTF-8 (případně s BOM) a vrátí ho spolu s otiskem SHA-256 obsahu."""
    data = path.read_bytes()
    return data.decode("utf-8-sig"), hashlib.sha256(data).hexdigest()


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
