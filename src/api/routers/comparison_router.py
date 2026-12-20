"""Generování odpovědí pro jednotlivé kombinace person a modelů s podklady persony."""

import asyncio
import json
import logging
import time
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Mapping
from datetime import datetime
from functools import lru_cache
from typing import TypeVar

import httpx
import ollama
from anyio import CancelScope
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessageChunk
from langchain_ollama import ChatOllama

from api.analysis.analyzer import analyze_answer
from api.config import settings
from api.generation.generation_stats import GenerationStats
from api.rag.rag_error import RagError
from api.rag.retrieval.prompt import build_messages
from api.rag.retrieval.retrieval_result import RetrievalResult
from api.rag.retrieval.retriever import retrieve
from api.repositories.persona_repository import load_personas
from api.repositories.result_repository import append_result
from api.schemas.comparison_request import ComparisonRequest
from api.schemas.answer_analysis import AnswerAnalysis
from api.schemas.comparison_result import ComparisonResult, ResultChunk, ResultSettings
from api.schemas.persona import Persona

router = APIRouter(prefix="/api", tags=["comparison"])
logger = logging.getLogger(__name__)
OperationResult = TypeVar("OperationResult")
# Časový limit spojení s Ollamou.
OLLAMA_TIMEOUT = httpx.Timeout(300, connect=10)


def encode_event(persona_id: str, model: str, status: str, **details: object) -> str:
    """Zakóduje jednu stavovou událost jako samostatný řádek JSON."""
    return json.dumps({"persona_id": persona_id, "model": model, "status": status, **details}, ensure_ascii=False) + "\n"


async def wait_for_disconnect(request: Request) -> None:
    """Sleduje zavření spojení, aby šlo zrušit i dlouho běžící volání Ollamy."""
    while not await request.is_disconnected():
        await asyncio.sleep(0.1)


async def await_connected(operation: Awaitable[OperationResult], disconnected: asyncio.Task[None]) -> OperationResult | None:
    """Vyčká na operaci a při odpojení klienta ji zruší včetně spojení s Ollamou."""
    task = asyncio.ensure_future(operation)
    try:
        completed, _ = await asyncio.wait({task, disconnected}, return_when=asyncio.FIRST_COMPLETED)
        if disconnected in completed:
            return None
        return task.result()
    finally:
        with CancelScope(shield=True):
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


def save_result(
    data: ComparisonRequest, persona: Persona, model: str, answer: str, error: str | None, finished: bool,
    retrieval: RetrievalResult | None, stats: GenerationStats | None, analysis: AnswerAnalysis | None,
) -> None:
    """Uloží výsledek buňky, chyba zápisu ale porovnání nepřeruší."""
    if data.run_id is None:
        return
    chunks = retrieval.chunks if retrieval else []
    try:
        append_result(ComparisonResult(
            run_id=data.run_id,
            finished_at=datetime.now().astimezone().isoformat(timespec="seconds"),
            question=data.question,
            persona_id=persona.id,
            persona_name=persona.name,
            model=model,
            status="error" if error else "done" if finished else "interrupted",
            answer=answer,
            error=error,
            sources=retrieval.sources if retrieval else [],
            chunks=[ResultChunk(chunk_id=chunk.metadata["chunk_id"], source=chunk.metadata["source"], text=chunk.page_content) for chunk in chunks],
            stats=stats,
            settings=ResultSettings(
                embedding_model=retrieval.embedding_model if retrieval else None,
                top_k=settings.top_k,
                max_answer_sentences=settings.max_answer_sentences,
            ),
            analysis=analysis,
        ))
    except OSError:
        logger.exception("Výsledek porovnání %s se nepodařilo uložit.", data.run_id)


@lru_cache(maxsize=32)
def chat_model(model: str, thinking: bool) -> ChatOllama:
    """Sdílený chatovací model, u modelů s podporou přemýšlení ho vypne."""
    return ChatOllama(model=model, reasoning=False if thinking else None, client_kwargs={"timeout": OLLAMA_TIMEOUT})


