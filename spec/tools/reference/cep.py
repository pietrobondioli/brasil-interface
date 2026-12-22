"""Reference client for the cep network functions (domains/cep/rules.pt-br.md), run against recorded fixtures."""

import re
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

from network import NOT_FOUND, Http, base_url, get
from norm import CAP, JSON, RefError, is_digits, trim
from norm import uf as norm_uf

PROVIDERS = {"viaCep": "https://viacep.com.br", "brasilApi": "https://brasilapi.com.br"}  # cep.R16
SEPARATORS = re.compile(r"[.\- ]")  # cep.R2: `.`, `-` and the space
CEP_LENGTH = 8
MIN_CITY_OR_STREET = 3  # cep.R13


def cep_of(raw: object) -> str:
    """cep.R1, cep.R2, cep.R3, cep.R9: the canonical CEP, or invalid_input before any request."""
    if isinstance(raw, str) and len(raw) > CAP:  # C-NORM-8, counted before trim
        raise RefError(kind="invalid_input")
    s = SEPARATORS.sub("", trim(raw)) if isinstance(raw, str) else ""
    if len(s) != CEP_LENGTH or not is_digits(s):
        raise RefError(kind="invalid_input")
    return s


def address_of(c: JSON, keys: dict[str, str]) -> dict[str, JSON]:
    """cep.R17: a CepAddress from one reply item; a missing field or a CEP without 8 digits is upstream."""
    if not isinstance(c, dict):
        msg = "reply item"
        raise TypeError(msg)
    cep = c[keys["cep"]]
    digits = SEPARATORS.sub("", cep) if isinstance(cep, str) else ""
    if len(digits) != CEP_LENGTH or not is_digits(digits):
        msg = "cep"
        raise TypeError(msg)
    return {
        "cep": digits,
        "uf": c[keys["uf"]],
        "city": c[keys["city"]],
        "neighborhood": c[keys["neighborhood"]],
        "street": c[keys["street"]],
    }


VIACEP = {"cep": "cep", "uf": "uf", "city": "localidade", "neighborhood": "bairro", "street": "logradouro"}  # cep.R18
BRASILAPI = {"cep": "cep", "uf": "state", "city": "city", "neighborhood": "neighborhood", "street": "street"}  # cep.R18


def answer(_contract: dict[str, Any], case: dict[str, Any], http: Http) -> dict[str, object]:
    """Answer one cep network case: `returns`, or the error kind."""
    op = case["fn"].split(".")[1]
    a = case["args"]
    opts: dict[str, Any] = case.get("options") or {}
    provider = opts.get("provider", "viaCep")
    if provider not in PROVIDERS:  # cep.R16, C-OPT-2
        raise RefError(kind="invalid_argument")
    base = base_url(opts, PROVIDERS[provider])
    if op == "getAddressInfo":
        cep = cep_of(a[0])
        if provider == "viaCep":
            status, body = get(http, f"{base}/ws/{cep}/json/")
            if status == NOT_FOUND:
                raise RefError(kind="not_found")
            if isinstance(body, dict) and body.get("erro") in (True, "true"):  # cep.R19
                return {"returns": None}
            return {"returns": _shaped(lambda: address_of(body, VIACEP))}
        status, body = get(http, f"{base}/api/cep/v2/{cep}")
        if status == NOT_FOUND:  # cep.R20
            return {"returns": None}
        return {"returns": _shaped(lambda: address_of(body, BRASILAPI))}
    if op == "getInfoByAddress":
        uf = norm_uf(a[0])
        city, street = trim(a[1]) if isinstance(a[1], str) else "", trim(a[2]) if isinstance(a[2], str) else ""
        if len(city) < MIN_CITY_OR_STREET or len(street) < MIN_CITY_OR_STREET:  # cep.R13
            raise RefError(kind="invalid_input")
        status, body = get(http, f"{base}/ws/{uf}/{quote(city, safe='')}/{quote(street, safe='')}/json/")
        if not isinstance(body, list):
            raise RefError(kind="upstream")
        return {"returns": _shaped(lambda: [address_of(x, VIACEP) for x in body])}
    raise RefError(kind="invalid_argument")


def _shaped[T](fn: Callable[[], T]) -> T:
    """Map a reply; a body outside the rules' shape is upstream (cep.R12)."""
    try:
        return fn()
    except (KeyError, TypeError, AttributeError):
        raise RefError(kind="upstream") from None
