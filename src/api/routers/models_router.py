"""Seznam modelů dostupných v Ollamě."""

import asyncio

import ollama
from fastapi import APIRouter, HTTPException
from httpx import ConnectError

from api.repositories.model_info_repository import find_model_info, load_model_info

router = APIRouter(prefix="/api", tags=["models"])


def supports_chat(info: ollama.ShowResponse | BaseException) -> bool:
    """Ponechá modely, které umí generovat text; modely jen pro embeddings vynechá."""
    if isinstance(info, BaseException) or info.capabilities is None:
        # Bez údajů o schopnostech model raději nabídneme, případná chyba se zobrazí u odpovědi.
        return True
    return "completion" in info.capabilities


@router.get("/models")
async def get_models():
    """Vrátí lokálně dostupné modely Ollamy pro generování odpovědí a doplňující údaje o nich."""
    client = ollama.AsyncClient()
    try:
        response = await client.list()
        sizes = {model.model: model.size for model in response.models if model.model}
        names = list(sizes)
        infos = await asyncio.gather(*(client.show(name) for name in names), return_exceptions=True)
    except (ConnectionError, ConnectError):
        raise HTTPException(
            status_code=503,
            detail="Ollama není dostupná."
        )
    finally:
        await client.close()
    # Od nejmenšího modelu po největší, aby bylo v matici vidět srovnání podle velikosti.
    models = sorted((name for name, info in zip(names, infos) if supports_chat(info)), key=lambda name: (sizes[name] or 0, name))
    known = load_model_info()
    details = {}
    for name in models:
        info = find_model_info(known, name)
        details[name] = {
            "company": info.company if info else None,
            "country": info.country if info else None,
            "released": info.released.isoformat() if info and info.released else None,
            "size": sizes[name],
        }
    return {"models": models, "details": details}
