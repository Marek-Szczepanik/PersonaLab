"""Doplňující údaje o generativním modelu."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class ModelInfo(BaseModel):
    """Výrobce, jeho země a datum vydání modelu z data/models.json."""

    model_config = ConfigDict(extra="forbid")
    company: str = Field(min_length=1, max_length=100)
    # Dvoupísmenný kód země výrobce podle ISO 3166-1, např. CZ.
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    released: date | None = None
