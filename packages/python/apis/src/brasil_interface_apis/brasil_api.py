# Copyright 2023-2026 Pietro Bondioli
"""BrasilAPI: banks, CNPJ, area codes, holidays, FIPE, ISBN, NCM, Pix, .br, rates, CPTEC."""

import re
import string
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from brasil_interface_apis._text import trim, within_cap
from brasil_interface_apis.errors import bad_argument
from brasil_interface_apis.http import (
    JsonNumber,
    Refusal,
    client_of,
    field_of,
    get_json,
    int_or_null,
    items_of,
    mismatch,
    object_of,
    record_or_none,
    text_field,
    text_or_null,
    texts_field,
)

__all__ = [
    "Bank",
    "CnpjInfo",
    "CptecDay",
    "CptecForecast",
    "DddInfo",
    "DomainAvailability",
    "FipeBrand",
    "Holiday",
    "IsbnBook",
    "NcmCode",
    "PixParticipant",
    "Rate",
    "banks",
    "cnpj",
    "cptec",
    "ddd",
    "fipe",
    "holidays",
    "isbn",
    "ncm",
    "pix_participants",
    "rates",
    "registro_br_availability",
]

_BASE_URL: Final = "https://brasilapi.com.br"
_CNPJ_SEPARATORS: Final = re.compile(r"[./ -]")
_ISBN_SEPARATORS: Final = re.compile(r"[ -]")
_DOT: Final = re.compile(r"\.")
_CNPJ: Final = re.compile(r"[0-9]{14}")
_DDD: Final = re.compile(r"[0-9]{2}")
_NCM: Final = re.compile(r"[0-9]{8}")
_ISBN: Final = re.compile(r"(?:[0-9]{9}[0-9Xx]|[0-9]{13})")
_DOMAIN: Final = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+br")
_DOMAIN_LONGEST: Final = 253
_ASCII_LOWER: Final = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)
_DECIMAL: Final = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
_MAX_SAFE_INTEGER: Final = 2**53 - 1


@dataclass(frozen=True, slots=True)
class Bank:
    """A bank or payment institution: its ISPB, its name, its COMPE code and its full name."""

    ispb: str
    name: str
    code: int | None
    full_name: str


@dataclass(frozen=True, slots=True)
class DddInfo:
    """The state and the cities of an area code (DDD). `state` is the UF."""

    state: str
    cities: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Holiday:
    """A national holiday: its ISO date, its name and its category, such as `national`."""

    date: str
    name: str
    category: str


@dataclass(frozen=True, slots=True)
class FipeBrand:
    """A car brand of the FIPE table: its code, as text, and its name."""

    code: str
    name: str


@dataclass(frozen=True, slots=True)
class CnpjInfo:
    """A company in the CNPJ register. `zip_code` is the CEP, eight digits."""

    cnpj: str
    legal_name: str
    trade_name: str
    status: str
    opened_on: str | None
    city: str
    uf: str
    zip_code: str


@dataclass(frozen=True, slots=True)
class IsbnBook:
    """A book, by its ISBN-13."""

    isbn: str
    title: str
    subtitle: str | None
    authors: tuple[str, ...]
    publisher: str | None
    year: int | None


@dataclass(frozen=True, slots=True)
class NcmCode:
    """An NCM code of the Mercosur nomenclature: eight digits, no dots, with its validity."""

    code: str
    description: str
    start_date: str
    end_date: str


@dataclass(frozen=True, slots=True)
class PixParticipant:
    """An institution that takes part in Pix."""

    ispb: str
    name: str
    short_name: str
    modality: str
    participation_type: str
    started_on: str | None


@dataclass(frozen=True, slots=True)
class DomainAvailability:
    """Whether a `.br` domain is free to register. `domain` is lower case."""

    domain: str
    available: bool


@dataclass(frozen=True, slots=True)
class Rate:
    """A reference rate or index. `value` is a decimal string, such as "13.75"."""

    name: str
    value: str


@dataclass(frozen=True, slots=True)
class CptecDay:
    """One day of a CPTEC forecast."""

    date: str
    condition: str
    min: int | None
    max: int | None


@dataclass(frozen=True, slots=True)
class CptecForecast:
    """The forecast of a CPTEC city. `updated_on` is the ISO date of the forecast."""

    city: str
    state: str
    updated_on: str
    days: tuple[CptecDay, ...]


def _key_of(
    fn: str,
    field: str,
    rule: str,
    value: object,
    form: re.Pattern[str],
    strip: re.Pattern[str] | None = None,
) -> str:
    """Return the trimmed value without its separators, or raise invalid_argument (brasilApi.R3)."""
    if not within_cap(value):
        raise bad_argument(fn, field, "C-NORM-8", f"{field} is over 256 code points")
    plain = trim(value)
    key = plain if strip is None else strip.sub("", plain)
    if form.fullmatch(key) is None:
        raise bad_argument(fn, field, rule, f"{field} has the wrong form")
    return key


