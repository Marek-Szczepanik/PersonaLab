"""Ukládání výsledků porovnání do souborů JSONL, jeden soubor na porovnání."""

import logging
import re
from pathlib import Path

from pydantic import ValidationError

from api.config import settings
from api.schemas.comparison_request import RUN_ID_PATTERN
from api.schemas.comparison_result import ComparisonResult

logger = logging.getLogger(__name__)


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


def load_results(run_id: str | None = None) -> list[ComparisonResult]:
    """Načte výsledky jednoho porovnání, bez ID všechny uložené, neplatné řádky přeskočí."""
    paths = [result_path(run_id)] if run_id else sorted(settings.results_dir.glob("*.jsonl"))
    results = []
    for path in paths:
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                results.append(ComparisonResult.model_validate_json(line))
            except ValidationError:
                logger.warning("Řádek %d v %s nemá platný formát, přeskakuji ho.", number, path.name)
    return results
