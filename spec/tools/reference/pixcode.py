"""Reference evaluator for pixCode (BR Code EMV payload, domains/pixCode/rules.pt-br.md)."""

import re
from typing import Any

from norm import JSON, RefError, trim

CAP = 512  # pixCode.R1 (DEC-91), not the 256 of C-NORM-8
GUI = "br.gov.bcb.pix"
AMOUNT = re.compile(r"(0|[1-9][0-9]{0,9})(\.[0-9]{1,2})?")
SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://")
ROOT_REQUIRED = ("52", "53", "58", "59", "60", "62")
ID_LENGTH = 2  # a TLV id and its length are two digits each
POINT_OF_USE_LENGTH = 2  # the root field 01 (point of initiation) is two digits
MERCHANT_NAME_MAX = 25
CITY_MAX = 15
AMOUNT_MAX = 13
TXID_MAX = 25
EXTRA_MAX = 29  # the additional data field (62) is at most 29 characters
PIX_MIN_ID, PIX_MAX_ID = 26, 51  # merchant account information templates
KEY_MAX = 77
DESCRIPTION_MAX = 72
URL_MAX = 77
TEMPLATE_MAX = 99
ASCII_FIRST, ASCII_LAST = 0x20, 0x7E  # printable ASCII, space included
ASCII_KEY_FIRST = 0x21  # a Pix key has no space
BUILD_KEYS = {"pixKey", "merchantName", "merchantCity", "amount", "txid", "description"}


def crc16(data: bytes) -> int:
    """CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, no reflection, xorout 0."""
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def printable(s: str) -> bool:
    """Whether every character is printable ASCII."""
    return all(ASCII_FIRST <= ord(c) <= ASCII_LAST for c in s)


def two_digits(s: str) -> bool:
    """Whether the text is exactly two ASCII digits."""
    return len(s) == ID_LENGTH and all("0" <= c <= "9" for c in s)


def fields(s: str) -> list[tuple[str, str]]:
    """TLV list [(id, value)]: 2-digit id, 2-digit length, value; anything else is invalid_input."""
    out: list[tuple[str, str]] = []
    pos = 0
    while pos < len(s):
        i, n = s[pos : pos + ID_LENGTH], s[pos + ID_LENGTH : pos + 2 * ID_LENGTH]
        if not (two_digits(i) and two_digits(n)) or pos + 2 * ID_LENGTH + int(n) > len(s):
            raise RefError(kind="invalid_input")
        out.append((i, s[pos + 2 * ID_LENGTH : pos + 2 * ID_LENGTH + int(n)]))
        pos += 2 * ID_LENGTH + int(n)
    return out


def unique(fs: list[tuple[str, str]]) -> dict[str, str]:
    """Return the fields as a dict; a repeated id is invalid_input."""
    d: dict[str, str] = {}
    for i, v in fs:
        if i in d:
            raise RefError(kind="invalid_input")
        d[i] = v
    return d


def tlv(*pairs: tuple[str, str]) -> str:
    """Encode (id, value) pairs as TLV text."""
    return "".join(f"{i}{len(v):02d}{v}" for i, v in pairs)


def check_root(root: dict[str, str]) -> None:
    """pixCode.R2 to R8: the fields of the root template, their shapes and lengths."""
    if root.get("00") != "01" or any(k not in root for k in ROOT_REQUIRED):
        raise RefError(kind="invalid_input")
    if not re.fullmatch(r"[0-9]{4}", root["52"]) or root["53"] != "986" or root["58"] != "BR":
        raise RefError(kind="invalid_input")
    if not 1 <= len(root["59"]) <= MERCHANT_NAME_MAX or not 1 <= len(root["60"]) <= CITY_MAX:
        raise RefError(kind="invalid_input")
    if ("61" in root and not root["61"]) or ("01" in root and len(root["01"]) != POINT_OF_USE_LENGTH):
        raise RefError(kind="invalid_input")
    if "54" in root and not (len(root["54"]) <= AMOUNT_MAX and AMOUNT.fullmatch(root["54"])):
        raise RefError(kind="invalid_input")


def pix_template(fs: list[tuple[str, str]]) -> dict[str, str]:
    """Return the one merchant account information template for the Pix GUI (pixCode.R9)."""
    pix: list[dict[str, str]] = []
    for i, v in fs:
        if PIX_MIN_ID <= int(i) <= PIX_MAX_ID:
            t = unique(fields(v))
            if "00" not in t:
                raise RefError(kind="invalid_input")
            if t["00"].lower() == GUI:
                pix.append(t)
    if len(pix) != 1:
        raise RefError(kind="invalid_input")
    return pix[0]


