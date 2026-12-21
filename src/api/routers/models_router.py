"""Seznam modelů dostupných v Ollamě."""

import asyncio

import ollama
from fastapi import APIRouter, HTTPException
from httpx import ConnectError

from api.generation.providers import einfra_models, einfra_name
from api.repositories.model_info_repository import find_model_info, load_model_info
from api.schemas.model_info import ModelInfo

router = APIRouter(prefix="/api", tags=["models"])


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


@router.get("/models")
async def get_models():
    """Vrátí modely Ollamy pro generování odpovědí, za nimi nastavené modely e-INFRA, a doplňující údaje o nich."""
    remote = einfra_models()
    client = ollama.AsyncClient()
    try:
        response = await client.list()
        sizes = {model.model: model.size for model in response.models if model.model}
        names = list(sizes)
        infos = await asyncio.gather(*(client.show(name) for name in names), return_exceptions=True)
    except (ConnectionError, ConnectError):
        # Bez Ollamy lze dál používat modely e-INFRA, podklady ale vyžadují embedding model v Ollamě.
        if not remote:
            raise HTTPException(status_code=503, detail="Ollama není dostupná.")
        sizes, names, infos = {}, [], []
    finally:
        await client.close()
    # Od nejmenšího modelu po největší, aby bylo v matici vidět srovnání podle velikosti.
    local = sorted((name for name, info in zip(names, infos) if supports_chat(info)), key=lambda name: (sizes[name] or 0, name))
    known = load_model_info()
    details = {name: model_details(known, name, sizes[name], "ollama") for name in local}
    details |= {name: model_details(known, name, None, "einfra") for name in remote}
    return {"models": local + remote, "details": details}
