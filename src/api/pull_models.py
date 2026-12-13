"""Stažení doporučených modelů do Ollamy; spouští se z kořene projektu příkazem python -m api.pull_models."""

import sys

import httpx
import ollama

from api.config import settings


def normalize(name: str) -> str:
    """Doplní výchozí tag, aby šlo porovnat názvy s výpisem Ollamy."""
    return name if ":" in name.rsplit("/", 1)[-1] else f"{name}:latest"


def recommended_models() -> list[str]:
    """Načte seznam ze souboru a přidá embedding model, který aplikace potřebuje vždy."""
    names = [settings.embed_model]
    for line in settings.recommended_models_path.read_text(encoding="utf-8").splitlines():
        name = line.split("#", 1)[0].strip()
        if name and name not in names:
            names.append(name)
    return names


def pull(client: ollama.Client, name: str) -> None:
    """Stáhne jeden model a průběžně vypisuje postup na jednom řádku."""
    for progress in client.pull(name, stream=True):
        if progress.total and progress.completed is not None:
            print(f"\r  {progress.status}: {progress.completed / progress.total:5.1%}".ljust(60), end="", flush=True)
        else:
            print(f"\r  {progress.status}".ljust(60), end="", flush=True)
    print()


def main() -> int:
    """Stáhne chybějící modely; už stažené přeskočí a chyba jednoho modelu nezastaví ostatní."""
    try:
        names = recommended_models()
    except OSError:
        print(f"Chyba: Seznam modelů {settings.recommended_models_path.name} nelze načíst.", file=sys.stderr)
        return 1
    client = ollama.Client()
    try:
        installed = {normalize(model.model) for model in client.list().models if model.model}
    except (ConnectionError, httpx.ConnectError):
        print("Chyba: Ollama není dostupná. Spusťte ji a příkaz zopakujte.", file=sys.stderr)
        return 1

    failed = []
    for name in names:
        if normalize(name) in installed:
            print(f"{name}: už staženo")
            continue
        print(f"{name}: stahuji…")
        try:
            pull(client, name)
        except ollama.ResponseError as error:
            print(f"\n  Chyba: {error.error}", file=sys.stderr)
            failed.append(name)
        except (ConnectionError, httpx.ConnectError, httpx.TimeoutException):
            print("\n  Chyba: spojení s Ollamou bylo přerušeno.", file=sys.stderr)
            failed.append(name)

    if failed:
        print(f"Nepodařilo se stáhnout: {', '.join(failed)}", file=sys.stderr)
        return 1
    print("Hotovo. Obnovte stránku aplikace.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
