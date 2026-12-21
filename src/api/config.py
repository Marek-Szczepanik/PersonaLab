"""Nastavení aplikace, hodnoty lze přepsat proměnnými PERSONALAB_* nebo souborem .env."""

from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Kořen projektu.
PROJECT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Nastavení cest, RAG a technických limitů s kontrolou hodnot."""

    model_config = SettingsConfigDict(
        env_prefix="PERSONALAB_",
        env_file=PROJECT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Složka s konfiguracemi person.
    personas_dir: Path = PROJECT_DIR / "data" / "personas"
    # Složka s podklady person.
    documents_dir: Path = PROJECT_DIR / "data" / "documents"
    # Složka s vektorovou databází Chroma.
    index_dir: Path = PROJECT_DIR / "data" / "rag_index"
    # Složka s uloženými výsledky porovnání.
    results_dir: Path = PROJECT_DIR / "data" / "results"
    # Soubor s údaji o modelech.
    models_info_path: Path = PROJECT_DIR / "data" / "models.json"
    # Seznam doporučených modelů pro stažení.
    recommended_models_path: Path = PROJECT_DIR / "data" / "recommended_models.txt"

    # Embedding model v Ollamě.
    embed_model: str = Field(default="bge-m3", min_length=1)
    # Podporované typy podkladů.
    supported_suffixes: set[str] = {".txt", ".md"}
    # Délka úryvku ve znacích.
    chunk_size: int = Field(default=800, ge=100)
    # Překryv sousedních úryvků ve znacích.
    chunk_overlap: int = Field(default=100, ge=0)
    # Počet úryvků předaných modelu.
    top_k: int = Field(default=4, ge=1)

    # Maximální počet vět odpovědi, model ho dostane jako pokyn v promptu.
    max_answer_sentences: int = Field(default=5, ge=1)

    # API klíč e-INFRA CZ, bez něj se modely e-INFRA nenabízejí.
    einfra_api_key: SecretStr | None = None
    # Adresa API e-INFRA CZ kompatibilního s OpenAI.
    einfra_base_url: str = "https://llm.ai.e-infra.cz/v1/"
    # Modely e-INFRA nabízené v aplikaci, v .env oddělené čárkou.
    einfra_models: Annotated[list[str], NoDecode] = [
        "qwen4.0-35b", "mistral-medium-3.5", "gemma4", "gpt-oss-120b", "glm-5.3-flash", "deepseek-v4.1-flash",
    ]

    # Počet úryvků v jedné dávce embeddings.
    embed_batch_size: int = Field(default=32, ge=1)
    # Počet zapamatovaných výsledků vyhledávání.
    search_cache_size: int = Field(default=64, ge=1)

    @field_validator("personas_dir", "documents_dir", "index_dir", "results_dir", "models_info_path", "recommended_models_path")
    @classmethod
    def resolve_path(cls, value: Path) -> Path:
        """Relativní cesty bere vůči kořeni projektu, ne vůči aktuální složce."""
        return value if value.is_absolute() else PROJECT_DIR / value

    @field_validator("einfra_api_key", mode="before")
    @classmethod
    def empty_key(cls, value: object) -> object:
        """Prázdný klíč v .env znamená, že e-INFRA není nastavená."""
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("einfra_models", mode="before")
    @classmethod
    def split_models(cls, value: object) -> object:
        """Seznam modelů z .env se zapisuje jako text oddělený čárkou."""
        return [item.strip() for item in value.split(",") if item.strip()] if isinstance(value, str) else value

    @field_validator("supported_suffixes")
    @classmethod
    def normalize_suffixes(cls, values: set[str]) -> set[str]:
        """Sjednotí zápis přípon na malá písmena s tečkou."""
        return {"." + value.strip().lower().lstrip(".") for value in values}

    @model_validator(mode="after")
    def check_overlap(self) -> "Settings":
        """Překryv musí být kratší než úryvek."""
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("Překryv úryvků musí být menší než jejich délka.")
        return self


settings = Settings()
