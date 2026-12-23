# Copyright 2023-2026 Pietro Bondioli
"""Boleto barcodes and payment lines: bank slips and arrecadacao (boleto.R1 to R22)."""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import DIGITS, char_value, mask, mod11, random_chars, weighted_sum
from brasil_interface._isodate import FIRST, LAST, day_of, iso_date, parse_day
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
from brasil_interface._options import check_bool
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "BoletoInfo",
    "format",
    "generate",
    "get_info",
    "is_valid",
    "parse",
]


@dataclass(frozen=True, slots=True)
class BoletoInfo:
    """What a valid barcode or payment line says. Fields that do not apply are None."""

    type: str
    bank_code: str | None
    currency: str | None
    due_date: str | None
    amount: str | None
    free_field: str
    segment: str | None
    value_type: str | None
    reference: str | None
    company_id: str | None


_SHAPE: Final = Shape(
    separators=".- ",
    pattern=re.compile(r"[0-9]{44}(?:[0-9]{3,4})?"),
    rule="boleto.R1",
    steps=Steps(
        symbol="boleto.R2",
        alphabet="boleto.R2",
        length="boleto.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_BARCODE: Final = 44
_BANK_LINE: Final = 47
_SLIP_LINE: Final = 48
# The three fields of a bank line that end in a check digit, as (start, end) (boleto.R6).
_BANK_FIELDS: Final = ((0, 10), (10, 21), (21, 32))
_SLIP_BLOCKS: Final = (
    0,
    12,
    24,
    36,
)  # the 48-digit line: four blocks of 12 (11 digits and a check)
_BARCODE_BLOCKS: Final = (0, 11, 22, 33)  # the 44-digit arrecadacao barcode: four blocks of 11
_BANK_FIRST: Final = "01234567"  # boleto.R26: not 8; no 9, so the bank is never 988 (boleto.R17)
_BASE: Final = day_of("1997-10-07")  # factor 0 (boleto.R13)
_RESTART: Final = day_of("2025-02-22")  # factor 1000 again (boleto.R19)
_CYCLE: Final = 9000
_MIN_FACTOR: Final = 1000  # the due-date factors that are in use
_MAX_DIGIT: Final = 9
_DIGIT_SUM: Final = 9


def _mod10(s: str) -> int:
    """Return the mod-10 check digit (boleto.R5, R9): weights 2 and 1, products over 9 summed."""
    total = 0
    for i, c in enumerate(reversed(s)):
        product = char_value(c) * (2 if i % 2 == 0 else 1)
        total += product - _DIGIT_SUM if product > _MAX_DIGIT else product
    return (10 - total % 10) % 10


def _cyclic_sum(s: str) -> int:
    """Weighted sum with weights 2 to 9 from the right, repeated (boleto.R4, R9)."""
    return weighted_sum(s, [2 + (len(s) - 1 - i) % 8 for i in range(len(s))])


def _mod11(s: str) -> int:
    return mod11(_cyclic_sum(s))


def _bank_dac(s: str) -> int:
    """Return the DAC of a bank barcode: 1 where mod 11 gives 0 (R4)."""
    return _mod11(s) or 1


def _parts_ok(parts: Sequence[str], check: Callable[[str], int]) -> bool:
    """Every part ends in the digit `check` gives for the rest of it."""
    return all(check(p[:-1]) == char_value(p[-1]) for p in parts)


def _kind_rule(s: str) -> str | None:
    """Return the rule the first digits break for the length, or None (boleto.R3, R8)."""
    slip = s.startswith("8")
    if len(s) == (_BANK_LINE if slip else _SLIP_LINE):
        return "boleto.R3"
    return "boleto.R8" if slip and s[2] not in "6789" else None


def _barcode_of(s: str) -> str:
    """Return the 44 digits of the barcode behind a line, or the barcode itself (boleto.R6, R10)."""
    if len(s) == _SLIP_LINE:
        return "".join(s[at : at + 11] for at in _SLIP_BLOCKS)
    if len(s) == _BANK_LINE:
        return s[0:4] + s[32:] + s[4:9] + s[10:20] + s[21:31]
    return s


def _wrong_digit_rule(s: str) -> str | None:
    """Return the rule of the first check digit that is wrong, or None (boleto.R4, R5, R9, R10)."""
    barcode = _barcode_of(s)
    bank = not s.startswith("8")
    dv_at = 4 if bank else 3
    rest = barcode[:dv_at] + barcode[dv_at + 1 :]
    dv = char_value(barcode[dv_at])
    if bank:
        fields = [s[a:b] for a, b in _BANK_FIELDS] if len(s) == _BANK_LINE else []
        if _bank_dac(rest) != dv:
            return "boleto.R4"
        return None if _parts_ok(fields, _mod10) else "boleto.R5"
    blocks = [s[at : at + 12] for at in _SLIP_BLOCKS] if len(s) == _SLIP_LINE else []
    check = _mod10 if s[2] in "67" else _mod11
    if check(rest) != dv:
        return "boleto.R9"
    return None if _parts_ok(blocks, check) else "boleto.R10"


def _barcode_or_raise(fn: str, value: object) -> str:
    """Return the 44 digits of a barcode, or raise invalid_input (boleto.R1, R2, R15)."""
    s = canonical_or_raise(fn, value, _SHAPE)
    if len(s) != _BARCODE:
        msg = f"{fn}: value is a payment line, not a barcode"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="boleto.R15")
    return s


def _amount_of(cents: str) -> str:
    """Return digits of centavos as an amount with two decimal places (boleto.R16, R22)."""
    return f"{cents[:-2].lstrip('0') or '0'}.{cents[-2:]}"


def _fail(kind: ErrorKind, rule: str, message: str, field: str | None) -> BrasilInterfaceError:
    return BrasilInterfaceError(
        kind,
        "boleto.getInfo",
        f"boleto.getInfo: {message}",
        rule=rule,
        field=field,
    )


def _window_start(as_of: str | None) -> int:
    """Return the first day of the window a due date is in (boleto.R19)."""
    if as_of is None:
        return _RESTART
    day = parse_day(as_of)
    if day is None:
        raise _fail(ErrorKind.INVALID_ARGUMENT, "C-OPT-2", "asOf is not an ISO date", "asOf")
    return day - _CYCLE // 2 + 1


def _due_date(factor: int, start: int) -> str | None:
    """Return the due date of a factor in the 9000 days from `start` (boleto.R13, R18 to R20)."""
    if factor == 0:
        return None
    if factor < _MIN_FACTOR:
        msg = "the due-date factor is not 0000 or 1000 to 9999"
        raise _fail(ErrorKind.INVALID_INPUT, "boleto.R20", msg, None)
    day = start + (factor - (start - _BASE)) % _CYCLE
    if not FIRST <= day <= LAST:
        msg = "asOf puts the due date outside years 0001 to 9999"
        raise _fail(ErrorKind.INVALID_ARGUMENT, "boleto.R19", msg, "asOf")
    return iso_date(day)


def _slip_info(barcode: str) -> BoletoInfo:
    """Return the fields of an arrecadacao barcode (boleto.R21, R22)."""
    segment = barcode[1]
    value_type = barcode[2]
    value = barcode[4:15]
    is_amount = value_type in "68"
    company_end = 23 if segment == "6" else 19
    return BoletoInfo(
        type="arrecadacao",
        bank_code=None,
        currency=None,
        due_date=None,
        amount=_amount_of(value) if is_amount else None,
        free_field=barcode[company_end:],
        segment=segment,
        value_type=value_type,
        reference=None if is_amount else value,
        company_id=barcode[15:company_end],
    )


def is_valid(value: str) -> bool:
    """Return whether the value is a barcode or line whose check digits match (boleto.R15)."""
    s = canonical(value, _SHAPE)
    return s is not None and _kind_rule(s) is None and _wrong_digit_rule(s) is None


def parse(value: str) -> str:
    """Return the 44-digit barcode. No check digit is checked (boleto.R15)."""
    return _barcode_or_raise("boleto.parse", value)


def get_info(value: str, *, as_of: str | None = None) -> BoletoInfo:
    """Return the fields of a valid barcode or payment line, due dates read around `as_of`."""
    start = _window_start(as_of)
    s = canonical_or_raise("boleto.getInfo", value, _SHAPE)
    rule = _kind_rule(s)
    if rule is not None:
        raise _fail(ErrorKind.INVALID_INPUT, rule, "value is not a barcode or a payment line", None)
    rule = _wrong_digit_rule(s)
    if rule is not None:
        raise _fail(ErrorKind.INVALID_CHECK_DIGIT, rule, "check digits do not match", None)
    barcode = _barcode_of(s)
    if barcode.startswith("8"):
        return _slip_info(barcode)
    bank_code = barcode[:3]
    if bank_code == "988":
        raise _fail(ErrorKind.UNSUPPORTED, "boleto.R17", "the fields of bank 988 are on hold", None)
    return BoletoInfo(
        type="bancario",
        bank_code=bank_code,
        currency=barcode[3],
        due_date=_due_date(int(barcode[5:9]), start),
        amount=_amount_of(barcode[9:19]),
        free_field=barcode[19:],
        segment=None,
        value_type=None,
        reference=None,
        company_id=None,
    )


def _ld_of(s: str) -> str:
    """Return the masked digitable line of a 44-digit barcode (boleto.R24, R25)."""
    if s.startswith("8"):
        check = _mod10 if s[2] in "67" else _mod11
        blocks = (s[at : at + 11] for at in _BARCODE_BLOCKS)
        return " ".join(f"{block}-{check(block)}" for block in blocks)
    fields = (s[:4] + s[19:24], s[24:34], s[34:44])
    a, b, c = (f + str(_mod10(f)) for f in fields)
    return (
        f"{mask('ddddd.ddddd', a)} {mask('ddddd.dddddd', b)} {mask('ddddd.dddddd', c)} "
        f"{s[4]} {s[5:19]}"
    )


def format(value: str) -> str:
    """Return the masked digitable line of a 44-digit barcode (boleto.R24, R25). Shape only.

    Raises `invalid_input` for a line or a value of the wrong shape, and for an arrecadacao
    identifier outside 6 to 9 (boleto.R8).
    """
    s = _barcode_or_raise("boleto.format", value)
    rule = _kind_rule(s)
    if rule is not None:
        msg = "boleto.format: the identifier of an arrecadacao barcode is not 6 to 9"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, "boleto.format", msg, rule=rule)
    return _ld_of(s)


def generate(*, formatted: bool = False) -> str:
    """Return a random bank barcode of 44 digits, or its masked line. Test data only (R4, R26)."""
    formatted = check_bool("boleto.generate", "formatted", formatted)
    body = (
        random_chars(1, _BANK_FIRST)
        + random_chars(2, DIGITS)
        + "9"
        + random_chars(1, "123456789")
        + random_chars(38, DIGITS)
    )
    barcode = f"{body[:4]}{_bank_dac(body)}{body[4:]}"
    return _ld_of(barcode) if formatted else barcode
