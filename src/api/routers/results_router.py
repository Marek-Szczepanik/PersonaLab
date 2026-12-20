"""Stažení uložených výsledků porovnání."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from fastapi.responses import FileResponse

from api.repositories.result_repository import result_path
from api.schemas.comparison_request import RUN_ID_PATTERN

router = APIRouter(prefix="/api", tags=["results"])


@router.get("/results/{run_id}")
def get_results(run_id: Annotated[str, Path(pattern=RUN_ID_PATTERN)]) -> FileResponse:
    """Vrátí soubor JSONL s výsledky jednoho porovnání."""
    path = result_path(run_id)
    if not path.is_file():
        raise HTTPException(404, "Výsledky tohoto porovnání zatím nejsou uložené.")
    return FileResponse(path, media_type="application/x-ndjson", filename=f"personalab_{run_id}.jsonl")
