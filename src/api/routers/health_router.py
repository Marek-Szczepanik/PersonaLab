"""Ověření dostupnosti backendu, Ollamy a e-INFRA CZ."""

import asyncio

from fastapi import APIRouter

from api.generation.providers import einfra_status, ollama_status

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health():
    """Vrátí stav backendu a služeb, na kterých závisí generování a podklady."""
    ollama_state, einfra_state = await asyncio.gather(ollama_status(), einfra_status())
    return {"status": "ok", "ollama": ollama_state, "einfra": einfra_state}