async def generate_comparison(data: ComparisonRequest, personas: dict[str, Persona], request: Request) -> AsyncIterator[str]:
    """Průběžně předává text odpovědi, podklady a měření generování."""
    for model in data.models:
        for persona_id in data.persona_ids:
            yield encode_event(persona_id, model, "waiting")

    client = ollama.AsyncClient(timeout=OLLAMA_TIMEOUT)
    disconnected = asyncio.create_task(wait_for_disconnect(request))
    # Podpora přemýšlení se zjišťuje jednou pro každý model v požadavku.
    thinking_models: dict[str, bool] = {}
    stream: AsyncIterator[AIMessageChunk] | None = None
    try:
        # Stejný model obslouží všechny persony před přechodem na další model.
        for model in data.models:
            for persona_id in data.persona_ids:
                yield encode_event(persona_id, model, "generating")
                text = ""
                error: str | None = None
                finished = False
                retrieval: RetrievalResult | None = None
                stats: GenerationStats | None = None
                analysis: AnswerAnalysis | None = None
                metadata: Mapping[str, object] = {}
                first_token = None
                try:
                    # Podklady se hledají před generováním, i tuto fázi lze přeskočit nebo zastavit.
                    started = time.perf_counter()
                    retrieval = await await_connected(retrieve(persona_id, data.question), disconnected)
                    if retrieval is None:
                        return
                    retrieved = time.perf_counter()
                    yield encode_event(persona_id, model, "generating", context=retrieval.metadata())
                    if model not in thinking_models:
                        info = await await_connected(client.show(model), disconnected)
                        if info is None:
                            return
                        thinking_models[model] = "thinking" in (info.capabilities or [])
                    thinking = thinking_models[model]
                    messages = build_messages(personas[persona_id].system_prompt, data.question, retrieval)
                    stream = chat_model(model, thinking).astream(messages)
                    while True:
                        try:
                            chunk = await await_connected(anext(stream), disconnected)
                        except StopAsyncIteration:
                            break
                        if chunk is None:
                            return
                        # Poslední část odpovědi nese důvod ukončení, počty tokenů a časy z Ollamy.
                        if chunk.response_metadata.get("done"):
                            metadata = chunk.response_metadata
                        if chunk.text:
                            first_token = first_token or time.perf_counter()
                            text += chunk.text
                            yield encode_event(persona_id, model, "generating", text=text)
                    stats = GenerationStats.measure(started, retrieved, first_token, time.perf_counter(), metadata)
                    if not metadata:
                        error = "Spojení s Ollamou skončilo před dokončením odpovědi."
                    elif metadata.get("done_reason") == "length":
                        error = "Model dosáhl limitu délky před dokončením odpovědi."
                    elif not text.strip() and thinking and stats.output_tokens:
                        # Přemýšlení se do odpovědi nepředává, model ale tokeny vygeneroval.
                        error = "Model vygeneroval pouze interní přemýšlení bez výsledné odpovědi."
                    elif not text.strip():
                        error = "Model vrátil prázdnou odpověď."
                    else:
                        # Analýza proběhne před stavem Hotovo, aby se uložila spolu s odpovědí.
                        analysis = await await_connected(analyze_answer(personas[persona_id], text, retrieval), disconnected)
                        if analysis is None:
                            return
                    finished = True
                except RagError as exception:
                    error = f"Podklady nelze připravit: {exception}"
                except (ConnectionError, httpx.ConnectError):
                    error = "Ollama není dostupná."
                except httpx.TimeoutException:
                    error = "Model neodpověděl v časovém limitu."
                except ollama.ResponseError as exception:
                    error = f"Ollama: {exception.error}"
                except Exception:
                    logger.exception("Generování selhalo pro personu %s a model %s.", persona_id, model)
                    error = "Odpověď se nepodařilo vygenerovat."
                finally:
                    if isinstance(stream, AsyncGenerator):
                        with CancelScope(shield=True):
                            await stream.aclose()
                    stream = None
                    # Ukládá se i přerušená buňka, proto zápis probíhá ve finally.
                    save_result(data, personas[persona_id], model, text, error, finished, retrieval, stats, analysis)
                details = {"stats": stats.to_dict()} if stats else {}
                if error:
                    yield encode_event(persona_id, model, "error", error=error, **details)
                else:
                    yield encode_event(persona_id, model, "done", text=text, analysis=analysis and analysis.model_dump(), **details)
    finally:
        # Uzavření spojení musí doběhnout i při zrušení celé streamovací odpovědi.
        with CancelScope(shield=True):
            disconnected.cancel()
            await asyncio.gather(disconnected, return_exceptions=True)
            await client.close()


@router.post("/compare")
async def compare(data: ComparisonRequest, request: Request) -> StreamingResponse:
    """Ověří persony a vrací průběžné stavy i odpovědi proudem NDJSON."""
    try:
        personas = {persona.id: persona for persona in load_personas()}
    except OSError as error:
        raise HTTPException(500, "Konfigurace person se nepodařilo načíst.") from error
    if any(persona_id not in personas for persona_id in data.persona_ids):
        raise HTTPException(422, "Některá vybraná persona už není dostupná. Obnovte seznam person.")
    return StreamingResponse(
        generate_comparison(data, personas, request),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
