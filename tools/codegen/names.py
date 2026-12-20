"""Name transforms from spec/conventions/naming.json (C-NAME-1..3)."""

import re


def words(ident: str) -> list[str]:
    """lowerCamel -> words; acronyms are ordinary words (C-NAME-2); a trailing digit run stays on its word."""
    return [w.lower() for w in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", ident)]


def camel(ident: str) -> str:
    w = words(ident)
    return w[0] + "".join(x.capitalize() for x in w[1:])


def pascal(ident: str) -> str:
    return "".join(x.capitalize() for x in words(ident))


def snake(ident: str) -> str:
    return "_".join(words(ident))


def kebab(ident: str) -> str:
    return "-".join(words(ident))


def lower(ident: str) -> str:
    return "".join(words(ident))


def upper_snake(ident: str) -> str:
    return snake(ident).upper()


def strip_is(ident: str) -> str:
    """isValidMobile -> validMobile (C-NAME-3), used by Ruby and Elixir predicates."""
    return ident[2].lower() + ident[3:] if re.match(r"^is[A-Z]", ident) else ident
