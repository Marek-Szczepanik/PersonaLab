"""Souhrn analýzy hotových odpovědí podle modelů a person."""

from collections.abc import Callable, Iterable

from api.schemas.comparison_result import ComparisonResult
from api.schemas.results_summary import ResultsSummary, SummaryRow


def mean(values: Iterable[float | int | bool | None]) -> float | None:
    """Průměr známých hodnot, bez hodnot vrátí None."""
    known = [float(value) for value in values if value is not None]
    return round(sum(known) / len(known), 3) if known else None


def summarize_group(name: str, label: str, results: list[ComparisonResult]) -> SummaryRow:
    """Spočítá průměry a podíly za jednu skupinu odpovědí."""
    analyses = [result.analysis for result in results if result.analysis]
    stats = [result.stats for result in results if result.stats]
    return SummaryRow(
        name=name,
        label=label,
        answers=len(results),
        sentences=mean(analysis.sentences for analysis in analyses),
        over_limit=mean(analysis.over_limit for analysis in analyses),
        markdown=mean(analysis.markdown for analysis in analyses),
        foreign_script=mean(analysis.foreign_script for analysis in analyses),
        mentions_sources=mean(analysis.mentions_sources for analysis in analyses),
        third_person=mean(analysis.third_person for analysis in analyses),
        groundedness=mean(analysis.groundedness for analysis in analyses),
        persona_match=mean(analysis.persona_match for analysis in analyses),
        tokens_per_second=mean(item.tokens_per_second for item in stats),
        first_token_ms=mean(item.first_token_ms for item in stats),
    )


def group_by(results: list[ComparisonResult], key: Callable[[ComparisonResult], str], label: Callable[[ComparisonResult], str]) -> list[SummaryRow]:
    """Rozdělí odpovědi do skupin a seřadí je podle názvu."""
    groups: dict[str, list[ComparisonResult]] = {}
    for result in results:
        groups.setdefault(key(result), []).append(result)
    return [summarize_group(name, label(items[-1]), items) for name, items in sorted(groups.items())]


def summarize(results: list[ComparisonResult]) -> ResultsSummary:
    """Shrne jen hotové odpovědi, chyby a přerušení se do průměrů nepočítají."""
    done = [result for result in results if result.status == "done"]
    return ResultsSummary(
        runs=len({result.run_id for result in done}),
        answers=len(done),
        by_model=group_by(done, lambda result: result.model, lambda result: result.model),
        by_persona=group_by(done, lambda result: result.persona_id, lambda result: result.persona_name),
    )
