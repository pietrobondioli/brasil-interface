# Copyright 2023-2026 Pietro Bondioli
"""Whole numbers in words: `1205` is `mil duzentos e cinco` (number.R1 to R11)."""

import re
from typing import Final, Literal

from brasil_interface._normalise import bounded
from brasil_interface.errors import BrasilInterfaceError, ErrorKind, bad_argument

__all__ = ["convert_to_words"]

type Gender = Literal["masculine", "feminine"]
type Fourteen = Literal["quatorze", "catorze"]
_GENDERS: Final[tuple[Gender, ...]] = ("masculine", "feminine")
_FOURTEEN_CHOICES: Final[tuple[Fourteen, ...]] = ("quatorze", "catorze")
_MAX_DIGITS: Final = 12  # number.R10: below 10^12
_THOUSAND: Final = 1_000
_HUNDRED: Final = 100
_TWENTY: Final = 20
_FOURTEEN: Final = 14
_DIGITS: Final = re.compile(r"[0-9]+")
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
_HUNDREDS_FEMININE: Final = (
    "",
    "cento",
    "duzentas",
    "trezentas",
    "quatrocentas",
    "quinhentas",
    "seiscentas",
    "setecentas",
    "oitocentas",
    "novecentas",
)
# The classes, largest first: a power of ten and its scale words (number.R4, R7). Units have none.
_CLASSES: Final = (
    (1_000_000_000, "um bilhão", " bilhões"),
    (1_000_000, "um milhão", " milhões"),
    (1_000, "mil", " mil"),
    (1, "", ""),
)


def _digits(value: object) -> str:
    """Return the trimmed digits, or raise invalid_input (number.R2 over the cap, else R1)."""
    fn = "number.convertToWords"
    trimmed = bounded(value)
    if trimmed is None:
        rule = "number.R2" if isinstance(value, str) else "number.R1"
        msg = f"{fn}: value is not digits"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=rule)
    if _DIGITS.fullmatch(trimmed) is None:
        msg = f"{fn}: value is not digits"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="number.R1")
    return trimmed


def _unit(n: int, gender: str, fourteen: str) -> str:
    """Return one word for 1 to 19, `fourteen` being the word for 14 (number.R5, R8, R9)."""
    if n == _FOURTEEN:
        return fourteen
    if gender == "feminine" and n in (1, 2):
        return "uma" if n == 1 else "duas"
    return _UNITS[n]


def _class_words(value: int, gender: str, fourteen: str) -> str:
    """Return a class of value 1 to 999 in words (number.R5)."""
    if value == _HUNDRED:
        return "cem"
    hundreds, rest = divmod(value, _HUNDRED)
    words: list[str] = []
    if hundreds > 0:
        words.append((_HUNDREDS_FEMININE if gender == "feminine" else _HUNDREDS)[hundreds])
    if rest >= _TWENTY:
        words.append(_TENS[rest // 10])
        if rest % 10 > 0:
            words.append(_unit(rest % 10, gender, fourteen))
    elif rest > 0:
        words.append(_unit(rest, gender, fourteen))
    return " e ".join(words)


def _words_of(n: int, gender: str, fourteen: str) -> str:
    """Return the words of a whole number from 1 to 10^12 - 1, with the joins of number.R6."""
    groups: list[tuple[int, str]] = []
    for power, one, plural in _CLASSES:
        value = n // power % 1000
        if value > 0:
            scale_gender = gender if power <= _THOUSAND else "masculine"
            words = _class_words(value, scale_gender, fourteen)
            text = one if value == 1 and one else words + plural
            groups.append((value, text))
    out = ""
    for k, (value, text) in enumerate(groups):
        if k > 0:
            last = k == len(groups) - 1
            out += " e " if last and (value < _HUNDRED or value % _HUNDRED == 0) else " "
        out += text
    return out


def convert_to_words(
    value: str,
    *,
    gender: Gender = "masculine",
    fourteen: Fourteen = "quatorze",
) -> str:
    """Return the whole number in Portuguese words (number.R1 to R11).

    The options are checked before the value.
    """
    fn = "number.convertToWords"
    if gender not in _GENDERS:
        msg = 'gender must be "masculine" or "feminine"'
        raise bad_argument(fn, "gender", "C-OPT-2", msg)
    if fourteen not in _FOURTEEN_CHOICES:
        msg = 'fourteen must be "quatorze" or "catorze"'
        raise bad_argument(fn, "fourteen", "C-OPT-2", msg)
    digits = _digits(value).lstrip("0") or "0"
    if len(digits) > _MAX_DIGITS:
        msg = f"{fn}: value is ten to the twelfth or more"
        raise BrasilInterfaceError(ErrorKind.OUT_OF_RANGE, fn, msg, rule="number.R10")
    if digits == "0":
        return "zero"
    return _words_of(int(digits), gender, fourteen)
