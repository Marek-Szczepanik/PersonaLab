"""Stažení uložených výsledků porovnání."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query
from fastapi.responses import FileResponse

from api.analysis.summary import summarize
from api.repositories.result_repository import load_results, result_path
from api.schemas.comparison_request import RUN_ID_PATTERN
from api.schemas.results_summary import ResultsSummary

router = APIRouter(prefix="/api", tags=["results"])


@router.get("/results/summary")
def get_summary(run_id: Annotated[str | None, Query(pattern=RUN_ID_PATTERN)] = None) -> ResultsSummary:
    """Shrne analýzu jednoho porovnání, bez ID všech uložených výsledků."""
    try:
        return summarize(load_results(run_id))
    except OSError as error:
        raise HTTPException(500, "Uložené výsledky se nepodařilo načíst.") from error


@router.get("/results/{run_id}")
def get_results(run_id: Annotated[str, Path(pattern=RUN_ID_PATTERN)]) -> FileResponse:
    """Vrátí soubor JSONL s výsledky jednoho porovnání."""
    path = result_path(run_id)
    if not path.is_file():
        raise HTTPException(404, "Výsledky tohoto porovnání zatím nejsou uložené.")
    return FileResponse(path, media_type="application/x-ndjson", filename=f"personalab_{run_id}.jsonl")
