# Copyright 2023-2026 Pietro Bondioli
"""CEP: Correios postal code, 8 digits (cep.R1 to cep.R8)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cep_cep_ranges import CEP_CEP_RANGES
from brasil_interface._digits import DIGITS, mask, random_chars
from brasil_interface._normalise import MAX_CODE_POINTS, Shape, canonical, trim
from brasil_interface._options import check_bool
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "CepState",
    "format",
    "generate",
    "get_state",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(separators=" .-", pattern=re.compile(r"[0-9]{8}"), rule="cep.R1")
_MASK: Final = "ddddd-ddd"


def _rule(value: object) -> str:
    """Return the rule a bad value breaks, in step order: R2 symbol, R3 letter or digit, else R1."""
    if isinstance(value, str) and len(value) <= MAX_CODE_POINTS:
        rest = "".join(c for c in trim(value) if c not in _SHAPE.separators)
        if any(not c.isalnum() for c in rest):
            return "cep.R2"
        if any(c not in DIGITS for c in rest):
            return "cep.R3"
    return _SHAPE.rule


def _canonical(fn: str, value: object) -> str:
    """Return the canonical CEP, or raise invalid_input naming the rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_rule(value))
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` has the shape of a CEP (cep.R4, cep.R5). No existence check."""
    return canonical(value, _SHAPE) is not None


def format(value: str) -> str:
    """Return the mask `00000-000` (cep.R6)."""
    return mask(_MASK, _canonical("cep.format", value))


def generate(*, formatted: bool = False) -> str:
    """Return a random 8-digit CEP (cep.R7). Test data only."""
    formatted = check_bool("cep.generate", "formatted", formatted)
    s = random_chars(8, DIGITS)
    return mask(_MASK, s) if formatted else s


def parse(value: str) -> str:
    """Return the canonical CEP: 8 digits, no mask (cep.R16)."""
    return _canonical("cep.parse", value)


@dataclass(frozen=True, slots=True)
class CepState:
    """The UF that owns a CEP's range: its 2-letter abbreviation (sigla)."""

    uf: str


def get_state(value: str) -> CepState:
    """Return the UF that owns the CEP's range (cep.R19).

    A wrong shape raises invalid_input (cep.R1 to R3), 00000000 to 00999999 raises out_of_range
    (cep.R21), and a range with no UF raises unsupported (cep.R20).
    """
    s = _canonical("cep.getState", value)
    if s < "01000000":
        raise BrasilInterfaceError(
            ErrorKind.OUT_OF_RANGE,
            "cep.getState",
            "cep.getState: 00000000 to 00999999 is out of range",
            rule="cep.R21",
        )
    # The table covers 01000000 to 99999999 with no gap (cep.R22), so one row always matches.
    row = next(r for r in CEP_CEP_RANGES if r.start <= s <= r.end)
    if row.uf == "":
        raise BrasilInterfaceError(
            ErrorKind.UNSUPPORTED,
            "cep.getState",
            "cep.getState: no UF for this CEP range",
            rule="cep.R20",
        )
    return CepState(uf=row.uf)
