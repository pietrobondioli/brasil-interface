# Copyright 2023-2026 Pietro Bondioli
"""Pix static payloads: read, check and build (pixCode.R1 to R35). At most 512 characters."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final, NoReturn

from brasil_interface._json import camel
from brasil_interface._normalise import trim
from brasil_interface.errors import BrasilInterfaceError, ErrorKind, bad_argument

__all__ = [
    "PixCodeInfo",
    "PixCodeInput",
    "build",
    "get_info",
    "is_valid",
]

_MAX_CHARS: Final = 512  # pixCode.R1
_GUI: Final = "br.gov.bcb.pix"
_NO_TXID: Final = "***"
_MAX_TEMPLATE: Final = 99  # pixCode.R16: a length has two digits
_MAX_ADDITIONAL: Final = 29  # pixCode.R18
_CRC_LENGTH: Final = 4
_CRC_POLY: Final = 0x1021  # CRC-16/CCITT-FALSE (pixCode.R9)

_PRINTABLE: Final = re.compile(r"[ -~]*")  # pixCode.R2
_FIELD: Final = re.compile(r"[0-9]{4}")
_AMOUNT: Final = re.compile(r"(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?")  # pixCode.R21, R22
_AMOUNT_CHARS: Final = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")  # pixCode.R21
_AMOUNT_MAX: Final = 13
_REQUIRED: Final = ("00", "52", "53", "58", "59", "60", "62", "63")  # pixCode.R7
_CRC: Final = re.compile("[0-9A-Fa-f]{4}")
# What each root field must match when it is there, and the rule it breaks.
_ROOT: Final = (
    ("52", re.compile("[0-9]{4}"), "pixCode.R23"),
    ("53", re.compile("986"), "pixCode.R23"),
    ("58", re.compile("BR"), "pixCode.R23"),
    ("59", re.compile(".{1,25}"), "pixCode.R24"),
    ("60", re.compile(".{1,15}"), "pixCode.R25"),
    ("61", re.compile(".+"), "pixCode.R26"),
    ("01", re.compile(".{2}"), "pixCode.R27"),
)
# What each field of the Pix template must match.
_PIX: Final = (
    ("01", re.compile(".{1,77}"), "pixCode.R14"),
    ("02", re.compile(".{1,72}"), "pixCode.R15"),
    ("25", re.compile(r"(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}"), "pixCode.R17"),
)
# What each text field of `build` must match, and the rule it breaks. The amount has _amount_rule.
_INPUT: Final = {
    "pix_key": (re.compile(r"[!-~]{1,77}"), "pixCode.R33"),
    "merchant_name": (re.compile(r"[ -~]{1,25}"), "pixCode.R24"),
    "merchant_city": (re.compile(r"[ -~]{1,15}"), "pixCode.R25"),
    "txid": (re.compile(r"\*{3}|[A-Za-z0-9]{1,25}"), "pixCode.R20"),
    "description": (re.compile(r"[ -~]{1,72}"), "pixCode.R15"),
}
_FIELDS: Final = ("pix_key", "merchant_name", "merchant_city", "amount", "txid", "description")
_PRINTED: Final = ("merchant_name", "merchant_city", "description")  # pixCode.R2 comes first
_OPTIONAL: Final = ("amount", "txid", "description")


type _Fields = list[tuple[str, str]]


@dataclass(frozen=True, slots=True)
class PixCodeInput:
    """The fields `build` takes. A required field left empty is invalid_argument."""

    pix_key: str
    merchant_name: str
    merchant_city: str
    amount: str | None = None
    txid: str | None = None
    description: str | None = None


@dataclass(frozen=True, slots=True)
class PixCodeInfo:
    """What a valid Pix code says: its key or URL, amount, txid and merchant."""

    pix_key: str | None
    url: str | None
    description: str | None
    amount: str | None
    txid: str
    merchant_name: str
    merchant_city: str


def _crc16(text: str) -> str:
    """Return the CRC-16/CCITT-FALSE of ASCII text as four upper-case hex digits (R9)."""
    crc = 0xFFFF
    for c in text:
        crc ^= ord(c) << 8
        for _ in range(8):
            top = crc & 0x8000
            crc = (crc << 1) & 0xFFFF
            if top:
                crc ^= _CRC_POLY
    return f"{crc:04X}"


def _tlv(field_id: str, value: str) -> str:
    """Return one field: ID, two-digit length, value (R3)."""
    return f"{field_id}{len(value):02d}{value}"


def _fields_of(text: str) -> _Fields | None:
    """Return the fields of a payload or template, or None on a bad layout (R3)."""
    fields: _Fields = []
    at = 0
    while at < len(text):
        head = text[at : at + 4]
        if _FIELD.fullmatch(head) is None:
            return None
        end = at + 4 + int(head[2:])
        if end > len(text):
            return None
        fields.append((head[:2], text[at + 4 : end]))
        at = end
    return fields


def _amount_rule(amount: str) -> str | None:
    """Return the rule an amount breaks, or None (R21 for the form, R22 for the number)."""
    if _AMOUNT.fullmatch(amount):
        return None
    written = len(amount) <= _AMOUNT_MAX and _AMOUNT_CHARS.fullmatch(amount)
    return "pixCode.R22" if written else "pixCode.R21"


def _first_mismatch(
    fields: dict[str, str],
    rules: Sequence[tuple[str, re.Pattern[str], str]],
) -> str | None:
    """Return the rule of the first field that is there and does not match, or None."""
    for field_id, pattern, rule in rules:
        if field_id in fields and pattern.fullmatch(fields[field_id]) is None:
            return rule
    return None


def _root_rule(
    fields: _Fields,
    root: dict[str, str],
    sub: dict[str, str],
) -> str | None:
    """Return the rule the root fields break, or None (R5 to R10)."""
    if len(root) != len(fields):
        return "pixCode.R5"
    if root.get("00", "01") != "01":
        return "pixCode.R6"
    if any(field_id not in root for field_id in _REQUIRED) or "05" not in sub:
        return "pixCode.R7"
    if fields[-1][0] != "63":
        return "pixCode.R8"
    if _CRC.fullmatch(root["63"]) is None:
        return "pixCode.R9"
    return None if root["63"] == root["63"].upper() else "pixCode.R10"


def _pix_rule(templates: list[dict[str, str]], pix: list[dict[str, str]]) -> str | None:
    """Return the rule the templates 26 to 51 break, or None (R11 to R17)."""
    if not pix or any("00" not in t for t in templates):
        return "pixCode.R11"
    if len(pix) > 1:
        return "pixCode.R12"
    if "01" not in pix[0] and "25" not in pix[0]:
        return "pixCode.R13"
    return _first_mismatch(pix[0], _PIX)


def _layout_of(text: str) -> tuple[_Fields, dict[str, _Fields]] | str:
    """Return the root fields and the templates by ID, or the rule of a bad layout (R3, R4)."""
    fields = _fields_of(text)
    if fields is None:
        return "pixCode.R3"
    nested: dict[str, _Fields] = {}
    for field_id, value in fields:
        if "26" <= field_id <= "51" or field_id == "62":
            template = _fields_of(value)
            if template is None:
                return "pixCode.R4"
            nested[field_id] = template
    return fields, nested


def _root_values_rule(root: dict[str, str], txid: str) -> str | None:
    """Return the rule the value of a root field breaks, or None (R18, R21 to R27)."""
    if not txid or len(root["62"]) > _MAX_ADDITIONAL:
        return "pixCode.R18"
    rule = _amount_rule(root["54"]) if "54" in root else None
    return rule or _first_mismatch(root, _ROOT)


def _read(value: object) -> PixCodeInfo | str:
    """Return what a payload says, or the first rule of its shape that fails (R1 to R29, R35)."""
    if not isinstance(value, str) or len(text := trim(value)) > _MAX_CHARS:
        return "pixCode.R1"
    layout = "pixCode.R2" if _PRINTABLE.fullmatch(text) is None else _layout_of(text)
    if isinstance(layout, str):
        return layout
    fields, nested = layout
    root = dict(fields)
    sub = dict(nested.get("62", []))
    templates = [dict(t) for field_id, t in nested.items() if field_id != "62"]
    pix = [t for t in templates if t.get("00", "").lower() == _GUI]
    rule = (
        _root_rule(fields, root, sub)
        or _pix_rule(templates, pix)
        or _root_values_rule(root, sub["05"])
    )
    if rule is None and any(len(dict(t)) != len(t) for t in nested.values()):
        rule = "pixCode.R35"
    if rule is not None:
        return rule
    return PixCodeInfo(
        pix_key=pix[0].get("01"),
        url=pix[0].get("25"),
        description=pix[0].get("02"),
        amount=root.get("54"),
        txid=sub["05"],
        merchant_name=root["59"],
        merchant_city=root["60"],
    )


def _crc_ok(value: str) -> bool:
    """Return whether the last four characters are the CRC of the rest (R9)."""
    text = trim(value)
    return _crc16(text[:-_CRC_LENGTH]) == text[-_CRC_LENGTH:]


def _reject(field: str, rule: str = "pixCode.R34") -> NoReturn:
    """Raise invalid_argument for a field of `build` that is wrong (R34), by its spec name."""
    fn = "pixCode.build"
    raise bad_argument(fn, field, rule, f"bad {field}")


def _field_rule(name: str, value: object) -> str | None:
    """Return the rule a field of `build` breaks, or None. A value that is not text breaks R34."""
    if not isinstance(value, str):
        return "pixCode.R34"
    if name == "amount":
        return _amount_rule(value)
    if name in _PRINTED and _PRINTABLE.fullmatch(value) is None:
        return "pixCode.R2"
    pattern, rule = _INPUT[name]
    return None if pattern.fullmatch(value) else rule


def _check_fields(fields: object) -> None:
    """Every field keeps its rule, and nothing is trimmed or changed (R34)."""
    if not isinstance(fields, PixCodeInput):
        _reject("fields")
    for name in _FIELDS:
        value = getattr(fields, name)
        rule = None if value is None and name in _OPTIONAL else _field_rule(name, value)
        if rule is not None:
            _reject(camel(name), rule)


def is_valid(value: str) -> bool:
    """Return whether the payload is a Pix code with a matching CRC."""
    return isinstance(_read(value), PixCodeInfo) and _crc_ok(value)


def get_info(value: str) -> PixCodeInfo:
    """Return what a valid Pix code says. Raises for a bad shape or a wrong CRC."""
    fn = "pixCode.getInfo"
    reading = _read(value)
    if isinstance(reading, str):
        msg = f"{fn}: value is not a Pix code"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=reading)
    if not _crc_ok(value):
        msg = f"{fn}: the CRC does not match"
        raise BrasilInterfaceError(ErrorKind.INVALID_CHECK_DIGIT, fn, msg, rule="pixCode.R9")
    return reading


def build(fields: PixCodeInput) -> str:
    """Return a static Pix code from its fields (R31, R32)."""
    _check_fields(fields)
    pix = _tlv("00", _GUI) + _tlv("01", fields.pix_key)
    if fields.description is not None:
        pix += _tlv("02", fields.description)
    if len(pix) > _MAX_TEMPLATE:
        _reject("description", "pixCode.R16")
    body = "".join(
        [
            _tlv("00", "01"),
            _tlv("26", pix),
            _tlv("52", "0000"),
            _tlv("53", "986"),
            "" if fields.amount is None else _tlv("54", fields.amount),
            _tlv("58", "BR"),
            _tlv("59", fields.merchant_name),
            _tlv("60", fields.merchant_city),
            _tlv("62", _tlv("05", _NO_TXID if fields.txid is None else fields.txid)),
            "6304",
        ],
    )
    return body + _crc16(body)