def _domain_of(fn: str, value: object) -> str:
    """Return the domain trimmed and lower-cased in ASCII, or raise invalid_argument (R16)."""
    if not within_cap(value):
        raise bad_argument(fn, "domain", "C-NORM-8", "domain is over 256 code points")
    key = trim(value).translate(_ASCII_LOWER)
    if len(key) > _DOMAIN_LONGEST or _DOMAIN.fullmatch(key) is None:
        raise bad_argument(fn, "domain", "brasilApi.R16", "domain is not a .br name")
    return key


def _whole_in(fn: str, field: str, rule: str, value: object, low: int, high: int) -> int:
    """Return an integer from `low` to `high`, or raise invalid_argument (R8, R19)."""
    if type(value) is not int or not low <= value <= high:
        raise bad_argument(fn, field, rule, f"{field} is outside {low} to {high}")
    return value


def _list_of[T](fn: str, body: object, read: Callable[[str, dict[str, object]], T]) -> list[T]:
    """Return one record per object of a reply list."""
    return [read(fn, object_of(fn, item)) for item in items_of(fn, body)]


def _decimal_of(fn: str, raw: dict[str, object], name: str) -> str:
    """Return a JSON number in its short decimal form, with no exponent (brasilApi.R18)."""
    value = field_of(fn, raw, name)
    if type(value) is int:
        return str(value)
    if not isinstance(value, JsonNumber) or _DECIMAL.fullmatch(value.text) is None:
        raise mismatch(fn)
    text = value.text
    return text.rstrip("0").rstrip(".") if "." in text else text


def _cnpj_of(fn: str, raw: dict[str, object]) -> CnpjInfo:
    return CnpjInfo(
        cnpj=text_field(fn, raw, "cnpj"),
        legal_name=text_field(fn, raw, "razao_social"),
        trade_name=text_field(fn, raw, "nome_fantasia"),
        status=text_field(fn, raw, "descricao_situacao_cadastral"),
        opened_on=text_or_null(fn, raw, "data_inicio_atividade"),
        city=text_field(fn, raw, "municipio"),
        uf=text_field(fn, raw, "uf"),
        zip_code=_digits_field(fn, raw, "cep", 8),
    )


def _bank_of(fn: str, raw: dict[str, object]) -> Bank:
    return Bank(
        ispb=text_field(fn, raw, "ispb"),
        name=text_field(fn, raw, "name"),
        code=int_or_null(fn, raw, "code"),
        full_name=text_field(fn, raw, "fullName"),
    )


def _ddd_of(fn: str, raw: dict[str, object]) -> DddInfo:
    return DddInfo(state=text_field(fn, raw, "state"), cities=texts_field(fn, raw, "cities"))


def _holiday_of(fn: str, raw: dict[str, object]) -> Holiday:
    return Holiday(
        date=text_field(fn, raw, "date"),
        name=text_field(fn, raw, "name"),
        category=text_field(fn, raw, "type"),
    )


def _brand_of(fn: str, raw: dict[str, object]) -> FipeBrand:
    return FipeBrand(code=text_field(fn, raw, "valor"), name=text_field(fn, raw, "nome"))


def _digits_field(fn: str, raw: dict[str, object], name: str, count: int, drop: str = "") -> str:
    """Return the field as `count` digits once `drop` is removed, else upstream (brasilApi.R12)."""
    value = text_field(fn, raw, name).replace(drop, "")
    if re.fullmatch(rf"[0-9]{{{count}}}", value) is None:
        raise mismatch(fn)
    return value


def _isbn_of(fn: str, raw: dict[str, object]) -> IsbnBook:
    return IsbnBook(
        isbn=_digits_field(fn, raw, "isbn", 13),
        title=text_field(fn, raw, "title"),
        subtitle=text_or_null(fn, raw, "subtitle"),
        authors=texts_field(fn, raw, "authors"),
        publisher=text_or_null(fn, raw, "publisher"),
        year=int_or_null(fn, raw, "year"),
    )


def _ncm_of(fn: str, raw: dict[str, object]) -> NcmCode:
    return NcmCode(
        code=_digits_field(fn, raw, "codigo", 8, "."),
        description=text_field(fn, raw, "descricao"),
        start_date=text_field(fn, raw, "data_inicio"),
        end_date=text_field(fn, raw, "data_fim"),
    )


def _participant_of(fn: str, raw: dict[str, object]) -> PixParticipant:
    return PixParticipant(
        ispb=text_field(fn, raw, "ispb"),
        name=text_field(fn, raw, "nome"),
        short_name=text_field(fn, raw, "nome_reduzido"),
        modality=text_field(fn, raw, "modalidade_participacao"),
        participation_type=text_field(fn, raw, "tipo_participacao"),
        started_on=text_or_null(fn, raw, "inicio_operacao"),
    )


def _availability_of(fn: str, raw: dict[str, object]) -> DomainAvailability:
    status = text_field(fn, raw, "status")
    if status not in ("AVAILABLE", "REGISTERED", "UNAVAILABLE"):
        raise mismatch(fn)
    return DomainAvailability(
        domain=text_field(fn, raw, "fqdn"),
        available=status == "AVAILABLE",
    )


