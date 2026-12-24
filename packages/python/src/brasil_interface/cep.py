# Copyright 2023-2026 Pietro Bondioli
"""CEP: Correios postal code, 8 digits (cep.R1 to cep.R8)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cep_cep_ranges import CEP_CEP_RANGES
from brasil_interface._digits import DIGITS, mask, random_chars
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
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

_SHAPE: Final = Shape(
    separators=" .-",
    pattern=re.compile(r"[0-9]{8}"),
    rule="cep.R1",
    steps=Steps(
        symbol="cep.R2",
        alphabet="cep.R3",
        length="cep.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_MASK: Final = "ddddd-ddd"


def is_valid(value: str) -> bool:
    """Return whether `value` has the shape of a CEP (cep.R4, cep.R5). No existence check."""
    return canonical(value, _SHAPE) is not None


def format(value: str) -> str:
    """Return the mask `00000-000` (cep.R6)."""
    return mask(_MASK, canonical_or_raise("cep.format", value, _SHAPE))


def generate(*, formatted: bool = False) -> str:
    """Return a random 8-digit CEP (cep.R7). Test data only."""
    formatted = check_bool("cep.generate", "formatted", formatted)
    s = random_chars(8, DIGITS)
    return mask(_MASK, s) if formatted else s


def parse(value: str) -> str:
    """Return the canonical CEP: 8 digits, no mask (cep.R16)."""
    return canonical_or_raise("cep.parse", value, _SHAPE)


@dataclass(frozen=True, slots=True)
class CepState:
    """The UF that owns a CEP's range: its 2-letter abbreviation (sigla)."""

    uf: str


def get_state(value: str) -> CepState:
    """Return the UF that owns the CEP's range (cep.R19).

    A wrong shape raises invalid_input (cep.R1 to R3), 00000000 to 00999999 raises out_of_range
    (cep.R21), and a range with no UF raises unsupported (cep.R20).
    """
    s = canonical_or_raise("cep.getState", value, _SHAPE)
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
