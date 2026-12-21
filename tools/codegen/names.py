"""Name transforms from spec/conventions/naming.json (C-NAME-1..3)."""

import json
import re
from pathlib import Path
from typing import cast

NAMING = Path(__file__).resolve().parents[2] / "spec/conventions/naming.json"


def words(ident: str) -> list[str]:
    """Split a lowerCamel identifier into lowercase words.

    Acronyms are ordinary words (C-NAME-2). A trailing digit run stays on its word.
    """
    return [w.lower() for w in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", ident)]


def camel(ident: str) -> str:
    """Return the identifier in lowerCamel."""
    w = words(ident)
    return w[0] + "".join(x.capitalize() for x in w[1:])


def pascal(ident: str) -> str:
    """Return the identifier in PascalCase."""
    return "".join(x.capitalize() for x in words(ident))


def snake(ident: str) -> str:
    """Return the identifier in snake_case."""
    return "_".join(words(ident))


def kebab(ident: str) -> str:
    """Return the identifier in kebab-case."""
    return "-".join(words(ident))


def lower(ident: str) -> str:
    """Return the identifier in one lowercase run, with no separator."""
    return "".join(words(ident))


def upper_snake(ident: str) -> str:
    """Return the identifier in UPPER_SNAKE_CASE."""
    return snake(ident).upper()


def strip_is(ident: str) -> str:
    """Drop the `is` prefix of a predicate: isValidMobile -> validMobile (C-NAME-3)."""
    return ident[2].lower() + ident[3:] if re.match(r"^is[A-Z]", ident) else ident


def module(language: str, domain: str) -> str:
    """Return the PascalCase module name of a domain. One that clashes with a standard type is `Br...` (C-NAME-7)."""
    clashes = cast("dict[str, dict[str, str]]", json.loads(NAMING.read_text())["clashes"])
    clash = domain in clashes and language in clashes[domain]
    return f"Br{pascal(domain)}" if clash else pascal(domain)