def _rate_of(fn: str, raw: dict[str, object]) -> Rate:
    return Rate(name=text_field(fn, raw, "nome"), value=_decimal_of(fn, raw, "valor"))


def _day_of(fn: str, raw: dict[str, object]) -> CptecDay:
    return CptecDay(
        date=text_field(fn, raw, "data"),
        condition=text_field(fn, raw, "condicao_desc"),
        min=int_or_null(fn, raw, "min"),
        max=int_or_null(fn, raw, "max"),
    )


def _forecast_of(fn: str, raw: dict[str, object]) -> CptecForecast:
    return CptecForecast(
        city=text_field(fn, raw, "cidade"),
        state=text_field(fn, raw, "estado"),
        updated_on=text_field(fn, raw, "atualizado_em"),
        days=tuple(_list_of(fn, field_of(fn, raw, "clima"), _day_of)),
    )


def cnpj(
    cnpj: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> CnpjInfo:
    """Return the company with this CNPJ. Its 14 digits are sent, separators removed (R3, R4)."""
    fn = "brasilApi.cnpj"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    key = _key_of(fn, "cnpj", "brasilApi.R3", cnpj, _CNPJ, _CNPJ_SEPARATORS)
    body = get_json(client, f"/api/cnpj/v1/{key}", Refusal("cnpj", "brasilApi.R3"))
    return _cnpj_of(fn, object_of(fn, body))


def banks(
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[Bank]:
    """Return the banks and payment institutions, by ISPB (brasilApi.R5)."""
    fn = "brasilApi.banks"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, "/api/banks/v1")
    return sorted(_list_of(fn, body, _bank_of), key=lambda bank: bank.ispb)


def ddd(
    ddd: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> DddInfo | None:
    """Return the state and cities of an area code, or None when there is no such DDD (R6, R7)."""
    fn = "brasilApi.ddd"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    key = _key_of(fn, "ddd", "brasilApi.R6", ddd, _DDD)
    return record_or_none(client, f"/api/ddd/v1/{key}", _ddd_of, Refusal("ddd", "brasilApi.R6"))


def holidays(
    year: int,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[Holiday]:
    """Return the national holidays of a year, by date and then by name (brasilApi.R8, R9)."""
    fn = "brasilApi.holidays"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    checked = _whole_in(fn, "year", "brasilApi.R8", year, 1900, 2199)
    body = get_json(client, f"/api/feriados/v1/{checked}")
    return sorted(_list_of(fn, body, _holiday_of), key=lambda holiday: (holiday.date, holiday.name))


def fipe(
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[FipeBrand]:
    """Return the car brands of the FIPE table, by code (brasilApi.R10). No price lookup."""
    fn = "brasilApi.fipe"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, "/api/fipe/marcas/v1")
    return sorted(_list_of(fn, body, _brand_of), key=lambda brand: brand.code)


def isbn(
    isbn: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> IsbnBook:
    """Return the book with this ISBN-10 or ISBN-13 (brasilApi.R11, R12)."""
    fn = "brasilApi.isbn"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    key = _key_of(fn, "isbn", "brasilApi.R11", isbn, _ISBN, _ISBN_SEPARATORS).upper()
    body = get_json(client, f"/api/isbn/v1/{key}", Refusal("isbn", "brasilApi.R11"))
    return _isbn_of(fn, object_of(fn, body))


def ncm(
    code: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> NcmCode | None:
    """Return the NCM code, or None when the nomenclature has no such code (brasilApi.R13, R14)."""
    fn = "brasilApi.ncm"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    key = _key_of(fn, "code", "brasilApi.R13", code, _NCM, _DOT)
    return record_or_none(client, f"/api/ncm/v1/{key}", _ncm_of)


def pix_participants(
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[PixParticipant]:
    """Return the institutions that take part in Pix, by ISPB (brasilApi.R15)."""
    fn = "brasilApi.pixParticipants"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, "/api/pix/v1/participants")
    return sorted(_list_of(fn, body, _participant_of), key=lambda p: p.ispb)


def registro_br_availability(
    domain: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> DomainAvailability:
    """Return whether a `.br` domain is free to register. Not RDAP (brasilApi.R16, R17)."""
    fn = "brasilApi.registroBrAvailability"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    key = _domain_of(fn, domain)
    body = get_json(client, f"/api/registrobr/v1/{key}")
    return _availability_of(fn, object_of(fn, body))


def rates(
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[Rate]:
    """Return the reference rates and indexes, by name (brasilApi.R18)."""
    fn = "brasilApi.rates"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, "/api/taxas/v1")
    return sorted(_list_of(fn, body, _rate_of), key=lambda rate: rate.name)


def cptec(
    city_id: int,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> CptecForecast | None:
    """Return the forecast of a CPTEC city by code, or None when the city is unknown (R19, R20)."""
    fn = "brasilApi.cptec"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    checked = _whole_in(fn, "cityId", "brasilApi.R19", city_id, 1, _MAX_SAFE_INTEGER)
    return record_or_none(client, f"/api/cptec/v1/clima/previsao/{checked}", _forecast_of)