def check_template(t: dict[str, str]) -> None:
    """pixCode.R10 to R12: the Pix template's key, description and URL."""
    if ("01" not in t and "25" not in t) or ("01" in t and not 1 <= len(t["01"]) <= KEY_MAX):
        raise RefError(kind="invalid_input")
    if "02" in t and not 1 <= len(t["02"]) <= DESCRIPTION_MAX:
        raise RefError(kind="invalid_input")
    if "25" in t and (not 1 <= len(t["25"]) <= URL_MAX or SCHEME.match(t["25"])):
        raise RefError(kind="invalid_input")


def get_info(value: object) -> dict[str, str | None]:
    """pixCode.getInfo: the fields of a valid BR Code payload."""
    if not isinstance(value, str):
        raise RefError(kind="invalid_input")
    s = trim(value)
    if len(s) > CAP or not printable(s):
        raise RefError(kind="invalid_input")
    fs = fields(s)
    if not fs or fs[-1][0] != "63" or not re.fullmatch(r"[0-9A-F]{4}", fs[-1][1]):
        raise RefError(kind="invalid_input")
    root = unique(fs)
    check_root(root)
    extra = unique(fields(root["62"]))
    if len(root["62"]) > EXTRA_MAX or not 1 <= len(extra.get("05", "")) <= TXID_MAX:
        raise RefError(kind="invalid_input")
    t = pix_template(fs)
    check_template(t)
    if fs[-1][1] != f"{crc16(s[:-4].encode('ascii')):04X}":
        raise RefError(kind="invalid_check_digit")
    return {
        "pixKey": t.get("01"),
        "url": t.get("25"),
        "description": t.get("02"),
        "amount": root.get("54"),
        "txid": extra["05"],
        "merchantName": root["59"],
        "merchantCity": root["60"],
    }


def optional_text(v: JSON) -> str | None:
    """Return a value that is either absent or a string; anything else is invalid_argument."""
    if v is None or isinstance(v, str):
        return v
    raise RefError(kind="invalid_argument")


def build(inp: JSON) -> str:
    """pixCode.build: the BR Code payload for the given fields, with its CRC."""
    if not isinstance(inp, dict) or set(inp) - BUILD_KEYS:
        raise RefError(kind="invalid_argument")
    key, name, city = inp.get("pixKey"), inp.get("merchantName"), inp.get("merchantCity")
    if not isinstance(key, str) or not isinstance(name, str) or not isinstance(city, str):
        raise RefError(kind="invalid_argument")
    amount = optional_text(inp.get("amount"))
    txid = optional_text(inp.get("txid"))
    info = optional_text(inp.get("description"))
    txid = "***" if txid is None else txid
    ok = (
        1 <= len(key) <= KEY_MAX
        and all(ASCII_KEY_FIRST <= ord(c) <= ASCII_LAST for c in key)
        and 1 <= len(name) <= MERCHANT_NAME_MAX
        and printable(name)
        and 1 <= len(city) <= CITY_MAX
        and printable(city)
        and (txid == "***" or (len(txid) <= TXID_MAX and re.fullmatch(r"[A-Za-z0-9]+", txid)))
        and (amount is None or (len(amount) <= AMOUNT_MAX and AMOUNT.fullmatch(amount)))
        and (info is None or (1 <= len(info) <= DESCRIPTION_MAX and printable(info)))
    )
    template = tlv(("00", GUI), ("01", key)) + (tlv(("02", info)) if info is not None else "")
    if not ok or len(template) > TEMPLATE_MAX:
        raise RefError(kind="invalid_argument")
    body = (
        tlv(("00", "01"), ("26", template), ("52", "0000"), ("53", "986"))
        + (tlv(("54", amount)) if amount is not None else "")
        + tlv(("58", "BR"), ("59", name), ("60", city), ("62", tlv(("05", txid))))
        + "6304"
    )
    return body + f"{crc16(body.encode('ascii')):04X}"


def answer(case: dict[str, Any]) -> dict[str, object] | None:
    """Answer one pixCode case with `returns`, or with the error kind it raises."""
    op = case["fn"].split(".")[1]
    arg = case["args"][0]
    try:
        if op == "isValid":
            try:
                get_info(arg)
            except RefError:
                return {"returns": False}
            else:
                return {"returns": True}
        if op == "getInfo":
            return {"returns": get_info(arg)}
        if op == "build":
            return {"returns": build(arg)}
    except RefError as e:
        return {"error": {"kind": e.kind}}
    return None


def self_check() -> list[str]:
    """Check the CRC routine against its published check value."""
    return [] if f"{crc16(b'123456789'):04X}" == "29B1" else ["crc16-ccitt-false: check value of 123456789 is not 29B1"]
