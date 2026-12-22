"""Reference client for the brasilApi domain (domains/brasilApi/rules.pt-br.md), run against recorded fixtures."""

import re
from collections.abc import Callable
from typing import Any

from network import NOT_FOUND, Http, base_url, get
from norm import CAP, JSON, RefError, is_digits, trim

BASE = "https://brasilapi.com.br"
BAD_REQUEST = 400
LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"  # brasilApi.R16
CNPJ_LENGTH = 14
DDD_LENGTH = 2
NCM_LENGTH = 8
DOMAIN_MAX_LENGTH = 253


def call(http: Http, base: str, path: str, *, refused: str = "upstream") -> tuple[int, JSON]:
    """GET base + path. A 400 raises `refused` (invalid_input or upstream, by the rule)."""
    status, body = get(http, base + path, (BAD_REQUEST,))
    if status == BAD_REQUEST:
        raise RefError(kind=refused)
    return status, body


def shaped[T](fn: Callable[[Any], T], body: JSON) -> T:
    """Map a reply; a body outside the rule's shape is upstream (brasilApi.R2)."""
    try:
        return fn(body)
    except (KeyError, TypeError, AttributeError, ValueError):
        raise RefError(kind="upstream") from None


def ident(raw: object) -> str:
    """C-NORM-8: the trimmed identifier. Over 256 code points, counted before trim, or not text, is invalid_argument."""
    if not isinstance(raw, str) or len(raw) > CAP:
        raise RefError(kind="invalid_argument")
    return trim(raw)


def int_arg(raw: object, lo: int, hi: int) -> int:
    """Return the integer argument inside [lo, hi], else invalid_argument."""
    if not isinstance(raw, int) or isinstance(raw, bool) or not lo <= raw <= hi:
        raise RefError(kind="invalid_argument")
    return raw


