"""Časy a počty tokenů jedné vygenerované odpovědi."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass

from langchain_core.messages.ai import UsageMetadata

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
    # Doba načtení modelu do paměti, jen u Ollamy.
    load_ms: int | None
    # Počet tokenů vstupu podle poskytovatele.
    prompt_tokens: int | None
    # Počet vygenerovaných tokenů podle poskytovatele.
    output_tokens: int | None
    # Rychlost generování v tokenech za sekundu.
    tokens_per_second: float | None

    @classmethod
    def measure(
        cls, started: float, retrieved: float, first_token: float | None, finished: float,
        metadata: Mapping[str, object], usage: UsageMetadata | None,
    ) -> "GenerationStats":
        """Spojí vlastní měření času s počty tokenů a časy, které poslal poskytovatel modelu."""
        output_tokens = usage["output_tokens"] if usage else None
        prompt_tokens = usage["input_tokens"] if usage else None
        eval_duration = metadata.get("eval_duration")
        speed = None
        if output_tokens and isinstance(eval_duration, int) and eval_duration > 0:
            # Ollama měří samotné generování na serveru.
            speed = round(output_tokens / (eval_duration / 1e9), 1)
        elif output_tokens and first_token is not None and finished > first_token:
            # U vzdáleného API zbývá jen doba od prvního tokenu měřená v aplikaci.
            speed = round(output_tokens / (finished - first_token), 1)
        return cls(
            retrieval_ms=to_ms(retrieved - started),
            first_token_ms=None if first_token is None else to_ms(first_token - retrieved),
            generation_ms=to_ms(finished - retrieved),
            load_ms=ns_to_ms(metadata.get("load_duration")),
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            tokens_per_second=speed,
        )

    def to_dict(self) -> dict[str, object]:
        """Údaje pro frontend."""
        return asdict(self)
