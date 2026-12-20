"""Ukládání výsledků porovnání do souborů JSONL, jeden soubor na porovnání."""

import re
from pathlib import Path

from api.config import settings
from api.schemas.comparison_request import RUN_ID_PATTERN
from api.schemas.comparison_result import ComparisonResult


def result_path(run_id: str) -> Path:
    """Vrátí soubor s výsledky porovnání, ID musí odpovídat vzoru, aby nešlo zapsat jinam."""
    if not re.fullmatch(RUN_ID_PATTERN, run_id):
        raise ValueError("Neplatné ID porovnání.")
    return settings.results_dir / f"{run_id}.jsonl"


def append_result(result: ComparisonResult) -> None:
    """Připíše výsledek jedné buňky jako nový řádek."""
    path = result_path(result.run_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as output:
        output.write(result.model_dump_json() + "\n")
