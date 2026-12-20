"""Kontroly textu odpovědi bez použití modelu, jde o jednoduché heuristiky."""

import re
import unicodedata

# Zkratky, za jejichž tečkou věta nekončí.
ABBREVIATIONS = {
    "např", "tj", "tzn", "tzv", "atd", "apod", "resp", "popř", "mj", "aj", "př", "srov", "viz", "cca",
    "str", "č", "kap", "sv", "st", "r", "tis", "mil", "mld", "kč", "dr", "ing", "mgr", "prof", "doc",
}
# Konec věty včetně případných uvozovek a závorek za interpunkcí.
SENTENCE_END = re.compile(r"[.!?…]+[\"'“”»)]*")
# Značky Markdownu na začátku řádku, které se do počtu vět nepočítají.
LINE_PREFIX = re.compile(r"^\s{0,3}(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+|>\s*)")
# Nadpisy, odrážky, číslované seznamy, citace, tučný text, kód a tabulky.
MARKDOWN = re.compile(r"^\s{0,3}(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|>\s)|\*\*[^*\n]+\*\*|__[^_\n]+__|`[^`\n]+`|^\s*\|.*\|\s*$", re.MULTILINE)
# Odkazy na podklady, úryvky, číslované zdroje nebo názvy souborů.
SOURCE_MENTIONS = re.compile(
    r"podklad|úryv|\[\d+\]|\.(?:md|txt)\b|(?:poskytnut|uveden|dodan|přiložen)\w*\s+(?:text|dokument|zdroj|materiál)",
    re.IGNORECASE,
)
# Představení v 1. osobě těsně před jménem, mezi nimi mohou být nejvýše dvě slova, například křestní jméno.
SELF_INTRODUCTION = re.compile(r"\b(?:jsem|jako|já|jmenuji\s+se)[\s,]+(?:\w+[\s,]+){0,2}$", re.IGNORECASE)
# Samohlásky, které se při skloňování jména mění.
VOWELS = "aeiouyáéěíóúůý"


def is_sentence_end(line: str, start: int, end: int) -> bool:
    """Tečka za zkratkou nebo číslem ukončí větu jen na konci řádku nebo před velkým písmenem."""
    if not line[start:end].startswith("."):
        return True
    word = re.search(r"(\w+)$", line[:start])
    rest = line[end:].lstrip()
    if not word or not rest:
        return True
    if word.group(1).lower() in ABBREVIATIONS:
        return False
    return not word.group(1).isdigit() or rest[0].isupper()


def count_sentences(text: str) -> int:
    """Spočítá věty, odrážku nebo nadpis bez interpunkce bere jako jednu větu."""
    count = 0
    for raw_line in text.splitlines():
        line = LINE_PREFIX.sub("", raw_line).strip()
        position = 0
        for match in SENTENCE_END.finditer(line):
            if is_sentence_end(line, match.start(), match.end()):
                count += 1
                position = match.end()
        if any(character.isalnum() for character in line[position:]):
            count += 1
    return count


def has_foreign_script(text: str) -> bool:
    """Najde písmena jiného než latinského písma, například azbuku nebo čínské znaky."""
    return any(character.isalpha() and not unicodedata.name(character, "").startswith("LATIN") for character in text)


def has_markdown(text: str) -> bool:
    """Zjistí, jestli odpověď používá formátování Markdown."""
    return MARKDOWN.search(text) is not None


def mentions_sources(text: str) -> bool:
    """Zjistí, jestli odpověď zmiňuje podklady, i když to pravidla zakazují."""
    return SOURCE_MENTIONS.search(text) is not None


def uses_third_person(text: str, persona_name: str) -> bool:
    """Zjistí, jestli persona mluví o sobě jménem, představení typu „Jsem Kant“ nebo „Jako Kant“ nepočítá."""
    words = re.findall(r"\w+", persona_name)
    if not words or len(words[-1]) < 3:
        return False
    surname = words[-1]
    stem = surname[:-1] if len(surname) > 4 and surname[-1].lower() in VOWELS else surname
    for match in re.finditer(rf"\b{re.escape(stem)}\w*", text, re.IGNORECASE):
        if not SELF_INTRODUCTION.search(text[:match.start()]):
            return True
    return False
