"""Načítání doplňujících údajů o modelech ze souboru data/models.json."""

import logging

from pydantic import TypeAdapter, ValidationError

from api.config import settings
from api.schemas.model_info import ModelInfo

logger = logging.getLogger(__name__)
_adapter = TypeAdapter(dict[str, ModelInfo])


def load_model_info() -> dict[str, ModelInfo]:
    """Vrátí údaje podle názvu modelu; chybějící nebo vadný soubor nebrání načtení modelů."""
    try:
        return _adapter.validate_json(settings.models_info_path.read_bytes())
    except FileNotFoundError:
        return {}
    except (OSError, ValidationError):
        logger.warning("Soubor s údaji o modelech nelze načíst: %s", settings.models_info_path)
        return {}


def find_model_info(info: dict[str, ModelInfo], name: str) -> ModelInfo | None:
    """Najde údaje podle přesného názvu, jinak podle rodiny modelu (název bez tagu za dvojtečkou)."""
    family = name.rsplit(":", 1)[0]
    return info.get(name) or info.get(family)
