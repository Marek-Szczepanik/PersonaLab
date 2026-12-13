"""Doplňující údaje o generativním modelu."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class ModelInfo(BaseModel):
    """Výrobce a datum vydání modelu z data/models.json."""

    model_config = ConfigDict(extra="forbid")
    company: str = Field(min_length=1, max_length=100)
    released: date | None = None