def cnpj_of(b: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R4: the CnpjInfo of a reply."""
    opened = b["data_inicio_atividade"]
    if opened is not None and not isinstance(opened, str):
        msg = "data_inicio_atividade"
        raise TypeError(msg)
    return {
        "cnpj": b["cnpj"],
        "legalName": b["razao_social"],
        "tradeName": b["nome_fantasia"],
        "status": b["descricao_situacao_cadastral"],
        "openedOn": opened,
        "city": b["municipio"],
        "uf": b["uf"],
        "zipCode": b["cep"],
    }


def bank_of(b: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R5: a Bank."""
    return {"ispb": b["ispb"], "name": b["name"], "code": b["code"], "fullName": b["fullName"]}


def holiday_of(h: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R9: a Holiday."""
    return {"date": h["date"], "name": h["name"], "category": h["type"]}


def isbn_of(b: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R12: an IsbnBook."""
    if not re.fullmatch(r"[0-9]{13}", b["isbn"]):
        msg = "isbn"
        raise TypeError(msg)
    return {
        "isbn": b["isbn"],
        "title": b["title"],
        "subtitle": b["subtitle"],
        "authors": b["authors"],
        "publisher": b["publisher"],
        "year": b["year"],
    }


def ncm_of(b: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R14: an NcmCode."""
    code = b["codigo"].replace(".", "")
    if not is_digits(code) or len(code) != NCM_LENGTH:
        msg = "ncm"
        raise TypeError(msg)
    return {"code": code, "description": b["descricao"], "startDate": b["data_inicio"], "endDate": b["data_fim"]}


def participant_of(p: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R15: a PixParticipant."""
    return {
        "ispb": p["ispb"],
        "name": p["nome"],
        "shortName": p["nome_reduzido"],
        "modality": p["modalidade_participacao"],
        "participationType": p["tipo_participacao"],
        "startedOn": p["inicio_operacao"],
    }


def decimal_of(v: object) -> str:
    """brasilApi.R18: the JSON number as a decimal string; an exponent or a non-number is upstream."""
    if isinstance(v, bool) or not isinstance(v, int | float):
        msg = "valor"
        raise TypeError(msg)
    if isinstance(v, int):
        return str(v)
    text = repr(v)
    if "e" in text or "E" in text:
        msg = "valor"
        raise TypeError(msg)
    return text


def rate_of(r: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R18: a Rate."""
    return {"name": r["nome"], "value": decimal_of(r["valor"])}


def forecast_of(b: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R20: a CptecForecast."""
    return {
        "city": b["cidade"],
        "state": b["estado"],
        "updatedOn": b["atualizado_em"],
        "days": [
            {"date": c["data"], "condition": c["condicao_desc"], "min": c["min"], "max": c["max"]} for c in b["clima"]
        ],
    }


def ddd_of(b: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R7: a DddInfo."""
    return {"state": b["state"], "cities": b["cities"]}


def fipe_of(m: dict[str, Any]) -> dict[str, Any]:
    """brasilApi.R10: a FipeBrand."""
    return {"code": m["valor"], "name": m["nome"]}


def items(
    body: JSON, fn: Callable[[Any], dict[str, Any]], key: Callable[[dict[str, Any]], Any]
) -> list[dict[str, Any]]:
    """Map a list reply and sort it by key. A non-list body is upstream."""
    if not isinstance(body, list):
        raise RefError(kind="upstream")
    return sorted(shaped(lambda b: [fn(x) for x in b], body), key=key)


def _cnpj(http: Http, base: str, a: list[Any]) -> object:
    cnpj = re.sub(r"[./ -]", "", ident(a[0]))
    if len(cnpj) != CNPJ_LENGTH or not is_digits(cnpj):
        raise RefError(kind="invalid_argument")
    status, body = call(http, base, f"/api/cnpj/v1/{cnpj}", refused="invalid_input")
    if status == NOT_FOUND:
        raise RefError(kind="not_found")
    return shaped(cnpj_of, body)


def _banks(http: Http, base: str, _a: list[Any]) -> object:
    _, body = call(http, base, "/api/banks/v1")
    return items(body, bank_of, lambda b: b["ispb"])


def _ddd(http: Http, base: str, a: list[Any]) -> object:
    ddd = ident(a[0])
    if len(ddd) != DDD_LENGTH or not is_digits(ddd):
        raise RefError(kind="invalid_argument")
    status, body = call(http, base, f"/api/ddd/v1/{ddd}", refused="invalid_input")
    if status == NOT_FOUND:
        return None
    return shaped(ddd_of, body)


def _holidays(http: Http, base: str, a: list[Any]) -> object:
    year = int_arg(a[0], 1900, 2199)
    status, body = call(http, base, f"/api/feriados/v1/{year}")
    if status == NOT_FOUND:
        raise RefError(kind="not_found")
    return items(body, holiday_of, lambda h: (h["date"], h["name"]))


def _fipe(http: Http, base: str, _a: list[Any]) -> object:
    _, body = call(http, base, "/api/fipe/marcas/v1")
    return items(body, fipe_of, lambda m: m["code"])


def _isbn(http: Http, base: str, a: list[Any]) -> object:
    s = re.sub(r"[ -]", "", ident(a[0]))
    if re.fullmatch(r"[0-9]{9}[0-9Xx]", s):
        s = s[:9] + "X" if s[9] in "Xx" else s
    elif not re.fullmatch(r"[0-9]{13}", s):
        raise RefError(kind="invalid_argument")
    status, body = call(http, base, f"/api/isbn/v1/{s}", refused="invalid_input")
    if status == NOT_FOUND:
        raise RefError(kind="not_found")
    return shaped(isbn_of, body)


def _ncm(http: Http, base: str, a: list[Any]) -> object:
    code = ident(a[0]).replace(".", "")
    if len(code) != NCM_LENGTH or not is_digits(code):
        raise RefError(kind="invalid_argument")
    status, body = call(http, base, f"/api/ncm/v1/{code}")
    if status == NOT_FOUND:
        return None
    return shaped(ncm_of, body)


def _pix_participants(http: Http, base: str, _a: list[Any]) -> object:
    _, body = call(http, base, "/api/pix/v1/participants")
    return items(body, participant_of, lambda p: p["ispb"])


def _registro_br(http: Http, base: str, a: list[Any]) -> object:
    d = ident(a[0]).lower()
    if len(d) > DOMAIN_MAX_LENGTH or not re.fullmatch(rf"(?:{LABEL}\.)+br", d):
        raise RefError(kind="invalid_argument")
    _, body = call(http, base, f"/api/registrobr/v1/{d}")
    status = shaped(lambda b: b["status"], body)
    if status not in ("AVAILABLE", "REGISTERED", "UNAVAILABLE"):
        raise RefError(kind="upstream")
    return {"domain": shaped(lambda b: b["fqdn"], body), "available": status == "AVAILABLE"}


def _rates(http: Http, base: str, _a: list[Any]) -> object:
    _, body = call(http, base, "/api/taxas/v1")
    return items(body, rate_of, lambda r: r["name"])


def _cptec(http: Http, base: str, a: list[Any]) -> object:
    city = int_arg(a[0], 1, 2**53 - 1)
    status, body = call(http, base, f"/api/cptec/v1/clima/previsao/{city}")
    if status == NOT_FOUND:
        return None
    return shaped(forecast_of, body)


HANDLERS: dict[str, Callable[[Http, str, list[Any]], object]] = {
    "cnpj": _cnpj,
    "banks": _banks,
    "ddd": _ddd,
    "holidays": _holidays,
    "fipe": _fipe,
    "isbn": _isbn,
    "ncm": _ncm,
    "pixParticipants": _pix_participants,
    "registroBrAvailability": _registro_br,
    "rates": _rates,
    "cptec": _cptec,
}


def answer(_contract: dict[str, Any], case: dict[str, Any], http: Http) -> dict[str, object]:
    """Answer one brasilApi case: `returns`, or the error kind."""
    op = case["fn"].split(".")[1]
    a = case["args"]
    base = base_url(case.get("options") or {}, BASE)  # options first (C-SIG-12)
    if op not in HANDLERS:
        raise RefError(kind="invalid_argument")
    return {"returns": HANDLERS[op](http, base, a)}
