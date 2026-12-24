# Copyright 2023-2026 Pietro Bondioli
"""CEP addresses from ViaCEP or BrasilAPI, and ViaCEP address search (cep.R9 to R28)."""

import re
from dataclasses import dataclass
from typing import Final, Literal, cast
from urllib.parse import quote

from brasil_interface_apis._text import check_text, trim, uf_of, within_cap
from brasil_interface_apis.errors import bad_argument, bad_input
from brasil_interface_apis.http import (
    client_of,
    get_json,
    items_of,
    mismatch,
    object_of,
    record_or_none,
    text_field,
)

__all__ = [
    "CepAddress",
    "get_address_info",
    "get_info_by_address",
]

_VIA_CEP: Final = "https://viacep.com.br"
_BRASIL_API: Final = "https://brasilapi.com.br"
_SEPARATORS: Final = re.compile(r"[.\- ]")
_EIGHT_DIGITS: Final = re.compile(r"[0-9]{8}")
_SYMBOL: Final = re.compile(r"[^A-Za-z0-9]")
_LETTER: Final = re.compile(r"[A-Za-z]")
_MIN_SEARCH: Final = 3


@dataclass(frozen=True, slots=True)
class CepAddress:
    """A Brazilian address by CEP: the fields ViaCEP and BrasilAPI both give (DEC-159).

    `cep` is eight digits, no hyphen. An empty field from the provider is empty text.
    """

    cep: str
    uf: str
    city: str
    neighborhood: str
    street: str


def _cep_of(fn: str, value: object) -> str:
    """Return the CEP without its separators, or raise invalid_input (cep.R1 to R3)."""
    if not within_cap(value):
        raise bad_input(fn, "cep", "cep.R1", "cep is over 256 code points")
    check_text(fn, "cep", value)
    key = _SEPARATORS.sub("", trim(value))
    if _EIGHT_DIGITS.fullmatch(key) is None:
        rule = "cep.R3" if _LETTER.search(key) else "cep.R1"
        rule = "cep.R2" if _SYMBOL.search(key) else rule
        raise bad_input(fn, "cep", rule, "cep is not 8 digits")
    return key


def _digits_of(fn: str, value: str) -> str:
    """Return the eight digits of a provider reply, or raise upstream (cep.R25)."""
    if _EIGHT_DIGITS.fullmatch(value) is None:
        raise mismatch(fn)
    return value


def _term_of(fn: str, field: str, value: object) -> str:
    """Return the trimmed term, or raise invalid_input (cep.R13).

    Not text, longer than 256 code points, or too short: refused.
    """
    if not within_cap(value):
        raise bad_input(fn, field, "cep.R13", f"{field} is longer than 256 code points")
    check_text(fn, field, value)
    term = trim(value)
    if len(term) < _MIN_SEARCH:
        raise bad_input(fn, field, "cep.R13", f"{field} has fewer than 3 characters")
    return term


def _provider_url(fn: str, provider: object) -> str:
    """Return the default base URL of a provider, or raise invalid_argument (cep.R23, C-OPT-2)."""
    if provider is None or provider == "viaCep":
        return _VIA_CEP
    if provider == "brasilApi":
        return _BRASIL_API
    raise bad_argument(fn, "provider", "C-OPT-2", "provider is not viaCep or brasilApi")


def _via_cep_of(fn: str, raw: dict[str, object]) -> CepAddress:
    """Return an address of ViaCEP, its hyphen removed from the CEP (cep.R25)."""
    return CepAddress(
        cep=_digits_of(fn, text_field(fn, raw, "cep").replace("-", "", 1)),
        uf=text_field(fn, raw, "uf"),
        city=text_field(fn, raw, "localidade"),
        neighborhood=text_field(fn, raw, "bairro"),
        street=text_field(fn, raw, "logradouro"),
    )


def _brasil_api_of(fn: str, raw: dict[str, object]) -> CepAddress:
    """Return an address of BrasilAPI (cep.R25)."""
    return CepAddress(
        cep=_digits_of(fn, text_field(fn, raw, "cep")),
        uf=text_field(fn, raw, "state"),
        city=text_field(fn, raw, "city"),
        neighborhood=text_field(fn, raw, "neighborhood"),
        street=text_field(fn, raw, "street"),
    )


def _is_not_found(body: object) -> bool:
    """Return whether a ViaCEP body is its `erro` reply, as text or as a boolean (cep.R26)."""
    if not isinstance(body, dict):
        return False
    erro = cast("dict[str, object]", body).get("erro")
    return erro == "true" or erro is True


def get_address_info(
    cep: str,
    /,
    *,
    provider: Literal["viaCep", "brasilApi"] = "viaCep",
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> CepAddress | None:
    """Return the address of a CEP, or None when the provider does not have it (cep.R9 to R27)."""
    fn = "cep.getAddressInfo"
    client = client_of(fn, _provider_url(fn, provider), base_url, timeout, user_agent)
    key = _cep_of(fn, cep)
    if provider == "brasilApi":
        return record_or_none(client, f"/api/cep/v2/{key}", _brasil_api_of)
    body = get_json(client, f"/ws/{key}/json/")
    return None if _is_not_found(body) else _via_cep_of(fn, object_of(fn, body))


def get_info_by_address(
    uf: str,
    city: str,
    street: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[CepAddress]:
    """Return the ViaCEP addresses of a UF, city and street search, in reply order (R13 to R28)."""
    fn = "cep.getInfoByAddress"
    client = client_of(fn, _VIA_CEP, base_url, timeout, user_agent)
    state = uf_of(fn, uf)
    town = _term_of(fn, "city", city)
    road = _term_of(fn, "street", street)
    body = get_json(client, f"/ws/{state}/{quote(town, safe='')}/{quote(road, safe='')}/json/")
    return [_via_cep_of(fn, object_of(fn, item)) for item in items_of(fn, body)]
