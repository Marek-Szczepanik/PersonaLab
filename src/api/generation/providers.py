"""Poskytovatelé generativních modelů, lokální Ollama a e-INFRA CZ.

Na jednom místě se tu vytvářejí klienti, zjišťuje seznam modelů a stav služeb
a chyby poskytovatelů se převádějí na srozumitelné hlášky.
"""

import asyncio
from functools import lru_cache

import httpx
import ollama
import openai
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from api.config import settings
from api.repositories.model_info_repository import find_model_info, load_model_info
from api.schemas.model_info import ModelInfo

# Předpona modelů e-INFRA, odliší je od stejně pojmenovaných modelů v Ollamě.
EINFRA_PREFIX = "einfra:"
# Časový limit generování.
GENERATION_TIMEOUT = httpx.Timeout(300, connect=10)
# Časový limit načtení seznamu modelů.
LIST_TIMEOUT = httpx.Timeout(30, connect=5)
# Krátký limit kontroly stavu, aby kontrolka nečekala na nedostupnou službu.
STATUS_TIMEOUT = httpx.Timeout(5, connect=3)


class ProviderError(Exception):
    """Srozumitelná chyba poskytovatele modelů, kterou lze zobrazit uživateli."""


def is_einfra(model: str) -> bool:
    """Zjistí, jestli model běží v e-INFRA CZ."""
    return model.startswith(EINFRA_PREFIX)


def einfra_name(model: str) -> str:
    """Název modelu tak, jak ho zná API e-INFRA."""
    return model.removeprefix(EINFRA_PREFIX)


def einfra_models() -> list[str]:
    """Modely e-INFRA nabízené v aplikaci, jen pokud je nastavený API klíč."""
    return [EINFRA_PREFIX + name for name in settings.einfra_models] if settings.einfra_api_key else []


def ollama_client(timeout: httpx.Timeout = GENERATION_TIMEOUT) -> ollama.AsyncClient:
    """Klient lokální Ollamy, adresu bere z proměnné OLLAMA_HOST."""
    return ollama.AsyncClient(timeout=timeout)


@lru_cache(maxsize=32)
def chat_model(model: str, thinking: bool) -> BaseChatModel:
    """Sdílený chatovací model, u modelů Ollamy s podporou přemýšlení ho vypne."""
    if not is_einfra(model):
        return ChatOllama(model=model, reasoning=False if thinking else None, client_kwargs={"timeout": GENERATION_TIMEOUT})
    if settings.einfra_api_key is None:
        raise ProviderError("Chybí API klíč e-INFRA, doplňte PERSONALAB_EINFRA_API_KEY do .env a restartujte backend.")
    # Počty tokenů posílá API až na konci proudu, jen když o ně požádáme.
    return ChatOpenAI(
        model=einfra_name(model),
        base_url=settings.einfra_base_url,
        api_key=settings.einfra_api_key,
        timeout=GENERATION_TIMEOUT,
        max_retries=1,
        stream_usage=True,
    )


async def supports_thinking(client: ollama.AsyncClient, model: str) -> bool:
    """Zjistí, jestli model v Ollamě umí přemýšlet, u modelů e-INFRA se přemýšlení nevypíná."""
    if is_einfra(model):
        return False
    info = await client.show(model)
    return "thinking" in (info.capabilities or [])


def supports_chat(info: ollama.ShowResponse | BaseException) -> bool:
    """Ponechá jen modely, které umí generovat text."""
    if isinstance(info, BaseException) or info.capabilities is None:
        # Bez údajů o schopnostech model raději nabídneme, případná chyba se zobrazí u odpovědi.
        return True
    return "completion" in info.capabilities


def model_details(known: dict[str, ModelInfo], name: str, size: int | None, provider: str) -> dict[str, object]:
    """Údaje o modelu pro záhlaví matice."""
    info = find_model_info(known, einfra_name(name))
    return {
        "company": info.company if info else None,
        "country": info.country if info else None,
        "released": info.released.isoformat() if info and info.released else None,
        "size": size,
        "provider": provider,
    }


async def list_models() -> dict[str, object]:
    """Vrátí modely Ollamy od nejmenšího, za nimi nastavené modely e-INFRA, a údaje o nich."""
    remote = einfra_models()
    client = ollama_client(LIST_TIMEOUT)
    try:
        response = await client.list()
        sizes = {model.model: model.size for model in response.models if model.model}
        names = list(sizes)
        infos = await asyncio.gather(*(client.show(name) for name in names), return_exceptions=True)
    except (ConnectionError, httpx.ConnectError) as error:
        # Bez Ollamy lze dál používat modely e-INFRA, podklady ale vyžadují embedding model v Ollamě.
        if not remote:
            raise ProviderError("Ollama není dostupná.") from error
        sizes, names, infos = {}, [], []
    finally:
        await client.close()
    local = sorted((name for name, info in zip(names, infos) if supports_chat(info)), key=lambda name: (sizes[name] or 0, name))
    known = load_model_info()
    details = {name: model_details(known, name, sizes[name], "ollama") for name in local}
    details |= {name: model_details(known, name, None, "einfra") for name in remote}
    return {"models": local + remote, "details": details}


async def ollama_status() -> str:
    """Zjistí, jestli lokální Ollama odpovídá."""
    client = ollama_client(STATUS_TIMEOUT)
    try:
        await client.list()
        return "ok"
    except (ConnectionError, httpx.HTTPError, ollama.ResponseError):
        return "unavailable"
    finally:
        await client.close()


async def einfra_status() -> str:
    """Ověří API klíč e-INFRA dotazem na seznam modelů, bez klíče vrátí stav nenastaveno."""
    if settings.einfra_api_key is None:
        return "unconfigured"
    headers = {"Authorization": f"Bearer {settings.einfra_api_key.get_secret_value()}"}
    try:
        async with httpx.AsyncClient(timeout=STATUS_TIMEOUT) as client:
            response = await client.get(settings.einfra_base_url.rstrip("/") + "/models", headers=headers)
    except httpx.HTTPError:
        return "unavailable"
    if response.status_code in (401, 403):
        return "unauthorized"
    return "ok" if response.is_success else "unavailable"


def error_message(error: Exception, model: str) -> str | None:
    """Převede chybu poskytovatele na hlášku pro uživatele, neznámou chybu vrátí jako None."""
    if isinstance(error, ProviderError):
        return str(error)
    if isinstance(error, (ConnectionError, httpx.ConnectError)):
        return "Ollama není dostupná."
    if isinstance(error, (httpx.TimeoutException, openai.APITimeoutError)):
        return "Model neodpověděl v časovém limitu."
    if isinstance(error, ollama.ResponseError):
        return f"Ollama: {error.error}"
    if isinstance(error, openai.AuthenticationError):
        return "e-INFRA odmítla API klíč, zkontrolujte PERSONALAB_EINFRA_API_KEY v .env."
    if isinstance(error, openai.RateLimitError):
        return "e-INFRA: překročen limit požadavků, zkuste to za chvíli znovu."
    if isinstance(error, openai.NotFoundError):
        return f"Model {einfra_name(model)} v e-INFRA není dostupný."
    if isinstance(error, openai.APIConnectionError):
        return "e-INFRA není dostupná."
    if isinstance(error, openai.APIStatusError):
        return f"e-INFRA: chyba {error.status_code}."
    return None
