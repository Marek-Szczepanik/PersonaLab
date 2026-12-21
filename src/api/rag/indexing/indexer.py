"""Aktualizuje index podkladů person v lokální databázi Chroma."""

import argparse
import sys
import time
from dataclasses import dataclass

import httpx
import ollama
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection
from chromadb.errors import ChromaError, NotFoundError
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from api.config import PROJECT_DIR, settings
from api.rag.rag_error import RagError
from api.rag.sources import persona_source_files, read_source
from api.rag.store import COLLECTION_NAME, create_embeddings, index_config, open_client, open_store
from api.repositories.persona_repository import load_personas

# Úrovně nadpisů, podle kterých se dělí Markdown.
MARKDOWN_HEADERS = [("#" * level, f"h{level}") for level in range(1, 7)]


def split_document(text: str, suffix: str) -> list[str]:
    """Rozdělí dokument na úryvky, Markdown navíc podle nadpisů."""
    if suffix.lower() != ".md":
        return RecursiveCharacterTextSplitter(chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap).split_text(text)
    parts = []
    for section in MarkdownHeaderTextSplitter(MARKDOWN_HEADERS, strip_headers=True).split_text(text):
        heading = " > ".join(str(section.metadata[key]) for _, key in MARKDOWN_HEADERS if key in section.metadata)
        prefix = f"{heading}\n\n" if heading else ""
        size = max(settings.chunk_size - len(prefix), settings.chunk_size // 2)
        splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=min(settings.chunk_overlap, size // 4))
        parts.extend(prefix + part for part in splitter.split_text(section.page_content))
    return parts


# Počet úryvků v jedné dávce embeddings.
EMBED_BATCH_SIZE = 32
# Nejvyšší počet ID v jednom mazání.
DELETE_BATCH_SIZE = 1000


@dataclass
class SourceFile:
    """Úryvky jednoho souboru připravené k uložení."""

    persona_id: str
    name: str
    sha256: str
    chunks: list[Document]


def collect_sources() -> tuple[list[str], list[SourceFile]]:
    """Načte dokumenty existujících person a rozdělí je na úryvky s identifikačními metadaty."""
    try:
        persona_ids = [persona.id for persona in load_personas()]
    except OSError as error:
        raise RagError("Konfigurace person se nepodařilo načíst.") from error

    if settings.documents_dir.is_dir():
        for folder in sorted(settings.documents_dir.iterdir()):
            if folder.is_dir() and folder.name not in persona_ids:
                print(f"Varování: složka data/documents/{folder.name} neodpovídá žádné personě, přeskakuji ji.")

    sources = []
    for persona_id in persona_ids:
        for path in persona_source_files(persona_id):
            label = f"data/documents/{persona_id}/{path.name}"
            try:
                text, digest = read_source(path)
            except UnicodeDecodeError as error:
                raise RagError(f"Soubor {label} není v kódování UTF-8. Uložte ho jako UTF-8 a indexaci zopakujte.") from error
            except OSError as error:
                raise RagError(f"Soubor {label} nelze přečíst.") from error
            chunks = []
            for number, part in enumerate(split_document(text, path.suffix)):
                chunk_id = f"{persona_id}/{path.name}#{number}"
                chunks.append(Document(
                    id=chunk_id,
                    page_content=part,
                    metadata={"persona_id": persona_id, "source": path.name, "chunk_id": chunk_id, "sha256": digest},
                ))
            sources.append(SourceFile(persona_id, path.name, digest, chunks))
    return persona_ids, sources


def prepare_collection(client: ClientAPI, model: str, rebuild: bool) -> Collection:
    """Vrátí kolekci úryvků, při změně nastavení nebo na vyžádání ji vytvoří znovu."""
    config = index_config(model)
    try:
        collection = client.get_collection(COLLECTION_NAME)
    except NotFoundError:
        collection = None
    if collection is not None:
        metadata = collection.metadata or {}
        if not rebuild and all(metadata.get(key) == value for key, value in config.items()):
            return collection
        print("Sestavuji index celý znovu." if rebuild else "Nastavení indexu se změnilo, sestavuji ho celý znovu.")
        client.delete_collection(COLLECTION_NAME)
    return client.create_collection(
        COLLECTION_NAME,
        metadata={**config, "revision": time.time_ns()},
        configuration={"hnsw": {"space": "cosine"}},
    )


def indexed_files(collection: Collection) -> dict[tuple[str, str], dict[str, str]]:
    """Načte ID a otisky uložených úryvků seskupené podle persony a souboru."""
    result = collection.get(include=["metadatas"])
    files: dict[tuple[str, str], dict[str, str]] = {}
    for chunk_id, metadata in zip(result["ids"], result["metadatas"] or [], strict=True):
        files.setdefault((str(metadata["persona_id"]), str(metadata["source"])), {})[chunk_id] = str(metadata.get("sha256"))
    return files


def delete_chunks(collection: Collection, ids: list[str]) -> None:
    """Smaže úryvky po dávkách."""
    for start in range(0, len(ids), DELETE_BATCH_SIZE):
        collection.delete(ids=ids[start:start + DELETE_BATCH_SIZE])


def update_index(collection: Collection, store: Chroma, sources: list[SourceFile]) -> tuple[int, int, int]:
    """Uloží jen nové a změněné soubory a odstraní úryvky smazaných souborů."""
    indexed = indexed_files(collection)
    changed = unchanged = 0
    for source in sources:
        old = indexed.pop((source.persona_id, source.name), {})
        ids = [str(chunk.id) for chunk in source.chunks]
        if set(old) == set(ids) and set(old.values()) <= {source.sha256}:
            unchanged += 1
            continue
        print(f"  {source.persona_id}/{source.name}: úryvků {len(ids)}", flush=True)
        # Nové úryvky přepíšou staré se stejným ID, takže při chybě embeddings soubor z indexu nezmizí.
        for start in range(0, len(source.chunks), EMBED_BATCH_SIZE):
            batch = source.chunks[start:start + EMBED_BATCH_SIZE]
            store.add_documents(batch, ids=[str(chunk.id) for chunk in batch])
        delete_chunks(collection, sorted(set(old) - set(ids)))
        changed += 1
    delete_chunks(collection, [chunk_id for chunks in indexed.values() for chunk_id in chunks])
    return changed, unchanged, len(indexed)


def main() -> int:
    """Aktualizuje index podle aktuálních dokumentů, takže nevznikají duplicity ani zbytky smazaných souborů."""
    parser = argparse.ArgumentParser(prog="python -m api.rag", description="Indexace podkladů person.")
    parser.add_argument("--rebuild", action="store_true", help="sestaví celý index znovu")
    args = parser.parse_args()
    model = settings.embed_model
    location = settings.index_dir.relative_to(PROJECT_DIR).as_posix() if settings.index_dir.is_relative_to(PROJECT_DIR) else str(settings.index_dir)
    try:
        persona_ids, sources = collect_sources()
        # Ověření modelu před změnou indexu, aby chybějící model nesmazal stávající index.
        create_embeddings(model).embed_query("test")
        client = open_client()
        collection = prepare_collection(client, model, args.rebuild)
        try:
            print(f"Aktualizuji index embedding modelem {model}…", flush=True)
            changed, unchanged, removed = update_index(collection, open_store(client, model), sources)
        finally:
            # Nová revize zneplatní výsledky vyhledávání zapamatované v backendu, i když indexace skončila chybou.
            collection.modify(metadata={**(collection.metadata or {}), "revision": time.time_ns()})
    except RagError as error:
        print(f"Chyba: {error}", file=sys.stderr)
        return 1
    except (ConnectionError, httpx.ConnectError):
        print("Chyba: Ollama není dostupná. Spusťte ji a indexaci zopakujte.", file=sys.stderr)
        return 1
    except ollama.ResponseError as error:
        if error.status_code == 404:
            print(f"Chyba: Embedding model {model} není v Ollamě. Stáhněte ho příkazem: ollama pull {model}", file=sys.stderr)
        else:
            print(f"Chyba Ollamy: {error.error}", file=sys.stderr)
        return 1
    except (ChromaError, OSError) as error:
        print(f"Chyba: Databázi indexu v {location}/ nelze použít ({error}). Zkuste indexaci s přepínačem --rebuild.", file=sys.stderr)
        return 1

    print(f"Index v {location}/ je aktuální. Změněno souborů: {changed}, beze změny: {unchanged}, odstraněno: {removed}.")
    for persona_id in persona_ids:
        files = [source for source in sources if source.persona_id == persona_id]
        if files:
            print(f"  {persona_id}: souborů {len(files)}, úryvků {sum(len(source.chunks) for source in files)}")
        else:
            print(f"  {persona_id}: bez podkladů")
    return 0
