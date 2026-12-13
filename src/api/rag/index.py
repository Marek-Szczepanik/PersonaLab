"""Načítání podkladů person a uložení či načtení lokálního indexu."""

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import OllamaEmbeddings

from api.config import settings
from api.rag.rag_error import RagError
from api.rag.rag_index import RagIndex

# Verze formátu indexu.
INDEX_FORMAT = 1


def create_embeddings(model: str) -> OllamaEmbeddings:
    """Vytvoří klienta embeddings v Ollamě pro zadaný model."""
    return OllamaEmbeddings(model=model)


def persona_source_files(persona_id: str) -> list[Path]:
    """Vrátí soubory .txt a .md přímo ve složce persony; symlinky a cesty mimo složku podkladů přeskočí."""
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


def save_index(embedding_model: str, sources: dict[str, dict[str, dict[str, Any]]], store: InMemoryVectorStore) -> None:
    """Uloží index do jednoho souboru atomickou výměnou, takže nikdy nevznikne napůl zapsaný stav."""
    settings.index_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = settings.index_path.with_name(f"{settings.index_path.name}.{os.getpid()}.tmp")
    data = {
        "format": INDEX_FORMAT,
        "embedding_model": embedding_model,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "sources": sources,
        "store": store.store,
    }
    try:
        with temporary.open("w", encoding="utf-8") as output:
            json.dump(data, output, ensure_ascii=False)
        os.replace(temporary, settings.index_path)
    finally:
        temporary.unlink(missing_ok=True)


def load_index() -> RagIndex | None:
    """Načte uložený index; None znamená, že indexace ještě neproběhla."""
    try:
        with settings.index_path.open(encoding="utf-8") as source:
            data = json.load(source)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise RagError("Index podkladů nelze načíst. Spusťte indexaci znovu.") from error
    try:
        if data["format"] != INDEX_FORMAT:
            raise ValueError("Nepodporovaný formát indexu.")
        entries = data["store"]
        for chunk_id, entry in entries.items():
            # Úložiště obsahuje jen prostá data, proto stačí ověřit jejich tvar.
            if entry["id"] != chunk_id or not isinstance(entry["text"], str) or not isinstance(entry["vector"], list) \
                    or not isinstance(entry["metadata"]["persona_id"], str) or not isinstance(entry["metadata"]["source"], str):
                raise ValueError("Neplatný úryvek v indexu.")
        store = InMemoryVectorStore(embedding=create_embeddings(data["embedding_model"]))
        store.store = entries
        return RagIndex(data["embedding_model"], data["sources"], store)
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise RagError("Index podkladů je poškozený nebo zastaralého formátu. Spusťte indexaci znovu.") from error
