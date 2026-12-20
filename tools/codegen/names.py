"""Name transforms from spec/conventions/naming.json (C-NAME-1..3)."""

import re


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
