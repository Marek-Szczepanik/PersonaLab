"""Ověření dostupnosti backendu, Ollamy a e-INFRA CZ."""

import asyncio

import httpx
import ollama
from fastapi import APIRouter

from api.config import settings

router = APIRouter(prefix="/api", tags=["health"])
# Krátký limit, aby kontrolka nečekala na nedostupnou službu.
HEALTH_TIMEOUT = httpx.Timeout(5, connect=3)


async def ollama_status() -> str:
    """Zjistí, jestli lokální Ollama odpovídá."""
    client = ollama.AsyncClient(timeout=HEALTH_TIMEOUT)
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
        async with httpx.AsyncClient(timeout=HEALTH_TIMEOUT) as client:
            response = await client.get(settings.einfra_base_url.rstrip("/") + "/models", headers=headers)
    except httpx.HTTPError:
        return "unavailable"
    if response.status_code in (401, 403):
        return "unauthorized"
    return "ok" if response.is_success else "unavailable"


@router.get("/health")
async def health():
    """Vrátí stav backendu a služeb, na kterých závisí generování a podklady."""
    ollama_state, einfra_state = await asyncio.gather(ollama_status(), einfra_status())
    return {"status": "ok", "ollama": ollama_state, "einfra": einfra_state}
