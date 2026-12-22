# Copyright 2023-2026 Pietro Bondioli
"""IBGE localities and CNAE subclasses: states, regions, municipalities (ibge.R1 to R12)."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from brasil_interface_apis._text import code_of, uf_of
from brasil_interface_apis.http import client_of, get_json, items_of, mismatch, object_of

__all__ = [
    "CnaeSubclass",
    "Municipality",
    "Region",
    "State",
    "get_cnae",
    "get_municipality",
    "list_municipalities",
    "list_regions",
    "list_states",
]

_BASE_URL: Final = "https://servicodados.ibge.gov.br"


@dataclass(frozen=True, slots=True)
class Region:
    """One of the five regions of Brazil."""

    ibge_code: str
    code: str
    name: str


@dataclass(frozen=True, slots=True)
class State:
    """One of the 27 units of the federation, with its region."""

    ibge_code: str
    uf: str
    name: str
    region: Region


@dataclass(frozen=True, slots=True)
class Municipality:
    """A municipality: its IBGE code, its name and its UF."""

    ibge_code: str
    name: str
    uf: str


@dataclass(frozen=True, slots=True)
class CnaeSubclass:
    """A CNAE subclass: its code, its description, its class code and its observations."""

    code: str
    description: str
    class_code: str
    observations: tuple[str, ...]


def _text(fn: str, value: object) -> str:
    """Return a text field of a reply, or raise upstream (ibge.R12)."""
    if not isinstance(value, str):
        raise mismatch(fn)
    return value


def _id(fn: str, raw: dict[str, object]) -> str:
    """Return the `id` as text. The API writes it as a number or as text."""
    value = raw.get("id")
    return _text(fn, str(value) if type(value) is int else value)


def _field(fn: str, raw: dict[str, object], name: str) -> dict[str, object]:
    return object_of(fn, raw.get(name))


def _region_of(fn: str, raw: dict[str, object]) -> Region:
    return Region(_id(fn, raw), _text(fn, raw.get("sigla")), _text(fn, raw.get("nome")))


def _state_of(fn: str, raw: dict[str, object]) -> State:
    return State(
        _id(fn, raw),
        _text(fn, raw.get("sigla")),
        _text(fn, raw.get("nome")),
        _region_of(fn, _field(fn, raw, "regiao")),
    )


def _municipality_of(fn: str, raw: dict[str, object]) -> Municipality:
    """Return a municipality. Its UF is under `regiao-imediata`: `microrregiao` can be null (R8)."""
    intermediate = _field(fn, _field(fn, raw, "regiao-imediata"), "regiao-intermediaria")
    uf = _text(fn, _field(fn, intermediate, "UF").get("sigla"))
    return Municipality(_id(fn, raw), _text(fn, raw.get("nome")), uf)


def _cnae_of(fn: str, raw: dict[str, object]) -> CnaeSubclass:
    return CnaeSubclass(
        _id(fn, raw),
        _text(fn, raw.get("descricao")),
        _id(fn, _field(fn, raw, "classe")),
        tuple(_text(fn, text) for text in items_of(fn, raw.get("observacoes"))),
    )


def _list_of[T](fn: str, body: object, read: Callable[[str, dict[str, object]], T]) -> list[T]:
    """Return one record per object of a reply list (ibge.R9)."""
    return [read(fn, object_of(fn, item)) for item in items_of(fn, body)]


def _one_of[T](fn: str, body: object, read: Callable[[str, dict[str, object]], T]) -> T | None:
    """Return the record, or None for the empty list IBGE gives for an unknown code (ibge.R11)."""
    if body == []:
        return None
    return read(fn, object_of(fn, body))


def list_states(
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[State]:
    """Return the 27 states and their regions, by UF."""
    fn = "ibge.listStates"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, "/api/v1/localidades/estados")
    return sorted(_list_of(fn, body, _state_of), key=lambda s: s.uf)


def list_regions(
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[Region]:
    """Return the five regions, by code."""
    fn = "ibge.listRegions"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, "/api/v1/localidades/regioes")
    return sorted(_list_of(fn, body, _region_of), key=lambda r: r.code)


def list_municipalities(
    uf: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[Municipality]:
    """Return the municipalities of a UF, by IBGE code."""
    fn = "ibge.listMunicipalities"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, f"/api/v1/localidades/estados/{uf_of(fn, uf)}/municipios")
    return sorted(_list_of(fn, body, _municipality_of), key=lambda m: m.ibge_code)


def get_municipality(
    code: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> Municipality | None:
    """Return the municipality with this 7-digit IBGE code, or None when IBGE has none."""
    fn = "ibge.getMunicipality"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, f"/api/v1/localidades/municipios/{code_of(fn, code)}")
    return _one_of(fn, body, _municipality_of)


def get_cnae(
    code: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> CnaeSubclass | None:
    """Return the CNAE subclass with this 7-digit code, or None when IBGE has none."""
    fn = "ibge.getCnae"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    body = get_json(client, f"/api/v2/cnae/subclasses/{code_of(fn, code)}")
    return _one_of(fn, body, _cnae_of)
