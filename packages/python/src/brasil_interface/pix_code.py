# Copyright 2023-2026 Pietro Bondioli
"""Pix static payloads: read, check and build (pixCode.R1 to R35). At most 512 characters."""

import re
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
_CRC_LENGTH: Final = 4
_CRC_POLY: Final = 0x1021  # CRC-16/CCITT-FALSE (pixCode.R9)

_PRINTABLE: Final = re.compile(r"[ -~]+")  # pixCode.R2
_FIELD: Final = re.compile(r"[0-9]{4}")
_AMOUNT: Final = re.compile(r"(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?")  # pixCode.R21, R22
# What each root field must match when it is there (R6, R8, R10, R23 to R27).
_ROOT: Final = {
    "00": re.compile("01"),
    "01": re.compile(".{2}"),
    "52": re.compile("[0-9]{4}"),
    "53": re.compile("986"),
    "54": _AMOUNT,
    "58": re.compile("BR"),
    "59": re.compile(".{1,25}"),
    "60": re.compile(".{1,15}"),
    "61": re.compile(".+"),
    "62": re.compile(".{0,29}"),
    "63": re.compile("[0-9A-F]{4}"),
}
_REQUIRED: Final = ("00", "52", "53", "58", "59", "60", "62")  # R7; 63 is read apart, being last
# What each field of the Pix template must match (R14, R15, R17).
_PIX: Final = {
    "01": re.compile(".{1,77}"),
    "02": re.compile(".{1,72}"),
    "25": re.compile(r"(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}"),
}
# What each field of `build` must match (R20 to R22, R24, R25, R33, R34).
_INPUT: Final = {
    "pix_key": re.compile(r"[!-~]{1,77}"),
    "merchant_name": re.compile(r"[ -~]{1,25}"),
    "merchant_city": re.compile(r"[ -~]{1,15}"),
    "amount": _AMOUNT,
    "txid": re.compile(r"\*{3}|[A-Za-z0-9]{1,25}"),
    "description": re.compile(r"[ -~]{1,72}"),
}
_OPTIONAL: Final = ("amount", "txid", "description")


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


@dataclass(frozen=True, slots=True)
class _Reading:
    """A payload that passed every shape rule, and whether its CRC matches (R30)."""

    info: PixCodeInfo
    crc_ok: bool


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


def _fields_of(text: str) -> dict[str, str] | None:
    """Return the fields of a payload or template by ID. None on a bad layout or a repeated ID."""
    fields: dict[str, str] = {}
    at = 0
    while at < len(text):
        head = text[at : at + 4]
        if _FIELD.fullmatch(head) is None:
            return None
        field_id = head[:2]
        start = at + 4
        end = start + int(head[2:])
        if end > len(text) or field_id in fields:
            return None
        fields[field_id] = text[start:end]
        at = end
    return fields


def _fields_match(fields: dict[str, str], rules: dict[str, re.Pattern[str]]) -> bool:
    """Return whether every field the rules name matches its rule, when it is there."""
    return all(
        field_id not in fields or rule.fullmatch(fields[field_id]) is not None
        for field_id, rule in rules.items()
    )


def _pix_template(root: dict[str, str]) -> dict[str, str] | None:
    """Return the one Pix template among fields 26 to 51 (R11, R12). Each needs a GUI."""
    templates = [_fields_of(v) for field_id, v in root.items() if "26" <= field_id <= "51"]
    complete = [t for t in templates if t is not None and "00" in t]
    if len(complete) != len(templates):
        return None
    pix = [t for t in complete if t["00"].lower() == _GUI]
    return pix[0] if len(pix) == 1 else None


def _read(value: object) -> _Reading | None:
    """Return the reading of a payload, or None when a shape rule fails (R1 to R29, R35)."""
    text = trim(value) if isinstance(value, str) else ""
    if len(text) > _MAX_CHARS or _PRINTABLE.fullmatch(text) is None:
        return None
    root = _fields_of(text)
    if (
        root is None
        or list(root)[-1] != "63"
        or any(field_id not in root for field_id in _REQUIRED)
        or not _fields_match(root, _ROOT)
    ):
        return None
    sub = _fields_of(root["62"])
    txid = sub.get("05") if sub is not None else None
    pix = _pix_template(root)
    if not txid or pix is None or ("01" not in pix and "25" not in pix):
        return None
    if not _fields_match(pix, _PIX):
        return None
    info = PixCodeInfo(
        pix_key=pix.get("01"),
        url=pix.get("25"),
        description=pix.get("02"),
        amount=root.get("54"),
        txid=txid,
        merchant_name=root["59"],
        merchant_city=root["60"],
    )
    return _Reading(info, crc_ok=_crc16(text[:-_CRC_LENGTH]) == text[-_CRC_LENGTH:])


def _reject(field: str) -> NoReturn:
    """Raise invalid_argument for a field of `build` that is wrong (R34), by its spec name."""
    fn = "pixCode.build"
    raise bad_argument(fn, field, "pixCode.R34", f"bad {field}")


def _check_fields(fields: object) -> None:
    """Every field keeps its rule, and nothing is trimmed or changed (R34)."""
    if not isinstance(fields, PixCodeInput):
        _reject("fields")
    for name, rule in _INPUT.items():
        value = getattr(fields, name)
        if value is None and name in _OPTIONAL:
            continue
        if not (isinstance(value, str) and rule.fullmatch(value)):
            _reject(camel(name))


def is_valid(value: str) -> bool:
    """Return whether the payload is a Pix code with a matching CRC."""
    reading = _read(value)
    return reading is not None and reading.crc_ok


def get_info(value: str) -> PixCodeInfo:
    """Return what a valid Pix code says. Raises for a bad shape or a wrong CRC."""
    fn = "pixCode.getInfo"
    reading = _read(value)
    if reading is None:
        msg = f"{fn}: value is not a Pix code"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="pixCode.R3")
    if not reading.crc_ok:
        msg = f"{fn}: the CRC does not match"
        raise BrasilInterfaceError(ErrorKind.INVALID_CHECK_DIGIT, fn, msg, rule="pixCode.R30")
    return reading.info


def build(fields: PixCodeInput) -> str:
    """Return a static Pix code from its fields (R31, R32)."""
    _check_fields(fields)
    pix = _tlv("00", _GUI) + _tlv("01", fields.pix_key)
    if fields.description is not None:
        pix += _tlv("02", fields.description)
    if len(pix) > _MAX_TEMPLATE:
        _reject("description")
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
