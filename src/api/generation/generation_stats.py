"""Časy a počty tokenů jedné vygenerované odpovědi."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass

# Převod nanosekund z Ollamy na milisekundy.
NS_PER_MS = 1_000_000


def to_ms(seconds: float) -> int:
    """Převede sekundy na celé milisekundy."""
    return round(seconds * 1000)


def ns_to_ms(value: object) -> int | None:
    """Převede dobu z Ollamy na milisekundy, chybějící hodnotu nechá prázdnou."""
    return round(value / NS_PER_MS) if isinstance(value, int) else None


@dataclass
class GenerationStats:
    """Měření jedné kombinace persony a modelu, časy jsou v milisekundách."""

    # Doba vyhledání podkladů.
    retrieval_ms: int
    # Doba od začátku generování do prvního tokenu odpovědi včetně načtení modelu.
    first_token_ms: int | None
    # Doba od začátku generování do konce odpovědi.
    generation_ms: int
    # Doba načtení modelu do paměti podle Ollamy.
    load_ms: int | None
    # Počet tokenů vstupu podle Ollamy.
    prompt_tokens: int | None
    # Počet vygenerovaných tokenů podle Ollamy.
    output_tokens: int | None
    # Rychlost generování podle Ollamy.
    tokens_per_second: float | None

    @classmethod
    def measure(
        cls, started: float, retrieved: float, first_token: float | None, finished: float, metadata: Mapping[str, object],
    ) -> "GenerationStats":
        """Spojí vlastní měření času s údaji z poslední části odpovědi Ollamy."""
        output_tokens = metadata.get("eval_count")
        eval_duration = metadata.get("eval_duration")
        speed = None
        if isinstance(output_tokens, int) and isinstance(eval_duration, int) and eval_duration > 0:
            speed = round(output_tokens / (eval_duration / 1e9), 1)
        prompt_tokens = metadata.get("prompt_eval_count")
        return cls(
            retrieval_ms=to_ms(retrieved - started),
            first_token_ms=None if first_token is None else to_ms(first_token - retrieved),
            generation_ms=to_ms(finished - retrieved),
            load_ms=ns_to_ms(metadata.get("load_duration")),
            prompt_tokens=prompt_tokens if isinstance(prompt_tokens, int) else None,
            output_tokens=output_tokens if isinstance(output_tokens, int) else None,
            tokens_per_second=speed,
        )

    def to_dict(self) -> dict[str, object]:
        """Údaje pro frontend."""
        return asdict(self)
