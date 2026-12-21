"""Vyhledání podkladů persony v lokálním indexu před generováním odpovědi."""

import asyncio
from collections import OrderedDict

import httpx
import ollama
from chromadb.api import ClientAPI
from chromadb.errors import ChromaError, NotFoundError
from langchain_chroma import Chroma
from langchain_core.documents import Document

from api.config import settings
from api.rag.rag_error import RagError
from api.rag.sources import persona_source_files, read_source
from api.rag.store import COLLECTION_NAME, INDEX_FORMAT, RagIndex, database_exists, open_client, open_store
from api.rag.retrieval.retrieval_result import RetrievalResult

# Návod k nové indexaci.
REINDEX_HINT = "Spusťte indexaci příkazem python -m api.rag."
# Počet zapamatovaných výsledků vyhledávání.
SEARCH_CACHE_SIZE = 64

# Otevřená databáze.
_client: ClientAPI | None = None
# Úložiště otevřené pro jednu revizi indexu.
_store: tuple[int, Chroma] | None = None
# Otisky zaindexovaných souborů person pro jednu revizi indexu.
_indexed: tuple[int, dict[str, dict[str, str]]] = (0, {})
# Zapamatované výsledky vyhledávání.
_results: OrderedDict[tuple[int, str, str], list[Document]] = OrderedDict()


def load_index() -> RagIndex | None:
    """Otevře kolekci úryvků, nebo vrátí None, pokud indexace ještě neproběhla."""
    global _client, _store
    if not database_exists():
        return None
    if _client is None:
        _client = open_client()
    try:
        collection = _client.get_collection(COLLECTION_NAME)
    except NotFoundError:
        return None
    metadata = collection.metadata or {}
    model, revision = metadata.get("embedding_model"), metadata.get("revision")
    if metadata.get("format") != INDEX_FORMAT or not isinstance(model, str) or not isinstance(revision, int):
        raise RagError(f"Index podkladů je zastaralého formátu. {REINDEX_HINT}")
    if _store is None or _store[0] != revision:
        if _store is not None:
            # Chroma drží vyhledávací index v paměti, změny z indexace se projeví až po novém otevření databáze.
            _client.clear_system_cache()
            _client = open_client()
        _store = (revision, open_store(_client, model))
    return RagIndex(revision, model, _store[1])


def indexed_sources(index: RagIndex, persona_id: str) -> dict[str, str]:
    """Vrátí otisky zaindexovaných souborů persony, z databáze je čte jen jednou za revizi."""
    global _indexed
    if _indexed[0] != index.revision:
        _indexed = (index.revision, {})
    files = _indexed[1].get(persona_id)
    if files is None:
        files = {}
        for metadata in index.store.get(where={"persona_id": persona_id}, include=["metadatas"])["metadatas"]:
            name, digest = str(metadata["source"]), str(metadata.get("sha256"))
            # Různé otisky v jednom souboru zůstanou po nedokončené indexaci a soubor se pak bere jako změněný.
            files[name] = digest if files.get(name, digest) == digest else ""
        _indexed[1][persona_id] = files
    return files


def current_sources(persona_id: str) -> dict[str, str] | None:
    """Vrátí otisky aktuálních neprázdných souborů persony, None znamená nečitelný soubor."""
    current = {}
    for path in persona_source_files(persona_id):
        try:
            text, digest = read_source(path)
        except (OSError, UnicodeDecodeError):
            return None
        if text.strip():
            current[path.name] = digest
    return current


async def search(index: RagIndex, persona_id: str, question: str) -> list[Document]:
    """Vytvoří embedding otázky a vyhledá nejpodobnější úryvky výhradně dané persony."""
    embeddings = index.store.embeddings
    if embeddings is None:
        raise RagError(f"Index nemá nastavený embedding model. {REINDEX_HINT}")
    try:
        vector = await embeddings.aembed_query(question)
    except (ConnectionError, httpx.ConnectError) as error:
        raise RagError("Ollama není dostupná, podklady nelze vyhledat.") from error
    except httpx.TimeoutException as error:
        raise RagError("Embedding model neodpověděl v časovém limitu.") from error
    except ollama.ResponseError as error:
        if error.status_code == 404:
            raise RagError(f"Embedding model {index.embedding_model} není v Ollamě. "
                           f"Stáhněte ho příkazem ollama pull {index.embedding_model}.") from error
        raise RagError(f"Embedding model {index.embedding_model} selhal: {error.error}") from error
    chunks = await asyncio.to_thread(
        index.store.similarity_search_by_vector, vector, k=settings.top_k, filter={"persona_id": persona_id},
    )
    # Pojistka proti chybě ve filtru: cizí podklady se modelu nikdy nepředají.
    if any(chunk.metadata.get("persona_id") != persona_id for chunk in chunks):
        raise RagError("Vyhledávání vrátilo podklady jiné persony.")
    return chunks


async def retrieve(persona_id: str, question: str) -> RetrievalResult:
    """Vrátí podklady persony pro otázku."""
    if not persona_source_files(persona_id):
        return RetrievalResult()
    try:
        index = await asyncio.to_thread(load_index)
        if index is None:
            raise RagError(f"Persona má podklady, ale index ještě neexistuje. {REINDEX_HINT}")
        indexed = await asyncio.to_thread(indexed_sources, index, persona_id)
        current = await asyncio.to_thread(current_sources, persona_id)
        if not indexed:
            # Prázdné soubory nedávají žádné úryvky, persona je pak bez podkladů.
            if current == {}:
                return RetrievalResult()
            raise RagError(f"Podklady persony nejsou zaindexované. {REINDEX_HINT}")
        warning = f"Podklady se od poslední indexace změnily. {REINDEX_HINT}" if current != indexed else None

        key = (index.revision, persona_id, question)
        chunks = _results.get(key)
        if chunks is None:
            chunks = await search(index, persona_id, question)
            _results[key] = chunks
            while len(_results) > SEARCH_CACHE_SIZE:
                _results.popitem(last=False)
        else:
            _results.move_to_end(key)
    except ChromaError as error:
        raise RagError("Index podkladů nelze načíst. Pokud právě běží indexace, zkuste to po jejím dokončení.") from error
    return RetrievalResult(chunks, warning, index.embedding_model)
