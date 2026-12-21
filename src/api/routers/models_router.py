"""Seznam modelů dostupných pro generování."""

from fastapi import APIRouter, HTTPException

from api.generation.providers import ProviderError, list_models

router = APIRouter(prefix="/api", tags=["models"])


@router.get("/models")
async def get_models():
    """Vrátí modely Ollamy, za nimi nastavené modely e-INFRA, a doplňující údaje o nich."""
    try:
        return await list_models()
    except ProviderError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
