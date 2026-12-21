"""Soubory s podklady person."""

import hashlib
from pathlib import Path

from api.config import settings


def persona_source_files(persona_id: str) -> list[Path]:
    """Vrátí podporované soubory ze složky persony."""
    folder = settings.documents_dir / persona_id
    if folder.is_symlink() or not folder.is_dir() or folder.resolve().parent != settings.documents_dir.resolve():
        return []
    return sorted(
        (path for path in folder.iterdir() if path.suffix.lower() in settings.supported_suffixes and not path.is_symlink() and path.is_file()),
        key=lambda path: path.name.casefold(),
    )


def read_source(path: Path) -> tuple[str, str]:
    """Načte text v UTF-8 (případně s BOM) a vrátí ho spolu s otiskem SHA-256 obsahu."""
    data = path.read_bytes()
    return data.decode("utf-8-sig"), hashlib.sha256(data).hexdigest()
