"""Conventions shared by the reference evaluators (spec/conventions/conventions.md §5)."""

from decimal import Decimal

type JSON = str | int | float | bool | list[JSON] | dict[str, JSON] | None

# C-NORM-2: Unicode White_Space, exactly.
WHITE = "".join(
    map(
        chr,
        [*range(0x09, 0x0E), 0x20, 0x85, 0xA0, 0x1680, *range(0x2000, 0x200B), 0x2028, 0x2029, 0x202F, 0x205F, 0x3000],
    )
)
UFS = frozenset(
    [
        "AC",
        "AL",
        "AP",
        "AM",
        "BA",
        "CE",
        "DF",
        "ES",
        "GO",
        "MA",
        "MT",
        "MS",
        "MG",
        "PA",
        "PB",
        "PR",
        "PE",
        "PI",
        "RJ",
        "RN",
        "RS",
        "RO",
        "RR",
        "SC",
        "SP",
        "SE",
        "TO",
    ]
)
DIGITS = "0123456789"
CAP = 256  # C-NORM-8
UF_LENGTH = 2
CASE_OFFSET = 32  # the distance from an ASCII capital to its small letter
# C-NORM-10: the only accents that fold, each to its ASCII base letter.
_FOLD = {
    **dict.fromkeys("áàâãä", "a"),
    "ç": "c",
    **dict.fromkeys("éê", "e"),
    "í": "i",
    **dict.fromkeys("óôõ", "o"),
    **dict.fromkeys("úü", "u"),
}
FOLD = {**_FOLD, **{k.upper(): v.upper() for k, v in _FOLD.items()}}


def decimal_text(v: object) -> str:
    """brasilApi.R18, bcbPtax.R4, bcbFocus.R3: the JSON number's text, with no trailing zeros or final point.

    Numbers with a fraction or an exponent come as Decimal (network.Replay), so the text is the reply's text. An
    exponent, and anything that is not a number, is upstream.
    """
    if isinstance(v, bool) or not isinstance(v, int | Decimal):
        raise RefError(kind="upstream")
    text = str(v)
    if "e" in text or "E" in text:
        raise RefError(kind="upstream")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


class RefError(Exception):
    """A C-ERR-1 error kind raised by a reference evaluator."""

    def __init__(self, kind: str) -> None:
        """Keep the kind on the exception."""
        super().__init__(kind)
        self.kind = kind


def trim(s: str) -> str:
    """Strip the C-NORM-2 white space from both ends."""
    return s.strip(WHITE)


def is_digits(s: str) -> bool:
    """C-NORM-4: ASCII 0-9 only, never str.isdigit."""
    return bool(s) and all(c in DIGITS for c in s)


def uf(raw: object) -> str:
    """C-NORM-9: the canonical UF, or RefError(invalid_argument)."""
    if not isinstance(raw, str):
        raise RefError(kind="invalid_argument")
    u = trim(raw)
    if len(u) != UF_LENGTH or not all("a" <= c <= "z" or "A" <= c <= "Z" for c in u) or u.upper() not in UFS:
        raise RefError(kind="invalid_argument")
    return u.upper()


def fold(s: str) -> str:
    """C-NORM-10 accents and simple case folding, lower case out."""
    s = "".join(FOLD.get(c, c) for c in s)
    return "".join(chr(ord(c) + CASE_OFFSET) if "A" <= c <= "Z" else c for c in s)  # ASCII only, no locale


def collapse(s: str) -> str:
    """Trim, then each run of C-NORM-2 space characters becomes one U+0020."""
    out: list[str] = []
    space = False
    for c in trim(s):
        if c in WHITE:
            space = True
            continue
        if space:
            out.append(" ")
            space = False
        out.append(c)
    return "".join(out)
