"""Výběr chatovacího modelu podle poskytovatele, lokální Ollamy nebo e-INFRA CZ."""

from functools import lru_cache

import httpx
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from api.config import settings

# Předpona modelů e-INFRA, odliší je od stejně pojmenovaných modelů v Ollamě.
EINFRA_PREFIX = "einfra:"
# Časový limit generování.
GENERATION_TIMEOUT = httpx.Timeout(300, connect=10)


class ProviderError(Exception):
    """Srozumitelná chyba nastavení poskytovatele modelu."""


def is_einfra(model: str) -> bool:
    """Zjistí, jestli model běží v e-INFRA CZ."""
    return model.startswith(EINFRA_PREFIX)


def einfra_name(model: str) -> str:
    """Název modelu tak, jak ho zná API e-INFRA."""
    return model.removeprefix(EINFRA_PREFIX)


def einfra_models() -> list[str]:
    """Modely e-INFRA nabízené v aplikaci, jen pokud je nastavený API klíč."""
    return [EINFRA_PREFIX + name for name in settings.einfra_models] if settings.einfra_api_key else []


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
