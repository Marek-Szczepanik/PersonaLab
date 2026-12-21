"""Generování odpovědí pro kombinace person a modelů, každá buňka jako proud stavových událostí."""

import json
import logging
import time
from collections.abc import AsyncGenerator, AsyncIterator, Mapping
from datetime import datetime

from anyio import CancelScope
from langchain_core.messages import AIMessageChunk
from langchain_core.messages.ai import UsageMetadata

from api.analysis.analyzer import analyze_answer
from api.config import settings
from api.generation.generation_stats import GenerationStats
from api.generation.providers import chat_model, error_message, ollama_client, supports_thinking
from api.rag.rag_error import RagError
from api.rag.retrieval.prompt import build_messages
from api.rag.retrieval.retrieval_result import RetrievalResult
from api.rag.retrieval.retriever import retrieve
from api.repositories.result_repository import append_result
from api.schemas.answer_analysis import AnswerAnalysis
from api.schemas.comparison_request import ComparisonRequest
from api.schemas.comparison_result import ComparisonResult, ResultChunk, ResultSettings
from api.schemas.persona import Persona

logger = logging.getLogger(__name__)


def encode_event(persona_id: str, model: str, status: str, **details: object) -> str:
    """Zakóduje jednu stavovou událost jako samostatný řádek JSON."""
    return json.dumps({"persona_id": persona_id, "model": model, "status": status, **details}, ensure_ascii=False) + "\n"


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


async def generate_comparison(data: ComparisonRequest, personas: dict[str, Persona]) -> AsyncIterator[str]:
    """Průběžně předává text odpovědi, podklady, měření a analýzu.

    Při odpojení klienta Starlette generátor zruší, zrušení projde až do spojení s modelem.
    """
    for model in data.models:
        for persona_id in data.persona_ids:
            yield encode_event(persona_id, model, "waiting")

    client = ollama_client()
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
                usage: UsageMetadata | None = None
                finish_reason: object = None
                first_token = None
                try:
                    # Podklady se hledají před generováním, i tuto fázi lze přeskočit nebo zastavit.
                    started = time.perf_counter()
                    retrieval = await retrieve(persona_id, data.question)
                    retrieved = time.perf_counter()
                    yield encode_event(persona_id, model, "generating", context=retrieval.metadata())
                    if model not in thinking_models:
                        thinking_models[model] = await supports_thinking(client, model)
                    thinking = thinking_models[model]
                    messages = build_messages(personas[persona_id].system_prompt, data.question, retrieval)
                    stream = chat_model(model, thinking).astream(messages)
                    async for chunk in stream:
                        # Ollama posílá důvod ukončení jako done_reason, API kompatibilní s OpenAI jako finish_reason.
                        finish_reason = chunk.response_metadata.get("done_reason") or chunk.response_metadata.get("finish_reason") or finish_reason
                        if chunk.response_metadata.get("done"):
                            metadata = chunk.response_metadata
                        if chunk.usage_metadata:
                            usage = chunk.usage_metadata
                        if chunk.text:
                            first_token = first_token or time.perf_counter()
                            text += chunk.text
                            yield encode_event(persona_id, model, "generating", text=text)
                    stats = GenerationStats.measure(started, retrieved, first_token, time.perf_counter(), metadata, usage)
                    if finish_reason is None:
                        error = "Spojení s modelem skončilo před dokončením odpovědi."
                    elif finish_reason == "length":
                        error = "Model dosáhl limitu délky před dokončením odpovědi."
                    elif not text.strip() and thinking and stats.output_tokens:
                        # Přemýšlení se do odpovědi nepředává, model ale tokeny vygeneroval.
                        error = "Model vygeneroval pouze interní přemýšlení bez výsledné odpovědi."
                    elif not text.strip():
                        error = "Model vrátil prázdnou odpověď."
                    else:
                        # Analýza proběhne před stavem Hotovo, aby se uložila spolu s odpovědí.
                        analysis = await analyze_answer(personas[persona_id], text, retrieval)
                    finished = True
                except RagError as exception:
                    error = f"Podklady nelze připravit: {exception}"
                except Exception as exception:
                    error = error_message(exception, model)
                    if error is None:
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
            await client.close()
