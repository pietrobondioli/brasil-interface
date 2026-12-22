# Copyright 2023-2026 Pietro Bondioli
"""Amounts of money as text: the R$ mask and the amount in words (currency.R1 to R19)."""

import re
from typing import Final, Literal

from brasil_interface._normalise import bounded
from brasil_interface.errors import BrasilInterfaceError, ErrorKind, bad_argument

__all__ = [
    "convert_to_words",
    "format",
]

type Fourteen = Literal["quatorze", "catorze"]
_FOURTEEN_CHOICES: Final[tuple[Fourteen, ...]] = ("quatorze", "catorze")
_MAX_DIGITS: Final = 12  # currency.R16: below one trillion
_HUNDRED: Final = 100
_TWENTY: Final = 20
_FOURTEEN: Final = 14
# A decimal amount: whole reais, then at most two digits of centavos (currency.R1, R2, R14).
_AMOUNT: Final = re.compile(r"0*(?P<whole>[0-9]+)(?:\.(?P<cents>[0-9]{1,2}))?")

_UNITS: Final = (
    "",
    "um",
    "dois",
    "três",
    "quatro",
    "cinco",
    "seis",
    "sete",
    "oito",
    "nove",
    "dez",
    "onze",
    "doze",
    "treze",
    "quatorze",
    "quinze",
    "dezesseis",
    "dezessete",
    "dezoito",
    "dezenove",
)
_TENS: Final = (
    "",
    "",
    "vinte",
    "trinta",
    "quarenta",
    "cinquenta",
    "sessenta",
    "setenta",
    "oitenta",
    "noventa",
)
_HUNDREDS: Final = (
    "",
    "cento",
    "duzentos",
    "trezentos",
    "quatrocentos",
    "quinhentos",
    "seiscentos",
    "setecentos",
    "oitocentos",
    "novecentos",
)
# One of each class of three digits: the singular and the plural word of the class.
_CLASSES: Final = (
    ("um bilhão", " bilhões"),
    ("um milhão", " milhões"),
    ("mil", " mil"),
    ("um", ""),
)


def _amount(fn: str, value: object) -> tuple[str, str]:
    """Return the whole reais and the two digits of centavos, or raise invalid_input."""
    match = _AMOUNT.fullmatch(bounded(value) or "")
    if match is None:
        msg = f"{fn}: value is not an amount like 1234.5"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="currency.R1")
    return match["whole"], (match["cents"] or "").ljust(2, "0")


def _small(n: int, fourteen: str) -> str:
    """Return 1 to 999 in words."""
    if n == _HUNDRED:
        return "cem"
    words = [_HUNDREDS[n // _HUNDRED]] if n > _HUNDRED else []
    rest = n % _HUNDRED
    if rest == _FOURTEEN:
        words.append(fourteen)
    elif rest >= _TWENTY:
        words += [_TENS[rest // 10], _UNITS[rest % 10]]
    else:
        words.append(_UNITS[rest])
    return " e ".join(w for w in words if w)


def _whole(whole: str, fourteen: str) -> str:
    """Return a whole number of reais in words, from 1 (currency.R9 to R13)."""
    padded = whole.zfill(_MAX_DIGITS)
    words = ""
    for i, (one, many) in enumerate(_CLASSES):
        end = 3 * i + 3
        n = int(padded[end - 3 : end])
        if n > 0:
            is_last = padded[end:].strip("0") == ""
            joiner = " e " if is_last and (n < _HUNDRED or n % _HUNDRED == 0) else " "
            if words:
                words += joiner
            words += one if n == 1 else _small(n, fourteen) + many
    return f"{words} de" if padded.endswith("000000") else words


def format(value: str) -> str:
    """Return the amount with the R$ mask: R$ 1.234,50 (currency.R1, R2)."""
    whole, cents = _amount("currency.format", value)
    return f"R$ {int(whole):,}".replace(",", ".") + f",{cents}"


def convert_to_words(value: str, *, fourteen: Fourteen = "quatorze") -> str:
    """Return the amount in Portuguese words (currency.R9 to R19)."""
    fn = "currency.convertToWords"
    if fourteen not in _FOURTEEN_CHOICES:
        raise bad_argument(fn, "fourteen", "C-OPT-2", 'fourteen must be "quatorze" or "catorze"')
    whole, cents = _amount(fn, value)
    if len(whole) > _MAX_DIGITS:
        msg = f"{fn}: value is one trillion or more"
        raise BrasilInterfaceError(ErrorKind.OUT_OF_RANGE, fn, msg, rule="currency.R16")
    parts: list[str] = []
    if whole != "0":
        parts.append(f"{_whole(whole, fourteen)} {'real' if whole == '1' else 'reais'}")
    if cents != "00":
        parts.append(f"{_small(int(cents), fourteen)} {'centavo' if cents == '01' else 'centavos'}")
    return " e ".join(parts) or "zero reais"
