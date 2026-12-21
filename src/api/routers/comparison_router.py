"""Endpoint porovnání, samotné generování je v api.generation.comparison."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from api.generation.comparison import generate_comparison
from api.repositories.persona_repository import load_personas
from api.schemas.comparison_request import ComparisonRequest

router = APIRouter(prefix="/api", tags=["comparison"])


@router.post("/compare")
async def compare(data: ComparisonRequest) -> StreamingResponse:
    """Ověří persony a vrací průběžné stavy i odpovědi proudem NDJSON."""
    try:
        personas = {persona.id: persona for persona in load_personas()}
    except OSError as error:
        raise HTTPException(500, "Konfigurace person se nepodařilo načíst.") from error
    if any(persona_id not in personas for persona_id in data.persona_ids):
        raise HTTPException(422, "Některá vybraná persona už není dostupná. Obnovte seznam person.")
    return StreamingResponse(
        generate_comparison(data, personas),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
